from dataclasses import dataclass

from galactic_chess.game.hex import HexCoord


@dataclass
class Wormhole:
    """Dynamic wormhole that connects two hexes"""

    entry: HexCoord
    exit: HexCoord
    turns_remaining: int

    def tick(self) -> bool:
        """Decrease timer, return True if expired"""
        self.turns_remaining -= 1
        return self.turns_remaining <= 0
