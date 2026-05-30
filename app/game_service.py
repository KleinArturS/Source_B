from __future__ import annotations
import json
from dataclasses import dataclass
from typing import Any
from app.audit_log import append_audit_event, format_audit_events, read_recent_audit_events
from app.config import Config, load_config
from app.id_generator import IdGenerator
from app.inspect_commands import inspect_event, inspect_faction, inspect_location, inspect_npc, inspect_thread
from app.llm_client import LLMClient, build_llm_client
from app.memory_retriever import add_turn_to_memory_index, retrieve_relevant_memories
from app.patch_applier import PatchApplier
from app.prompt_builder import build_turn_prompt
from app.retry_handler import retry_invalid_response
from app.schema_exporter import get_llm_response_json_schema, save_schema_to_file
from app.state_manager import StateManager
from app.structured_response_parser import parse_llm_response, response_to_patch_dict
from app.summary_manager import update_rolling_summary
from app.world_state_manager import WorldStateManager
FALLBACK_NARRATION='The scene continues, but the world state was not updated because the model returned an invalid structured response.'
@dataclass
class GameService:
    config: Config; state_manager: StateManager; llm_client: LLMClient; world_manager: WorldStateManager; patch_applier: PatchApplier
    @classmethod
    def create(cls, config: Config | None = None, llm_client: LLMClient | None = None) -> 'GameService':
        cfg=config or load_config(); sm=StateManager(state_path=cfg.campaign_state_path, log_path=cfg.session_log_path); client=llm_client or build_llm_client(cfg); wm=WorldStateManager(cfg.data_dir); pa=PatchApplier(IdGenerator(cfg.data_dir/'id_counters.json'), entity_link_threshold=cfg.entity_link_threshold, audit_log_path=cfg.audit_log_path); return cls(cfg,sm,client,wm,pa)
    def get_full_game_snapshot(self)->dict[str,Any]:
        self.world_manager.ensure_data_files(); state=self.world_manager.load_all(); recent_log=self.state_manager.read_recent_log_entries(10); recent_audit=read_recent_audit_events(self.config.audit_log_path,10); last=recent_log[-1] if recent_log else {}
        return {'campaign_state':state['campaign'].to_dict(),'world_state':state['world'],'npc_ledger':state['npcs'],'faction_ledger':state['factions'],'location_registry':state['locations'],'thread_tracker':state['threads'],'event_timeline':state['events'],'rolling_summary':state.get('rolling_summary',{}),'memory_index':state.get('memory_index',{}),'recent_log':recent_log,'recent_audit':recent_audit,'llm_provider':'openai' if self.config.use_openai else 'mock','last_llm_response_status':{'structured_response_valid':last.get('structured_response_valid'),'patch_applied':last.get('patch_applied'),'retry_used':last.get('retry_used'),'validation_error':last.get('validation_error')}}
    def process_player_action(self, player_action: str)->dict[str,Any]:
        player_action=player_action.strip()
        if not player_action: return {'ok':False,'error':'Empty action.'}
        self.world_manager.ensure_data_files(); state=self.world_manager.load_all(); memories=retrieve_relevant_memories(player_action,state['campaign'],state,state.get('rolling_summary',{}),self.config.memory_retrieval_top_n,self.config.memory_retrieval_max_chars); prompt=build_turn_prompt(state,player_action,state.get('rolling_summary',{}),memories)
        raw=None; validation_error=None; retry_used=False; structured_valid=False; patch_applied=False; warning=None
        try: raw=self.llm_client.generate(prompt, schema=get_llm_response_json_schema() if self.config.llm_use_structured_outputs else None)
        except Exception as exc: raw=''; validation_error=f'LLM API error: {exc}'; warning=validation_error
        self._save_last_response(raw); ok,parsed,error=parse_llm_response(raw)
        if ok and parsed: structured_valid=True
        else:
            validation_error=validation_error or error or 'Unknown structured response validation error.'; append_audit_event(self.config.audit_log_path,turn_number=state['campaign'].turn_number+1,event_type='validation_failure',details={'error':validation_error})
            rr=retry_invalid_response(llm_client=self.llm_client,original_prompt=prompt,invalid_response=raw,validation_error=validation_error,max_retries=self.config.llm_max_retries,use_structured_outputs=self.config.llm_use_structured_outputs); retry_used=rr.retry_used
            if retry_used: append_audit_event(self.config.audit_log_path,turn_number=state['campaign'].turn_number+1,event_type='retry_used',details={'error':validation_error})
            if rr.raw_response is not None: self._save_last_response(rr.raw_response)
            if rr.success and rr.parsed_response: parsed=rr.parsed_response; structured_valid=True; validation_error=None
            else: validation_error=rr.error or validation_error
        if structured_valid and parsed:
            narration=parsed.narration; summary=parsed.state_changes_summary; self.patch_applier.apply(state,response_to_patch_dict(parsed)); patch_applied=True; state['rolling_summary']=update_rolling_summary(state.get('rolling_summary',{}),state,parsed,state['campaign'].turn_number,self.config.rolling_summary_max_chars); state['memory_index']=add_turn_to_memory_index(state.get('memory_index',{'entries':[]}),turn_number=state['campaign'].turn_number,player_action=player_action,narration=narration,state_changes_summary=summary)
        else:
            narration=FALLBACK_NARRATION; summary='No patch applied because structured response validation failed.'; state['campaign'].turn_number += 1; append_audit_event(self.config.audit_log_path,turn_number=state['campaign'].turn_number,event_type='fallback_used',details={'validation_error':validation_error})
        self.state_manager.append_log_entry(turn_number=state['campaign'].turn_number,player_action=player_action,narration=narration,state_changes_summary=summary,structured_response_valid=structured_valid,retry_used=retry_used,patch_applied=patch_applied,validation_error=validation_error,warning=warning); self.world_manager.save_all(state)
        return {'ok':True,'turn_number':state['campaign'].turn_number,'narration':narration,'state_changes_summary':summary,'structured_response_valid':structured_valid,'retry_used':retry_used,'patch_applied':patch_applied,'validation_error':validation_error,'snapshot':self.get_full_game_snapshot()}
    def run_console_command(self, command: str)->dict[str,Any]:
        state=self.world_manager.load_all(); parts=command.strip().split(maxsplit=1); cmd=parts[0].lower() if parts else ''; arg=parts[1].strip() if len(parts)>1 else ''
        if cmd=='/summary': text=json.dumps(state.get('rolling_summary',{}),ensure_ascii=False,indent=2)
        elif cmd=='/memory': text=json.dumps(state.get('memory_index',{}),ensure_ascii=False,indent=2)
        elif cmd=='/audit': text=format_audit_events(read_recent_audit_events(self.config.audit_log_path,10))
        elif cmd=='/validate-last': text=self.validate_last_text()
        elif cmd=='/schema': text=f'Schema saved to: {save_schema_to_file(self.config.schema_export_path)}'
        elif cmd=='/state': text=json.dumps(state['campaign'].to_dict(),ensure_ascii=False,indent=2)
        elif cmd=='/world': text=json.dumps(state['world'],ensure_ascii=False,indent=2)
        elif cmd=='/npcs': text=json.dumps(state['npcs'],ensure_ascii=False,indent=2)
        elif cmd=='/factions': text=json.dumps(state['factions'],ensure_ascii=False,indent=2)
        elif cmd=='/locations': text=json.dumps(state['locations'],ensure_ascii=False,indent=2)
        elif cmd=='/threads': text=json.dumps(state['threads'],ensure_ascii=False,indent=2)
        elif cmd=='/events': text=json.dumps(state['events'],ensure_ascii=False,indent=2)
        elif cmd=='/npc': text=inspect_npc(arg,state['npcs'])
        elif cmd=='/faction': text=inspect_faction(arg,state['factions'])
        elif cmd=='/location': text=inspect_location(arg,state['locations'])
        elif cmd=='/thread': text=inspect_thread(arg,state['threads'])
        elif cmd=='/event': text=inspect_event(arg,state['events'])
        else: return {'ok':False,'error':f'Unsupported command for web API: {command}'}
        return {'ok':True,'command':command,'text':text,'snapshot':self.get_full_game_snapshot()}
    def reset_game(self, confirm: str)->dict[str,Any]:
        if confirm != 'RESET': return {'ok':False,'error':'Reset rejected. confirm must be RESET.'}
        self.world_manager.reset_all(); self.config.session_log_path.write_text('',encoding='utf-8'); self.config.last_llm_response_path.write_text('',encoding='utf-8'); return {'ok':True,'snapshot':self.get_full_game_snapshot()}
    def recent_log(self,limit:int=10): return self.state_manager.read_recent_log_entries(limit)
    def recent_audit(self,limit:int=10): return read_recent_audit_events(self.config.audit_log_path,limit)
    def validate_last_text(self)->str:
        if not self.config.last_llm_response_path.exists(): return 'No last LLM response file found.'
        raw=self.config.last_llm_response_path.read_text(encoding='utf-8'); ok,parsed,error=parse_llm_response(raw); recent=self.state_manager.read_recent_log_entries(1); patch=recent[-1].get('patch_applied') if recent else None; lines=['valid' if ok else 'invalid',f'patch_applied_last_turn: {patch}']
        if error: lines.append(f'error: {error}')
        if parsed: lines.append(f'narration_preview: {parsed.narration[:160]}')
        return '\n'.join(lines)
    def _save_last_response(self, raw): self.config.last_llm_response_path.write_text(raw if isinstance(raw,str) else json.dumps(raw,ensure_ascii=False,indent=2),encoding='utf-8')
_default_service=None
def get_default_service():
    global _default_service
    if _default_service is None: _default_service=GameService.create()
    return _default_service
def process_player_action(player_action: str): return get_default_service().process_player_action(player_action)
def get_full_game_snapshot(): return get_default_service().get_full_game_snapshot()
def run_console_command(command: str): return get_default_service().run_console_command(command)
