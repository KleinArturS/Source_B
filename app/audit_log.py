from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

def append_audit_event(path: str | Path, *, turn_number: int, event_type: str, entity_type: str | None = None, entity_id: str | None = None, details: dict[str, Any] | None = None) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    event = {'timestamp': datetime.now(timezone.utc).isoformat(), 'turn_number': turn_number, 'type': event_type, 'entity_type': entity_type, 'entity_id': entity_id, 'details': details or {}}
    with target.open('a', encoding='utf-8') as f:
        f.write(json.dumps(event, ensure_ascii=False) + '\n')

def read_recent_audit_events(path: str | Path, limit: int = 10) -> list[dict[str, Any]]:
    target = Path(path)
    if not target.exists():
        return []
    rows = []
    for line in target.read_text(encoding='utf-8').splitlines()[-limit:]:
        if not line.strip():
            continue
        try: rows.append(json.loads(line))
        except json.JSONDecodeError: rows.append({'type':'audit_parse_error','details':{'raw':line}})
    return rows

def format_audit_events(events: list[dict[str, Any]]) -> str:
    if not events:
        return 'No audit events yet.'
    lines = ['=== Recent Audit Events ===']
    for e in events:
        lines.append(f"- turn={e.get('turn_number')} type={e.get('type')} entity={e.get('entity_type') or '-'}:{e.get('entity_id') or '-'} details={e.get('details',{})}")
    return '\n'.join(lines)
