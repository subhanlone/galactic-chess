import random
from dataclasses import dataclass
from typing import Optional

from galactic_chess.game.game_state import GameState
from galactic_chess.game.hex import HexCoord
from galactic_chess.game.pieces import PIECE_VALUES, PieceType


@dataclass
class HeuristicWeights:
    """Tunable weights for heuristic evaluation"""

    material: float = 1.0
    position: float = 0.3
    mobility: float = 0.2
    king_safety: float = 0.5
    center_control: float = 0.15
    threat: float = 0.25

    def to_dict(self) -> dict:
        return {
            "material": self.material,
            "position": self.position,
            "mobility": self.mobility,
            "king_safety": self.king_safety,
            "center_control": self.center_control,
            "threat": self.threat,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "HeuristicWeights":
        return cls(**data)

    def mutate(self, rate: float = 0.1) -> "HeuristicWeights":
        """Create mutated copy for self-play learning"""
        return HeuristicWeights(
            material=max(0.1, self.material + random.gauss(0, rate)),
            position=max(0.0, self.position + random.gauss(0, rate)),
            mobility=max(0.0, self.mobility + random.gauss(0, rate)),
            king_safety=max(0.0, self.king_safety + random.gauss(0, rate)),
            center_control=max(0.0, self.center_control + random.gauss(0, rate)),
            threat=max(0.0, self.threat + random.gauss(0, rate)),
        )


class HeuristicEvaluator:
    """Evaluates game states for the AI"""

    def __init__(self, weights: Optional[HeuristicWeights] = None):
        self.weights = weights if weights is not None else HeuristicWeights()

    def evaluate(self, state: GameState, faction: int) -> float:
        """Evaluate state with full heuristics"""
        if faction in state.eliminated_players:
            return -10000

        commander_alive = False
        for piece in state.board.values():
            if piece and piece.faction == faction and piece.piece_type == PieceType.COMMANDER:
                commander_alive = True
                break

        if not commander_alive:
            return -10000

        score = 0.0
        score += self._material_score(state, faction) * self.weights.material
        score += self._position_score(state, faction) * self.weights.position
        score += self._commander_safety(state, faction) * self.weights.king_safety
        score += self._center_control(state, faction) * self.weights.center_control

        return score

    def _material_score(self, state: GameState, faction: int) -> float:
        """Calculate material advantage"""
        score = 0
        for piece in state.board.values():
            if piece is not None:
                value = PIECE_VALUES[piece.piece_type]
                if piece.faction == faction:
                    score += value
                else:
                    score -= value / 2
        return score

    def _position_score(self, state: GameState, faction: int) -> float:
        """Evaluate piece positioning"""
        score = 0
        center = HexCoord(0, 0)

        for pos, piece in state.board.items():
            if piece is not None and piece.faction == faction:
                dist = pos.distance(center)
                score += max(0, state.board_radius - dist) * 2

        return score

    def _mobility_score(self, state: GameState, faction: int) -> float:
        """Evaluate movement options"""
        moves = state.get_legal_moves(faction)
        return len(moves)

    def _commander_safety(self, state: GameState, faction: int) -> float:
        """Evaluate how safe the commander is"""
        score = 0

        commander_pos = None
        for pos, piece in state.board.items():
            if piece and piece.faction == faction and piece.piece_type == PieceType.COMMANDER:
                commander_pos = pos
                break

        if commander_pos is None:
            return -1000

        for neighbor in commander_pos.neighbors():
            if state.is_valid_hex(neighbor):
                piece = state.get_piece(neighbor)
                if piece and piece.faction == faction:
                    score += 10
                elif piece and piece.faction != faction:
                    score -= 15

        return score

    def _center_control(self, state: GameState, faction: int) -> float:
        """Evaluate control of central hexes"""
        score = 0
        center = HexCoord(0, 0)
        central_hexes = [center] + center.neighbors()

        for hex_pos in central_hexes:
            if state.is_valid_hex(hex_pos):
                piece = state.get_piece(hex_pos)
                if piece and piece.faction == faction:
                    score += 15

        return score

    def _threat_score(self, state: GameState, faction: int) -> float:
        """Evaluate pieces we threaten vs pieces threatening us"""
        score = 0

        our_moves = state.get_legal_moves(faction)
        for move in our_moves:
            if move.captured:
                score += PIECE_VALUES[move.captured.piece_type] * 0.1

        for enemy in range(3):
            if enemy != faction and enemy not in state.eliminated_players:
                enemy_moves = state.get_legal_moves(enemy)
                for move in enemy_moves:
                    if move.captured and move.captured.faction == faction:
                        score -= PIECE_VALUES[move.captured.piece_type] * 0.15

        return score
