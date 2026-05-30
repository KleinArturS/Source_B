from __future__ import annotations
from typing import Any

def update_rolling_summary(summary: dict[str, Any], world_data: dict[str, Any], parsed_response, turn_number: int, max_chars: int = 4000) -> dict[str, Any]:
    state_summary = getattr(parsed_response, 'state_changes_summary', '')
    if state_summary:
        line = f'Turn {turn_number}: {state_summary}'
        summary['recent_scene_summary'] = ((summary.get('recent_scene_summary','') + '\n' + line).strip())[-max_chars:]
    points = summary.setdefault('important_continuity_points', [])
    world = world_data.get('world', {})
    for value in world.get('player_consequences', []) + world.get('global_facts', []):
        if value and value not in points: points.append(value)
    summary['important_continuity_points'] = points[-30:]
    summary['unresolved_consequences'] = [f"{t.get('id')}: {t.get('title')}" for t in world_data.get('threads',{}).get('threads',[]) if t.get('status') in {'open','advanced'}][-30:]
    campaign = world_data.get('campaign')
    summary['player_known_facts_summary'] = '; '.join(campaign.player_character.known_facts[-20:]) if campaign else ''
    summary['location_summary'] = '; '.join(f"{l.get('id')}={l.get('name')}" for l in world_data.get('locations',{}).get('locations',[])[-20:])
    summary['last_updated_turn'] = turn_number
    return summary
