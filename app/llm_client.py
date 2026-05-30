from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any
from app.config import Config
class LLMClient(ABC):
    @abstractmethod
    def generate(self, prompt: str, schema: dict | None = None) -> str | dict[str, Any]: raise NotImplementedError
class MockLLMClient(LLMClient):
    def __init__(self, *, invalid_json: bool = False) -> None: self.invalid_json = invalid_json
    def generate(self, prompt: str, schema: dict | None = None) -> str | dict[str, Any]:
        if self.invalid_json: return '{"narration":"broken",'
        return {'narration':'Ветер шевелит траву у края леса. Где-то впереди поднимается тонкая полоска дыма, а между деревьями виднеется неясная тропа.','scene_update':{'location_id':None,'time_of_day':'late afternoon','environment':'forest edge with distant smoke','immediate_situation':'The player character notices signs of habitation nearby.','current_decision_point':'Follow the trail, observe from the trees, or move away from the smoke.','active_npc_ids':[]},'player_update':{'condition':None,'inventory_add':[],'inventory_remove':[],'known_facts_add':['There is likely habitation near the forest.']},'world_updates':{'global_facts_add':[],'rumors_add':[],'consequences_add':[],'unknowns_add':['It is unknown whether anyone witnessed the arrival.']},'npc_updates':[],'faction_updates':[],'location_updates':[{'id':None,'create_if_missing':True,'name':'Unknown forest edge','known_to_player':True,'description':'A quiet forest edge with distant smoke.','region':'unknown','connected_locations_add':[],'known_npcs_present_add':[],'known_factions_present_add':[],'tags_add':['forest','wilderness'],'notes_add':[]}],'thread_updates':[{'id':None,'create_if_missing':True,'title':'Find the source of the smoke','description':'The player character noticed distant smoke.','status':'open','urgency':'medium','related_npcs_add':[],'related_factions_add':[],'related_locations_add':[],'known_to_player':True,'consequences_if_ignored':'The opportunity for early contact may pass.','notes_add':[]}],'event_updates':[],'state_changes_summary':'The world now tracks a forest-edge location and an open thread about distant smoke.'}
class OpenAILLMClient(LLMClient):
    def __init__(self, *, api_key: str, model: str, use_structured_outputs: bool = True) -> None:
        from openai import OpenAI
        self.client=OpenAI(api_key=api_key); self.model=model; self.use_structured_outputs=use_structured_outputs
    def generate(self, prompt: str, schema: dict | None = None) -> str | dict[str, Any]:
        fmt={'type':'json_object'}
        if self.use_structured_outputs and schema: fmt={'type':'json_schema','json_schema':{'name':'LLMGameResponse','schema':schema,'strict':True}}
        response=self.client.chat.completions.create(model=self.model,messages=[{'role':'user','content':prompt}],temperature=0.8,response_format=fmt)
        return response.choices[0].message.content or ''
def build_llm_client(config: Config) -> LLMClient:
    if config.use_openai and config.openai_api_key: return OpenAILLMClient(api_key=config.openai_api_key, model=config.openai_model, use_structured_outputs=config.llm_use_structured_outputs)
    return MockLLMClient(invalid_json=config.mock_invalid_json)
