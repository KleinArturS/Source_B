from __future__ import annotations
import json
from typing import Any

def _inspect(entity_type: str, entity_id: str, rows: list[dict[str, Any]]) -> str:
    for row in rows:
        if row.get('id') == entity_id:
            title = row.get('display_name') or row.get('name') or row.get('title') or entity_id
            return f"=== {entity_type.title()} Card: {title} ===\n" + json.dumps(row, ensure_ascii=False, indent=2)
    return f'Entity not found: {entity_id}'

def inspect_npc(npc_id: str, npc_ledger: dict) -> str:
    return _inspect('npc', npc_id, npc_ledger.get('npcs', []))

def inspect_faction(faction_id: str, faction_ledger: dict) -> str:
    return _inspect('faction', faction_id, faction_ledger.get('factions', []))

def inspect_location(location_id: str, location_registry: dict) -> str:
    return _inspect('location', location_id, location_registry.get('locations', []))

def inspect_thread(thread_id: str, thread_tracker: dict) -> str:
    return _inspect('thread', thread_id, thread_tracker.get('threads', []))

def inspect_event(event_id: str, event_timeline: dict) -> str:
    return _inspect('event', event_id, event_timeline.get('events', []))
