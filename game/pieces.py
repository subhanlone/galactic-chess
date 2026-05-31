from dataclasses import dataclass
from enum import Enum

from galactic_chess.utils.constants import FACTION_NAMES


class PieceType(Enum):
    """Different piece types with unique movement abilities"""

    COMMANDER = "Commander"
    CRUISER = "Cruiser"
    INTERCEPTOR = "Interceptor"
    SCOUT = "Scout"
    DESTROYER = "Destroyer"


PIECE_VALUES = {
    PieceType.COMMANDER: 1000,
    PieceType.CRUISER: 50,
    PieceType.INTERCEPTOR: 35,
    PieceType.DESTROYER: 35,
    PieceType.SCOUT: 10,
}


@dataclass
class Piece:
    """Represents a game piece"""

    piece_type: PieceType
    faction: int
    has_moved: bool = False

    def __repr__(self) -> str:
        return f"{FACTION_NAMES[self.faction][:3]}_{self.piece_type.value[:3]}"
