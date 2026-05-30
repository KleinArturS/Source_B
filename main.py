import sys
from app.config import load_config
from app.game_loop import GameLoop
from app.llm_client import build_llm_client
from app.state_manager import StateManager

def main() -> None:
    if '--self-test' in sys.argv:
        from app.self_test import run_self_test
        run_self_test(); return
    config=load_config(); state_manager=StateManager(state_path=config.campaign_state_path, log_path=config.session_log_path); llm_client=build_llm_client(config); GameLoop(config=config,state_manager=state_manager,llm_client=llm_client).run()
if __name__ == '__main__': main()
