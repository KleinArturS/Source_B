from __future__ import annotations
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class StrictBaseModel(BaseModel):
    model_config = ConfigDict(extra='forbid')

class SceneUpdate(StrictBaseModel):
    location_id: str | None = None
    time_of_day: str | None = None
    environment: str | None = None
    immediate_situation: str | None = None
    current_decision_point: str | None = None
    active_npc_ids: list[str] = Field(default_factory=list)

class PlayerUpdate(StrictBaseModel):
    condition: str | None = None
    inventory_add: list[str] = Field(default_factory=list)
    inventory_remove: list[str] = Field(default_factory=list)
    known_facts_add: list[str] = Field(default_factory=list)

class WorldUpdates(StrictBaseModel):
    global_facts_add: list[str] = Field(default_factory=list)
    rumors_add: list[str] = Field(default_factory=list)
    consequences_add: list[str] = Field(default_factory=list)
    unknowns_add: list[str] = Field(default_factory=list)

class NPCUpdate(StrictBaseModel):
    id: str | None = None
    create_if_missing: bool = True
    name: str | None = None
    known_to_player: bool = False
    display_name: str | None = None
    description: str | None = None
    current_location_id: str | None = None
    status: str | None = None
    attitude_to_player: str | None = None
    trust_delta: int = 0
    fear_delta: int = 0
    respect_delta: int = 0
    hostility_delta: int = 0
    interest_delta: int = 0
    knows_about_player_add: list[str] = Field(default_factory=list)
    suspicions_add: list[str] = Field(default_factory=list)
    promises_add: list[str] = Field(default_factory=list)
    threats_add: list[str] = Field(default_factory=list)
    notes_add: list[str] = Field(default_factory=list)

class FactionUpdate(StrictBaseModel):
    id: str | None = None
    create_if_missing: bool = True
    name: str | None = None
    known_to_player: bool = False
    description: str | None = None
    relationship_to_player: str | None = None
    awareness_of_player: str | None = None
    fear_delta: int = 0
    hostility_delta: int = 0
    interest_delta: int = 0
    known_goals_add: list[str] = Field(default_factory=list)
    known_resources_add: list[str] = Field(default_factory=list)
    suspicions_add: list[str] = Field(default_factory=list)
    active_plans_add: list[str] = Field(default_factory=list)
    notes_add: list[str] = Field(default_factory=list)

class LocationUpdate(StrictBaseModel):
    id: str | None = None
    create_if_missing: bool = True
    name: str | None = None
    known_to_player: bool = False
    description: str | None = None
    region: str | None = None
    connected_locations_add: list[str] = Field(default_factory=list)
    known_npcs_present_add: list[str] = Field(default_factory=list)
    known_factions_present_add: list[str] = Field(default_factory=list)
    tags_add: list[str] = Field(default_factory=list)
    notes_add: list[str] = Field(default_factory=list)

class ThreadUpdate(StrictBaseModel):
    id: str | None = None
    create_if_missing: bool = True
    title: str | None = None
    description: str | None = None
    status: Literal['open','advanced','resolved','failed','dormant'] | None = None
    urgency: Literal['low','medium','high','critical'] | None = None
    related_npcs_add: list[str] = Field(default_factory=list)
    related_factions_add: list[str] = Field(default_factory=list)
    related_locations_add: list[str] = Field(default_factory=list)
    known_to_player: bool = True
    consequences_if_ignored: str | None = None
    notes_add: list[str] = Field(default_factory=list)

class EventUpdate(StrictBaseModel):
    id: str | None = None
    create_if_missing: bool = True
    title: str | None = None
    description: str | None = None
    status: Literal['happened','approaching','delayed','altered','prevented','cancelled','unknown'] | None = None
    turn_due: int | None = None
    related_threads_add: list[str] = Field(default_factory=list)
    related_npcs_add: list[str] = Field(default_factory=list)
    related_factions_add: list[str] = Field(default_factory=list)
    related_locations_add: list[str] = Field(default_factory=list)
    player_involvement: str | None = None
    notes_add: list[str] = Field(default_factory=list)

class LLMGameResponse(StrictBaseModel):
    narration: str
    scene_update: SceneUpdate = Field(default_factory=SceneUpdate)
    player_update: PlayerUpdate = Field(default_factory=PlayerUpdate)
    world_updates: WorldUpdates = Field(default_factory=WorldUpdates)
    npc_updates: list[NPCUpdate] = Field(default_factory=list)
    faction_updates: list[FactionUpdate] = Field(default_factory=list)
    location_updates: list[LocationUpdate] = Field(default_factory=list)
    thread_updates: list[ThreadUpdate] = Field(default_factory=list)
    event_updates: list[EventUpdate] = Field(default_factory=list)
    state_changes_summary: str = ''
