from dataclasses import dataclass
from typing import Optional

from galactic_chess.game.hex import HexCoord
from galactic_chess.game.pieces import Piece


@dataclass
class Move:
    """Represents a game move"""

    start: HexCoord
    end: HexCoord
    piece: Piece
    captured: Optional[Piece] = None
    used_wormhole: bool = False

    def __repr__(self) -> str:
        capture_str = f" x{self.captured.piece_type.value[:3]}" if self.captured else ""
        wormhole_str = " (wormhole)" if self.used_wormhole else ""
        return (
            f"{self.piece.piece_type.value[:3]}: ({self.start.q},{self.start.r}) -> "
            f"({self.end.q},{self.end.r}){capture_str}{wormhole_str}"
        )
