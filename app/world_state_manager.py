from __future__ import annotations
import json, os
from pathlib import Path
from typing import Any
from app.schemas import CampaignState

class WorldStateManager:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.paths = {
            'campaign': data_dir / 'campaign_state.json',
            'world': data_dir / 'world_state.json',
            'npcs': data_dir / 'npc_ledger.json',
            'factions': data_dir / 'faction_ledger.json',
            'locations': data_dir / 'location_registry.json',
            'threads': data_dir / 'thread_tracker.json',
            'events': data_dir / 'event_timeline.json',
            'counters': data_dir / 'id_counters.json',
            'memory_index': data_dir / 'memory_index.json',
            'rolling_summary': data_dir / 'rolling_summary.json',
            'audit_log': data_dir / 'audit_log.jsonl',
        }
    def ensure_data_files(self) -> None:
        defaults = self.default_payloads()
        for key, path in self.paths.items():
            if key == 'audit_log': path.touch(exist_ok=True); continue
            if key == 'campaign':
                if not path.exists(): self.write_json(path, CampaignState().to_dict())
                else: self.write_json(path, CampaignState.from_dict(self.read_json(path, {})).to_dict())
                continue
            if not path.exists(): self.write_json(path, defaults[key])
            else: self.read_json(path, defaults[key], rewrite_if_broken=True)
    def load_all(self) -> dict[str, Any]:
        self.ensure_data_files(); d = self.default_payloads()
        return {
            'campaign': CampaignState.from_dict(self.read_json(self.paths['campaign'], {})),
            'world': self.read_json(self.paths['world'], d['world']),
            'npcs': self.read_json(self.paths['npcs'], d['npcs']),
            'factions': self.read_json(self.paths['factions'], d['factions']),
            'locations': self.read_json(self.paths['locations'], d['locations']),
            'threads': self.read_json(self.paths['threads'], d['threads']),
            'events': self.read_json(self.paths['events'], d['events']),
            'memory_index': self.read_json(self.paths['memory_index'], d['memory_index']),
            'rolling_summary': self.read_json(self.paths['rolling_summary'], d['rolling_summary']),
        }
    def save_all(self, state: dict[str, Any]) -> None:
        self.write_json(self.paths['campaign'], state['campaign'].to_dict())
        for key in ['world','npcs','factions','locations','threads','events','memory_index','rolling_summary']:
            self.write_json(self.paths[key], state[key])
    def reset_all(self) -> dict[str, Any]:
        d = self.default_payloads(); self.write_json(self.paths['campaign'], CampaignState().to_dict())
        for key in ['world','npcs','factions','locations','threads','events','counters','memory_index','rolling_summary']:
            self.write_json(self.paths[key], d[key])
        self.paths['audit_log'].write_text('', encoding='utf-8')
        return self.load_all()
    @classmethod
    def read_json(cls, path: Path, default: Any, *, rewrite_if_broken: bool=False) -> Any:
        try: return json.loads(path.read_text(encoding='utf-8'))
        except json.JSONDecodeError:
            try: path.replace(path.with_suffix(path.suffix + '.broken'))
            except OSError: pass
            if rewrite_if_broken: cls.write_json(path, default)
            return default
        except OSError:
            if rewrite_if_broken: cls.write_json(path, default)
            return default
    @staticmethod
    def write_json(path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + '.tmp')
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        os.replace(tmp, path)
    @staticmethod
    def default_payloads() -> dict[str, Any]:
        return {
            'world': {'global_facts': [], 'major_world_changes': [], 'active_global_conditions': [], 'player_consequences': [], 'rumors': [], 'unknowns': ['It is unknown whether anyone witnessed the arrival.']},
            'npcs': {'npcs': []}, 'factions': {'factions': []}, 'locations': {'locations': []},
            'threads': {'threads': [{'id':'thr_0001','title':'Find out where the player character has arrived.','description':'The player character has arrived in an unknown world.','status':'open','created_turn':0,'updated_turn':0,'urgency':'medium','related_npcs':[],'related_factions':[],'related_locations':[],'known_to_player':True,'consequences_if_ignored':'The player may remain lost.','notes':[]}]},
            'events': {'events': []}, 'counters': {'npc':0,'fac':0,'loc':0,'thr':1,'evt':0},
            'memory_index': {'index_version':'0.4','last_indexed_turn':0,'entries':[]},
            'rolling_summary': {'summary_version':'0.4','last_updated_turn':0,'campaign_summary':'The campaign has just begun.','recent_scene_summary':'','important_continuity_points':[],'unresolved_consequences':[],'player_known_facts_summary':'','npc_relationship_summary':'','location_summary':''},
        }
