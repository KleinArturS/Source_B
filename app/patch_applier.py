from __future__ import annotations
import re
from pathlib import Path
from typing import Any, Callable
from app.audit_log import append_audit_event
from app.entity_linker import find_best_match
from app.id_generator import IdGenerator
from app.validators import clamp_relation, ensure_optional_text, ensure_text_list, int_delta
THREAD_STATUSES={'open','advanced','resolved','failed','dormant'}
EVENT_STATUSES={'happened','approaching','delayed','altered','prevented','cancelled','unknown'}
ID_PATTERNS={'npc':re.compile(r'^npc_\d{4}$'),'fac':re.compile(r'^fac_\d{4}$'),'loc':re.compile(r'^loc_\d{4}$'),'thr':re.compile(r'^thr_\d{4}$'),'evt':re.compile(r'^evt_\d{4}$')}
class PatchApplier:
    def __init__(self,id_generator:IdGenerator,*,entity_link_threshold:int=80,audit_log_path:str|Path|None=None)->None:
        self.ids=id_generator; self.entity_link_threshold=entity_link_threshold; self.audit_log_path=Path(audit_log_path) if audit_log_path else None
    def apply(self,state:dict[str,Any],payload:dict[str,Any])->dict[str,Any]:
        campaign=state['campaign']; turn=campaign.turn_number+1; applied={}
        self._apply_scene(campaign,payload.get('scene_update',{}),applied); self._apply_player(campaign,payload.get('player_update',{}),applied); self._apply_world(state['world'],payload.get('world_updates',{}),applied)
        created_locations=self._apply_entities(state['locations'],'locations',payload.get('location_updates',[]),'loc',turn,self._default_location,self._update_location,applied)
        if not campaign.current_scene.location_id and created_locations: campaign.current_scene.location_id=created_locations[0]; applied.setdefault('scene_update',{})['location_id']=created_locations[0]
        self._apply_entities(state['npcs'],'npcs',payload.get('npc_updates',[]),'npc',turn,self._default_npc,self._update_npc,applied)
        self._apply_entities(state['factions'],'factions',payload.get('faction_updates',[]),'fac',turn,self._default_faction,self._update_faction,applied)
        self._apply_entities(state['threads'],'threads',payload.get('thread_updates',[]),'thr',turn,self._default_thread,self._update_thread,applied)
        self._apply_entities(state['events'],'events',payload.get('event_updates',[]),'evt',turn,self._default_event,self._update_event,applied)
        campaign.turn_number=max(turn,campaign.turn_number+1); campaign.last_state_summary=payload.get('state_changes_summary') or campaign.last_state_summary; applied['turn_number']=campaign.turn_number; return applied
    def _apply_scene(self,campaign,update,applied):
        if not isinstance(update,dict): return
        changed={}
        for key in ['location_id','time_of_day','environment','immediate_situation','current_decision_point']:
            value=ensure_optional_text(update.get(key))
            if value is not None: setattr(campaign.current_scene,key,value); changed[key]=value
        if isinstance(update.get('active_npc_ids'),list): campaign.current_scene.active_npc_ids=list(dict.fromkeys(x for x in update['active_npc_ids'] if isinstance(x,str))); changed['active_npc_ids']=campaign.current_scene.active_npc_ids
        if changed: applied['scene_update']=changed
    def _apply_player(self,campaign,update,applied):
        if not isinstance(update,dict): return
        changed={}; condition=ensure_optional_text(update.get('condition'))
        if condition: campaign.player_character.condition=condition; changed['condition']=condition
        added=self._append_unique(campaign.player_character.inventory,ensure_text_list(update.get('inventory_add'))); removed=self._remove_existing(campaign.player_character.inventory,ensure_text_list(update.get('inventory_remove'))); facts=self._append_unique(campaign.player_character.known_facts,ensure_text_list(update.get('known_facts_add')))
        if added: changed['inventory_add']=added
        if removed: changed['inventory_remove']=removed
        if facts: changed['known_facts_add']=facts
        if changed: applied['player_update']=changed
    def _apply_world(self,world,update,applied):
        if not isinstance(update,dict): return
        changed={}; mapping={'global_facts_add':'global_facts','rumors_add':'rumors','consequences_add':'player_consequences','unknowns_add':'unknowns'}
        for src,dst in mapping.items():
            added=self._append_unique(world.setdefault(dst,[]),ensure_text_list(update.get(src)))
            if added: changed[src]=added
        if changed: applied['world_updates']=changed
    def _apply_entities(self,container,key,updates,kind,turn,factory,updater,applied):
        rows=container.setdefault(key,[]); changed=[]; created=[]
        for update in updates if isinstance(updates,list) else []:
            if not isinstance(update,dict): continue
            entity,was_created,was_linked,score=self._get_link_or_create(rows,update,kind,turn,factory)
            if entity is None: self._audit(turn,'patch_rejected',self._entity_type(kind),None,{'reason':'unknown id and create_if_missing=false','update':update}); continue
            updater(entity,update,turn); changed.append(entity['id'])
            if was_created: created.append(entity['id']); self._audit(turn,'entity_created',self._entity_type(kind),entity['id'],{'name':update.get('name') or update.get('title')})
            elif was_linked: self._audit(turn,'entity_link',self._entity_type(kind),entity['id'],{'incoming_name':update.get('name') or update.get('title') or update.get('display_name'),'matched_id':entity['id'],'score':score})
            else: self._audit(turn,'entity_update',self._entity_type(kind),entity['id'],{})
        if changed: applied[f"{key[:-1] if key.endswith('s') else key}_updates"]=changed
        return created
    def _get_link_or_create(self,rows,update,kind,turn,factory):
        incoming_id=ensure_optional_text(update.get('id'))
        if incoming_id:
            found=self._find(rows,incoming_id)
            if found: return found,False,False,100
            if update.get('create_if_missing',False) and ID_PATTERNS[kind].match(incoming_id): entity=factory(incoming_id,turn); rows.append(entity); return entity,True,False,0
            return None,False,False,0
        match_id,score=find_best_match(update,rows,self.entity_link_threshold,self._entity_type(kind))
        if match_id: return self._find(rows,match_id),False,True,score
        if not update.get('create_if_missing',False): return None,False,False,score
        entity=factory(self.ids.next_id(kind),turn); rows.append(entity); return entity,True,False,score
    def _update_npc(self,e,u,t): self._set_fields(e,u,['name','display_name','description','current_location_id','status','attitude_to_player']); e['known_to_player']=u.get('known_to_player',e.get('known_to_player',False)); [e.__setitem__(a,clamp_relation(int(e.get(a,0))+int_delta(u.get(f'{a}_delta')))) for a in ['trust','fear','respect','hostility','interest']]; self._add_lists(e,u,[('knows_about_player_add','knows_about_player'),('suspicions_add','suspicions'),('promises_add','promises'),('threats_add','threats'),('notes_add','notes')]); e['last_seen_turn']=t
    def _update_faction(self,e,u,t): self._set_fields(e,u,['name','description','relationship_to_player','awareness_of_player']); e['known_to_player']=u.get('known_to_player',e.get('known_to_player',False)); [e.__setitem__(a,clamp_relation(int(e.get(a,0))+int_delta(u.get(f'{a}_delta')))) for a in ['fear','hostility','interest']]; self._add_lists(e,u,[('known_goals_add','known_goals'),('known_resources_add','known_resources'),('suspicions_add','suspicions'),('active_plans_add','active_plans'),('notes_add','notes')])
    def _update_location(self,e,u,t): self._set_fields(e,u,['name','description','region']); e['known_to_player']=u.get('known_to_player',e.get('known_to_player',False)); self._add_lists(e,u,[('connected_locations_add','connected_locations'),('known_npcs_present_add','known_npcs_present'),('known_factions_present_add','known_factions_present'),('tags_add','tags'),('notes_add','notes')]); e['last_seen_turn']=t
    def _update_thread(self,e,u,t): self._set_fields(e,u,['title','description','urgency','consequences_if_ignored']); status=ensure_optional_text(u.get('status')); e['status']=status if status in THREAD_STATUSES else e.get('status','open'); e['known_to_player']=u.get('known_to_player',e.get('known_to_player',True)); self._add_lists(e,u,[('related_npcs_add','related_npcs'),('related_factions_add','related_factions'),('related_locations_add','related_locations'),('notes_add','notes')]); e['updated_turn']=t
    def _update_event(self,e,u,t): self._set_fields(e,u,['title','description','player_involvement']); status=ensure_optional_text(u.get('status')); e['status']=status if status in EVENT_STATUSES else e.get('status','unknown'); e['turn_due']=u.get('turn_due',e.get('turn_due')); self._add_lists(e,u,[('related_threads_add','related_threads'),('related_npcs_add','related_npcs'),('related_factions_add','related_factions'),('related_locations_add','related_locations'),('notes_add','notes')])
    def _audit(self,turn,event_type,entity_type,entity_id,details):
        if self.audit_log_path: append_audit_event(self.audit_log_path,turn_number=turn,event_type=event_type,entity_type=entity_type,entity_id=entity_id,details=details)
    @staticmethod
    def _entity_type(kind): return {'npc':'npc','fac':'faction','loc':'location','thr':'thread','evt':'event'}[kind]
    @staticmethod
    def _find(rows,entity_id): return next((r for r in rows if r.get('id')==entity_id),None)
    @staticmethod
    def _set_fields(e,u,fields):
        for f in fields:
            v=ensure_optional_text(u.get(f))
            if v is not None: e[f]=v
    def _add_lists(self,e,u,pairs):
        for src,dst in pairs: self._append_unique(e.setdefault(dst,[]),ensure_text_list(u.get(src)))
    @staticmethod
    def _append_unique(target,values):
        added=[]
        for v in values:
            if v not in target: target.append(v); added.append(v)
        return added
    @staticmethod
    def _remove_existing(target,values):
        removed=[]
        for v in values:
            if v in target: target.remove(v); removed.append(v)
        return removed
    @staticmethod
    def _default_npc(i,t): return {'id':i,'name':None,'known_to_player':False,'display_name':None,'description':None,'first_seen_turn':t,'last_seen_turn':t,'current_location_id':None,'status':'unknown','attitude_to_player':None,'trust':0,'fear':0,'respect':0,'hostility':0,'interest':0,'knows_about_player':[],'suspicions':[],'promises':[],'threats':[],'notes':[]}
    @staticmethod
    def _default_faction(i,t): return {'id':i,'name':None,'known_to_player':False,'description':None,'relationship_to_player':None,'awareness_of_player':None,'fear':0,'hostility':0,'interest':0,'known_goals':[],'known_resources':[],'suspicions':[],'active_plans':[],'notes':[]}
    @staticmethod
    def _default_location(i,t): return {'id':i,'name':None,'known_to_player':False,'description':None,'region':None,'first_seen_turn':t,'last_seen_turn':t,'connected_locations':[],'known_npcs_present':[],'known_factions_present':[],'tags':[],'notes':[]}
    @staticmethod
    def _default_thread(i,t): return {'id':i,'title':None,'description':None,'status':'open','created_turn':t,'updated_turn':t,'urgency':None,'related_npcs':[],'related_factions':[],'related_locations':[],'known_to_player':True,'consequences_if_ignored':None,'notes':[]}
    @staticmethod
    def _default_event(i,t): return {'id':i,'title':None,'description':None,'status':'unknown','turn_created':t,'turn_due':None,'related_threads':[],'related_npcs':[],'related_factions':[],'related_locations':[],'player_involvement':None,'notes':[]}
