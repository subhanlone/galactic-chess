import time
from typing import List, Optional, Tuple

from galactic_chess.ai.heuristic import HeuristicEvaluator
from galactic_chess.game.game_state import GameState
from galactic_chess.game.move import Move
from galactic_chess.game.pieces import PIECE_VALUES
from galactic_chess.utils.constants import DEFAULT_SEARCH_DEPTH


class MaxNSearch:
    """Max-N Algorithm for n-player games."""

    def __init__(self, evaluator: HeuristicEvaluator, max_depth: int = DEFAULT_SEARCH_DEPTH):
        self.evaluator = evaluator
        self.max_depth = max_depth
        self.nodes_explored = 0
        self.time_limit = 1.0
        self.start_time = 0.0
        self.time_expired = False

    def search(self, state: GameState) -> Optional[Move]:
        """Find best move for current player using Max-N"""
        self.nodes_explored = 0
        self.start_time = time.time()
        self.time_expired = False

        legal_moves = state.get_legal_moves(state.current_player)
        if not legal_moves:
            return None

        legal_moves = self._order_moves(legal_moves)

        best_move = legal_moves[0]
        best_score = float("-inf")

        for move in legal_moves:
            if time.time() - self.start_time > self.time_limit:
                break

            new_state = state.make_move(move)
            new_state.advance_turn()

            scores = self._max_n(new_state, self.max_depth - 1)
            if scores is None:
                break
            my_score = scores[state.current_player]

            if my_score > best_score:
                best_score = my_score
                best_move = move

        return best_move

    def _max_n(self, state: GameState, depth: int) -> Optional[Tuple[float, float, float]]:
        """Recursive Max-N search."""
        if self.nodes_explored % 20 == 0:
            if time.time() - self.start_time > self.time_limit:
                self.time_expired = True
                return None

        self.nodes_explored += 1

        if depth == 0 or state.is_game_over():
            return self._evaluate_all(state)

        current = state.current_player
        legal_moves = state.get_legal_moves(current)

        if not legal_moves:
            new_state = state.copy()
            new_state.advance_turn()
            return self._max_n(new_state, depth - 1)

        legal_moves = self._order_moves(legal_moves)

        best_scores = None
        best_my_score = float("-inf")

        for move in legal_moves:
            if self.time_expired:
                break

            new_state = state.make_move(move)
            new_state.advance_turn()

            scores = self._max_n(new_state, depth - 1)
            if scores is None:
                break

            if scores[current] > best_my_score:
                best_my_score = scores[current]
                best_scores = scores

        return best_scores if best_scores else self._evaluate_all(state)

    def _evaluate_all(self, state: GameState) -> Tuple[float, float, float]:
        scores = [self.evaluator.evaluate(state, faction) for faction in range(3)]
        return (scores[0], scores[1], scores[2])

    def _order_moves(self, moves: List[Move]) -> List[Move]:
        """Order moves for better search"""
        if len(moves) <= 10:
            return moves

        captures = []
        non_captures = []

        for move in moves:
            if move.captured:
                captures.append(move)
            else:
                non_captures.append(move)

        if len(captures) > 5:
            captures.sort(
                key=lambda m: PIECE_VALUES.get(m.captured.piece_type, 0),
                reverse=True,
            )

        return captures + non_captures
