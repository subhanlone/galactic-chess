import json
import random
from typing import List, Optional

from galactic_chess.ai.agent import AIAgent
from galactic_chess.ai.heuristic import HeuristicWeights
from galactic_chess.game.game_state import GameState


class SelfPlayLearner:
    """Learns better heuristic weights through self-play"""

    def __init__(self, games_per_generation: int = 10, population_size: int = 6):
        self.games_per_generation = games_per_generation
        self.population_size = population_size
        self.generation = 0
        self.best_weights = HeuristicWeights()
        self.history = []

    def run_generation(self, callback=None) -> HeuristicWeights:
        """Run one generation of self-play evolution"""
        self.generation += 1

        population = [self.best_weights]
        for _ in range(self.population_size - 1):
            population.append(self.best_weights.mutate())

        wins = [0] * len(population)
        match_count = 0
        total_matches = self.games_per_generation

        for _ in range(self.games_per_generation):
            assignments = random.sample(range(len(population)), 3)

            agents = [
                AIAgent(i, "maxn", depth=1, weights=population[assignments[i]])
                for i in range(3)
            ]

            winner = self._play_game(agents)

            if winner is not None:
                wins[assignments[winner]] += 1

            match_count += 1
            if callback:
                callback(match_count, total_matches, self.generation)

        best_idx = wins.index(max(wins))
        self.best_weights = population[best_idx]

        self.history.append(
            {
                "generation": self.generation,
                "best_wins": max(wins),
                "weights": self.best_weights.to_dict(),
            }
        )

        return self.best_weights

    def _play_game(self, agents: List[AIAgent], max_turns: int = 50) -> Optional[int]:
        """Play a complete game, return winner"""
        state = GameState()

        for _ in range(max_turns):
            if state.is_game_over():
                return state.get_winner()

            current_agent = agents[state.current_player]
            move = current_agent.get_move(state)

            if move:
                state = state.make_move(move)

            state.advance_turn()

        return None

    def save_weights(self, filename: str) -> None:
        """Save best weights to file"""
        with open(filename, "w") as handle:
            json.dump(
                {
                    "generation": self.generation,
                    "weights": self.best_weights.to_dict(),
                    "history": self.history,
                },
                handle,
                indent=2,
            )

    def load_weights(self, filename: str) -> None:
        """Load weights from file"""
        with open(filename, "r") as handle:
            data = json.load(handle)
            self.generation = data["generation"]
            self.best_weights = HeuristicWeights.from_dict(data["weights"])
            self.history = data.get("history", [])
