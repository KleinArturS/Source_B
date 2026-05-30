from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from app.schemas import TurnLogEntry

class StateManager:
    def __init__(self, *, state_path: Path, log_path: Path) -> None:
        self.state_path = state_path; self.log_path = log_path
        self.state_path.parent.mkdir(parents=True, exist_ok=True); self.log_path.parent.mkdir(parents=True, exist_ok=True)
    def append_log(self, entry: TurnLogEntry) -> None:
        with self.log_path.open('a', encoding='utf-8') as f: f.write(json.dumps(entry.to_dict(), ensure_ascii=False) + '\n')
    def append_log_entry(self, **kwargs) -> None: self.append_log(TurnLogEntry.create(**kwargs))
    def read_recent_log_entries(self, limit: int = 5) -> list[dict[str, Any]]:
        if not self.log_path.exists(): return []
        rows=[]
        for line in self.log_path.read_text(encoding='utf-8').splitlines()[-limit:]:
            if not line.strip(): continue
            try: rows.append(json.loads(line))
            except json.JSONDecodeError: rows.append({'warning':'Invalid JSONL line','raw':line})
        return rows
