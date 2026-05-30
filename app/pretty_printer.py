from __future__ import annotations
import textwrap
from typing import Any

def _name(entity: dict[str, Any] | None) -> str:
    if not entity:
        return 'unknown'
    return entity.get('display_name') or entity.get('name') or entity.get('title') or entity.get('id', 'unknown')

def find_by_id(rows: list[dict[str, Any]], entity_id: str | None) -> dict[str, Any] | None:
    return next((r for r in rows if r.get('id') == entity_id), None) if entity_id else None

def print_state(state):
    c = state['campaign']
    s = c.current_scene
    loc = find_by_id(state['locations'].get('locations', []), s.location_id)
    print('\n=== Campaign State ===')
    print(f'Turn: {c.turn_number}')
    print(f'Scene: {s.immediate_situation}')
    print(f'Location: {_name(loc)}')
    print(f'Decision: {s.current_decision_point}')

def print_world(world):
    print('\n=== World ===')
    print(world)

def print_npcs(x):
    print('\n=== NPCs ===')
    print(x)

def print_factions(x):
    print('\n=== Factions ===')
    print(x)

def print_locations(x):
    print('\n=== Locations ===')
    print(x)

def print_threads(x):
    print('\n=== Threads ===')
    print(x)

def print_events(x):
    print('\n=== Events ===')
    print(x)

def print_log(entries):
    print('\n=== Recent Turns ===')
    for e in entries:
        print(f"Turn {e.get('turn_number')}: {e.get('player_action')} | valid={e.get('structured_response_valid')} patch={e.get('patch_applied')}")
        print('  ' + textwrap.shorten(e.get('narration', ''), width=220))
