from typing import Optional

from galactic_chess.ai.heuristic import HeuristicEvaluator, HeuristicWeights
from galactic_chess.ai.maxn import MaxNSearch
from galactic_chess.ai.paranoid import ParanoidSearch
from galactic_chess.game.game_state import GameState
from galactic_chess.game.move import Move
from galactic_chess.utils.constants import DEFAULT_SEARCH_DEPTH


class AIAgent:
    """AI player that can use different search algorithms"""

    def __init__(
        self,
        faction: int,
        algorithm: str = "maxn",
        depth: int = DEFAULT_SEARCH_DEPTH,
        weights: Optional[HeuristicWeights] = None,
    ):
        self.faction = faction
        self.algorithm = algorithm
        self.depth = depth
        self.evaluator = HeuristicEvaluator(weights)

        if algorithm == "maxn":
            self.searcher = MaxNSearch(self.evaluator, depth)
        elif algorithm == "paranoid":
            self.searcher = ParanoidSearch(self.evaluator, depth)
        else:
            self.searcher = MaxNSearch(self.evaluator, depth)

    def get_move(self, state: GameState) -> Optional[Move]:
        """Get the best move for current state"""
        return self.searcher.search(state)

    def get_stats(self) -> dict:
        """Get search statistics"""
        return {
            "nodes_explored": self.searcher.nodes_explored,
            "algorithm": self.algorithm,
            "depth": self.depth,
        }
