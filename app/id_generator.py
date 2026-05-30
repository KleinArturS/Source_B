from __future__ import annotations
import json, os
from pathlib import Path
DEFAULT_COUNTERS = {'npc':0,'fac':0,'loc':0,'thr':0,'evt':0}
PREFIXES = {'npc':'npc','fac':'fac','loc':'loc','thr':'thr','evt':'evt'}
class IdGenerator:
    def __init__(self, counters_path: Path):
        self.counters_path = counters_path
        self.counters_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.counters_path.exists():
            self._write(DEFAULT_COUNTERS.copy())
    def next_id(self, kind: str) -> str:
        counters = self._read()
        counters[kind] = int(counters.get(kind, 0)) + 1
        self._write(counters)
        return f'{PREFIXES[kind]}_{counters[kind]:04d}'
    def _read(self) -> dict[str, int]:
        try: raw = json.loads(self.counters_path.read_text(encoding='utf-8'))
        except Exception: raw = {}
        counters = DEFAULT_COUNTERS.copy()
        counters.update({k:int(v) for k,v in raw.items() if k in counters})
        return counters
    def _write(self, counters: dict[str,int]) -> None:
        tmp = self.counters_path.with_suffix(self.counters_path.suffix + '.tmp')
        tmp.write_text(json.dumps(counters, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        os.replace(tmp, self.counters_path)
