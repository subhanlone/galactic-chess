import math
from dataclasses import dataclass
from typing import List, Tuple


@dataclass(frozen=True)
class HexCoord:
    """Axial coordinate system for hexagonal grid"""

    q: int
    r: int

    @property
    def s(self) -> int:
        """Third coordinate (q + r + s = 0)"""
        return -self.q - self.r

    def __add__(self, other: "HexCoord") -> "HexCoord":
        return HexCoord(self.q + other.q, self.r + other.r)

    def __sub__(self, other: "HexCoord") -> "HexCoord":
        return HexCoord(self.q - other.q, self.r - other.r)

    def distance(self, other: "HexCoord") -> int:
        """Manhattan distance in hex coordinates"""
        return (abs(self.q - other.q) + abs(self.r - other.r) + abs(self.s - other.s)) // 2

    def neighbors(self) -> List["HexCoord"]:
        """Get all 6 neighboring hexes"""
        directions = [
            HexCoord(1, 0),
            HexCoord(1, -1),
            HexCoord(0, -1),
            HexCoord(-1, 0),
            HexCoord(-1, 1),
            HexCoord(0, 1),
        ]
        return [self + d for d in directions]

    def to_pixel(self, size: float, offset: Tuple[float, float] = (0, 0)) -> Tuple[float, float]:
        """Convert hex coordinate to pixel position"""
        x = size * (3 / 2 * self.q) + offset[0]
        y = size * (math.sqrt(3) / 2 * self.q + math.sqrt(3) * self.r) + offset[1]
        return (x, y)


def pixel_to_hex(x: float, y: float, size: float, offset: Tuple[float, float]) -> HexCoord:
    """Convert pixel position to hex coordinate"""
    x -= offset[0]
    y -= offset[1]
    q = (2 / 3 * x) / size
    r = (-1 / 3 * x + math.sqrt(3) / 3 * y) / size
    return cube_round(q, r)


def cube_round(q: float, r: float) -> HexCoord:
    """Round fractional hex coordinates to nearest hex"""
    s = -q - r
    rq = round(q)
    rr = round(r)
    rs = round(s)

    q_diff = abs(rq - q)
    r_diff = abs(rr - r)
    s_diff = abs(rs - s)

    if q_diff > r_diff and q_diff > s_diff:
        rq = -rr - rs
    elif r_diff > s_diff:
        rr = -rq - rs

    return HexCoord(int(rq), int(rr))
