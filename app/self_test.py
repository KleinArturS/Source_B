from __future__ import annotations
from pathlib import Path
import tempfile
from app.config import Config
from app.entity_linker import normalize_name
from app.game_service import GameService
from app.llm_client import MockLLMClient

def _cfg(d: Path) -> Config:
    return Config(d,d/'campaign_state.json',d/'session_log.jsonl',d/'last_llm_response.txt',d/'memory_index.json',d/'rolling_summary.json',d/'audit_log.jsonl','mock',None,'mock',1,True,False,d/'llm_response_schema.json',80,4000,5,5,3000)
def run_self_test() -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        data_dir=Path(tmp)/'data'; service=GameService.create(config=_cfg(data_dir), llm_client=MockLLMClient())
        snapshot=service.get_full_game_snapshot(); assert 'campaign_state' in snapshot and 'recent_log' in snapshot
        assert normalize_name(' The Unknown, Forest Edge!!') == 'unknown forest edge'
        first=service.process_player_action('look at smoke'); assert first['ok'] and first['patch_applied'] and first['structured_response_valid']
        state=service.world_manager.load_all(); assert len(state['locations']['locations']) == 1
        second=service.process_player_action('look at smoke again'); assert second['ok']
        state=service.world_manager.load_all(); assert len(state['locations']['locations']) == 1
        assert service.run_console_command('/summary')['ok']
        assert service.run_console_command('/memory')['ok']
        assert service.run_console_command('/audit')['ok']
        assert isinstance(service.recent_log(5), list)
        assert service.reset_game('NOPE')['ok'] is False
    print('SELF-TEST PASSED')
    return True
