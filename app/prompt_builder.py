from __future__ import annotations
import json
from typing import Any
from app.schema_exporter import get_schema_for_prompt

SYSTEM_RULES = """You are the narrator and game master for a long-form interactive text RPG.
The application stores the true world state. You may propose updates, but the application validates them.
Use the provided rolling summary and relevant memories as continuity context.
Do not treat retrieved memories as new events; they are past context.
If memory conflicts with current state, current state wins.
Do not create duplicate entities if an existing entity is referenced.
Return only JSON. Do not wrap the JSON in Markdown."""

def build_turn_prompt(state: dict[str, Any], player_action: str, rolling_summary: dict[str, Any] | None = None, relevant_memories: list[dict[str, Any]] | None = None) -> str:
    campaign = state['campaign']
    scene = campaign.current_scene
    active_npcs = [n for n in state['npcs'].get('npcs', []) if n.get('id') in scene.active_npc_ids]
    current_location = next((l for l in state['locations'].get('locations', []) if l.get('id') == scene.location_id), None)
    context = {
        'current_campaign_state': campaign.to_dict(),
        'rolling_summary': rolling_summary or {},
        'active_entities_in_scene': {'current_location': current_location, 'active_npcs': active_npcs},
        'relevant_memories': relevant_memories or [],
        'open_threads': [t for t in state['threads'].get('threads', []) if t.get('status') in {'open', 'advanced'}],
        'upcoming_or_active_events': [e for e in state['events'].get('events', []) if e.get('status') in {'approaching', 'unknown'}],
    }
    return (
        f"SYSTEM RULES:\n{SYSTEM_RULES}\n\n"
        f"CURATED MEMORY CONTEXT:\n{json.dumps(context, ensure_ascii=False, indent=2)}\n\n"
        f"PLAYER ACTION:\n{player_action}\n\n"
        f"JSON RESPONSE CONTRACT:\nReturn one JSON object matching the schema.\n\n"
        f"JSON SCHEMA:\n{get_schema_for_prompt()}"
    )
