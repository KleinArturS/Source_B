from __future__ import annotations
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any

@dataclass
class CurrentScene:
    location_id: str | None = None
    time_of_day: str | None = 'late afternoon'
    environment: str | None = 'quiet, unfamiliar, with distant signs of habitation'
    immediate_situation: str | None = 'The player character has just arrived in an unknown world.'
    current_decision_point: str | None = 'Observe the surroundings, approach the signs of habitation, or leave the area.'
    active_npc_ids: list[str] = field(default_factory=list)

@dataclass
class PlayerCharacter:
    name: str | None = None
    description: str = 'A stranger in an unknown world.'
    condition: str = 'healthy'
    inventory: list[str] = field(default_factory=list)
    known_facts: list[str] = field(default_factory=list)

@dataclass
class CampaignState:
    save_version: str = '0.5'
    campaign_title: str = 'Untitled AI Narrative Campaign'
    turn_number: int = 0
    current_scene: CurrentScene = field(default_factory=CurrentScene)
    player_character: PlayerCharacter = field(default_factory=PlayerCharacter)
    last_state_summary: str = 'The campaign begins.'
    continuity_rules: list[str] = field(default_factory=lambda: [
        "Do not control the player's character.",
        'Do not invent past events not present in the save file.',
        'Only describe what the player character can observe.',
        'Keep consequences consistent across turns.',
    ])
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> 'CampaignState':
        raw = raw if isinstance(raw, dict) else {}
        scene_raw = raw.get('current_scene') if isinstance(raw.get('current_scene'), dict) else {}
        player_raw = raw.get('player_character') if isinstance(raw.get('player_character'), dict) else {}
        return cls(
            save_version='0.5',
            campaign_title=str(raw.get('campaign_title','Untitled AI Narrative Campaign')),
            turn_number=int(raw.get('turn_number',0)),
            current_scene=CurrentScene(
                location_id=scene_raw.get('location_id'),
                time_of_day=scene_raw.get('time_of_day','late afternoon'),
                environment=scene_raw.get('environment','quiet, unfamiliar, with distant signs of habitation'),
                immediate_situation=scene_raw.get('immediate_situation','The player character has just arrived in an unknown world.'),
                current_decision_point=scene_raw.get('current_decision_point','Observe the surroundings.'),
                active_npc_ids=list(scene_raw.get('active_npc_ids',[])),
            ),
            player_character=PlayerCharacter(
                name=player_raw.get('name'),
                description=player_raw.get('description','A stranger in an unknown world.'),
                condition=player_raw.get('condition','healthy'),
                inventory=list(player_raw.get('inventory',[])),
                known_facts=list(player_raw.get('known_facts',[])),
            ),
            last_state_summary=str(raw.get('last_state_summary','')),
            continuity_rules=list(raw.get('continuity_rules', [])),
        )

@dataclass
class TurnLogEntry:
    turn_number: int
    player_action: str
    narration: str
    state_changes_summary: str
    structured_response_valid: bool
    retry_used: bool
    patch_applied: bool
    validation_error: str | None
    timestamp: str
    warning: str | None = None
    @classmethod
    def create(cls, **kwargs) -> 'TurnLogEntry':
        return cls(timestamp=datetime.now(timezone.utc).isoformat(), **kwargs)
    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        if data.get('warning') is None:
            data.pop('warning', None)
        return data
