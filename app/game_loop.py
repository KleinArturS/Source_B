from __future__ import annotations
from app.game_service import GameService
from app.pretty_printer import print_events, print_factions, print_locations, print_log, print_npcs, print_state, print_threads, print_world

class GameLoop:
    def __init__(self, *, config, state_manager, llm_client) -> None:
        self.service = GameService.create(config=config, llm_client=llm_client)
        self.config = config

    def run(self) -> None:
        print("\n=== AI Text RPG MVP 0.5 Console ===")
        print(f"LLM mode: {'OpenAI' if self.config.use_openai else 'Mock'}")
        print("Type /help for commands. Plain text is action.")
        while True:
            state = self.service.world_manager.load_all()
            scene = state['campaign'].current_scene
            print(f"\nTurn {state['campaign'].turn_number} | {scene.immediate_situation}\nDecision: {scene.current_decision_point}")
            user_input = input("\n> ").strip()
            if not user_input:
                continue
            if user_input == '/quit':
                self.service.world_manager.save_all(state)
                print('Saved. Goodbye.')
                break
            if user_input.startswith('/'):
                if user_input == '/help':
                    print('/summary /memory /audit /state /world /npcs /locations /threads /events /schema /validate-last /quit')
                    continue
                if user_input == '/log': print_log(self.service.recent_log(5)); continue
                if user_input == '/state': print_state(state); continue
                if user_input == '/world': print_world(state['world']); continue
                if user_input == '/npcs': print_npcs(state['npcs']); continue
                if user_input == '/factions': print_factions(state['factions']); continue
                if user_input == '/locations': print_locations(state['locations']); continue
                if user_input == '/threads': print_threads(state['threads']); continue
                if user_input == '/events': print_events(state['events']); continue
                result = self.service.run_console_command(user_input)
                print(result.get('text') if result.get('ok') else result.get('error'))
                continue
            result = self.service.process_player_action(user_input)
            print("\n--- Narration ---")
            print(result.get('narration') if result.get('ok') else result.get('error'))
