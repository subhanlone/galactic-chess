import time
from typing import List, Optional

from galactic_chess.ai.heuristic import HeuristicEvaluator
from galactic_chess.game.game_state import GameState
from galactic_chess.game.move import Move
from galactic_chess.game.pieces import PIECE_VALUES
from galactic_chess.utils.constants import DEFAULT_SEARCH_DEPTH


class ParanoidSearch:
    """Paranoid search for multi-player games."""

    def __init__(self, evaluator: HeuristicEvaluator, max_depth: int = DEFAULT_SEARCH_DEPTH):
        self.evaluator = evaluator
        self.max_depth = max_depth
        self.nodes_explored = 0
        self.time_limit = 1.0
        self.start_time = 0.0
        self.time_expired = False

    def search(self, state: GameState) -> Optional[Move]:
        """Find best move using Paranoid search"""
        self.nodes_explored = 0
        self.start_time = time.time()
        self.time_expired = False
        root_player = state.current_player

        legal_moves = state.get_legal_moves(root_player)
        if not legal_moves:
            return None

        legal_moves = self._order_moves(legal_moves)

        best_move = legal_moves[0]
        best_score = float("-inf")
        alpha = float("-inf")
        beta = float("inf")

        for move in legal_moves:
            if time.time() - self.start_time > self.time_limit:
                break

            new_state = state.make_move(move)
            new_state.advance_turn()

            score = self._paranoid(new_state, self.max_depth - 1, alpha, beta, root_player)

            if score > best_score:
                best_score = score
                best_move = move

            alpha = max(alpha, score)

        return best_move

    def _paranoid(
        self,
        state: GameState,
        depth: int,
        alpha: float,
        beta: float,
        root_player: int,
    ) -> float:
        """Paranoid minimax with alpha-beta pruning."""
        if self.nodes_explored % 20 == 0:
            if time.time() - self.start_time > self.time_limit:
                self.time_expired = True
                return self.evaluator.evaluate(state, root_player)

        self.nodes_explored += 1

        if depth == 0 or state.is_game_over() or self.time_expired:
            return self.evaluator.evaluate(state, root_player)

        current = state.current_player
        legal_moves = state.get_legal_moves(current)

        if not legal_moves:
            new_state = state.copy()
            new_state.advance_turn()
            return self._paranoid(new_state, depth - 1, alpha, beta, root_player)

        legal_moves = self._order_moves(legal_moves)

        if current == root_player:
            value = float("-inf")
            for move in legal_moves:
                if self.time_expired:
                    break
                new_state = state.make_move(move)
                new_state.advance_turn()
                value = max(
                    value,
                    self._paranoid(new_state, depth - 1, alpha, beta, root_player),
                )
                alpha = max(alpha, value)
                if beta <= alpha:
                    break
            return value

        value = float("inf")
        for move in legal_moves:
            if self.time_expired:
                break
            new_state = state.make_move(move)
            new_state.advance_turn()
            value = min(
                value,
                self._paranoid(new_state, depth - 1, alpha, beta, root_player),
            )
            beta = min(beta, value)
            if beta <= alpha:
                break

        return value

    def _order_moves(self, moves: List[Move]) -> List[Move]:
        """Order moves for better pruning"""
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
