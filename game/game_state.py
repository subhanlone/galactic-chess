import random
from typing import Dict, List, Optional, Set

from galactic_chess.game.hex import HexCoord
from galactic_chess.game.move import Move
from galactic_chess.game.pieces import Piece, PieceType
from galactic_chess.game.wormhole import Wormhole
from galactic_chess.utils.constants import (
    BOARD_RADIUS,
    MAX_MOVES_IMPORTANT,
    MAX_MOVES_TOTAL,
    WORMHOLE_DURATION,
    WORMHOLE_SPAWN_CHANCE,
)


class GameState:
    """Complete game state representation"""

    def __init__(self, board_radius: int = BOARD_RADIUS):
        self.board_radius = board_radius
        self.board: Dict[HexCoord, Optional[Piece]] = {}
        self.current_player = 0
        self.turn_number = 0
        self.wormholes: List[Wormhole] = []
        self.eliminated_players: Set[int] = set()
        self.move_history: List[Move] = []

        self._initialize_board()
        self._place_initial_pieces()

    def _initialize_board(self) -> None:
        """Create all valid hexes on the board"""
        for q in range(-self.board_radius, self.board_radius + 1):
            r1 = max(-self.board_radius, -q - self.board_radius)
            r2 = min(self.board_radius, -q + self.board_radius)
            for r in range(r1, r2 + 1):
                self.board[HexCoord(q, r)] = None

    def _place_initial_pieces(self) -> None:
        """Place starting pieces for all three factions"""
        faction_starts = [
            HexCoord(0, -self.board_radius),
            HexCoord(-self.board_radius, self.board_radius),
            HexCoord(self.board_radius, 0),
        ]

        for faction, start in enumerate(faction_starts):
            self._place_faction_pieces(faction, start)

    def _place_faction_pieces(self, faction: int, commander_pos: HexCoord) -> None:
        """Place all pieces for a faction"""
        if commander_pos in self.board:
            self.board[commander_pos] = Piece(PieceType.COMMANDER, faction)

        neighbors = [h for h in commander_pos.neighbors() if h in self.board]

        piece_types = [
            PieceType.CRUISER,
            PieceType.CRUISER,
            PieceType.INTERCEPTOR,
            PieceType.INTERCEPTOR,
            PieceType.DESTROYER,
            PieceType.DESTROYER,
        ]

        for i, neighbor in enumerate(neighbors[: len(piece_types)]):
            self.board[neighbor] = Piece(piece_types[i], faction)

        second_ring = set()
        for neighbor in neighbors:
            for h in neighbor.neighbors():
                if h in self.board and self.board[h] is None and h != commander_pos:
                    second_ring.add(h)

        for pos in list(second_ring)[:4]:
            self.board[pos] = Piece(PieceType.SCOUT, faction)

    def get_valid_hexes(self) -> List[HexCoord]:
        """Get all valid hex positions"""
        return list(self.board.keys())

    def get_piece(self, pos: HexCoord) -> Optional[Piece]:
        """Get piece at position"""
        return self.board.get(pos)

    def get_faction_pieces(self, faction: int) -> Dict[HexCoord, Piece]:
        """Get all pieces belonging to a faction"""
        return {
            pos: piece
            for pos, piece in self.board.items()
            if piece is not None and piece.faction == faction
        }

    def is_valid_hex(self, pos: HexCoord) -> bool:
        """Check if position is on the board"""
        return pos in self.board

    def get_wormhole_exit(self, pos: HexCoord) -> Optional[HexCoord]:
        """Get wormhole exit if piece enters at pos"""
        for wormhole in self.wormholes:
            if wormhole.entry == pos:
                return wormhole.exit
            if wormhole.exit == pos:
                return wormhole.entry
        return None

    def spawn_wormhole(self) -> None:
        """Randomly spawn a wormhole on the board"""
        if random.random() < WORMHOLE_SPAWN_CHANCE:
            empty_hexes = [h for h, p in self.board.items() if p is None]
            if len(empty_hexes) >= 2:
                entry, exit = random.sample(empty_hexes, 2)
                self.wormholes.append(Wormhole(entry, exit, WORMHOLE_DURATION))

    def update_wormholes(self) -> None:
        """Update wormhole timers and remove expired ones"""
        self.wormholes = [w for w in self.wormholes if not w.tick()]

    def get_legal_moves(self, faction: int) -> List[Move]:
        """Get all legal moves for a faction - WITH SMART LIMIT"""
        moves: List[Move] = []
        pieces = self.get_faction_pieces(faction)

        important_pieces = []
        other_pieces = []

        for pos, piece in pieces.items():
            if piece.piece_type in [
                PieceType.COMMANDER,
                PieceType.CRUISER,
                PieceType.INTERCEPTOR,
            ]:
                important_pieces.append((pos, piece))
            else:
                other_pieces.append((pos, piece))

        for pos, piece in important_pieces:
            piece_moves = self._get_piece_moves(pos, piece)
            moves.extend(piece_moves)

            if len(moves) >= MAX_MOVES_IMPORTANT:
                return moves[:MAX_MOVES_IMPORTANT]

        for pos, piece in other_pieces:
            piece_moves = self._get_piece_moves(pos, piece)
            moves.extend(piece_moves)

            if len(moves) >= MAX_MOVES_TOTAL:
                break

        return moves[:MAX_MOVES_TOTAL]

    def _get_piece_moves(self, pos: HexCoord, piece: Piece) -> List[Move]:
        """Get all valid moves for a specific piece"""
        moves: List[Move] = []

        if piece.piece_type == PieceType.COMMANDER:
            moves.extend(self._get_commander_moves(pos, piece))
        elif piece.piece_type == PieceType.CRUISER:
            moves.extend(self._get_cruiser_moves(pos, piece))
        elif piece.piece_type == PieceType.INTERCEPTOR:
            moves.extend(self._get_interceptor_moves(pos, piece))
        elif piece.piece_type == PieceType.DESTROYER:
            moves.extend(self._get_destroyer_moves(pos, piece))
        elif piece.piece_type == PieceType.SCOUT:
            moves.extend(self._get_scout_moves(pos, piece))

        moves.extend(self._get_wormhole_moves(pos, piece, moves))

        return moves

    def _get_commander_moves(self, pos: HexCoord, piece: Piece) -> List[Move]:
        """Commander moves to any adjacent hex"""
        moves: List[Move] = []
        for neighbor in pos.neighbors():
            if self.is_valid_hex(neighbor):
                target = self.get_piece(neighbor)
                if target is None or target.faction != piece.faction:
                    moves.append(Move(pos, neighbor, piece, target))
        return moves

    def _get_cruiser_moves(self, pos: HexCoord, piece: Piece) -> List[Move]:
        """Cruiser moves in straight lines (like rook)"""
        moves: List[Move] = []
        directions = [
            HexCoord(1, 0),
            HexCoord(1, -1),
            HexCoord(0, -1),
            HexCoord(-1, 0),
            HexCoord(-1, 1),
            HexCoord(0, 1),
        ]

        for direction in directions:
            current = pos + direction
            while self.is_valid_hex(current):
                target = self.get_piece(current)
                if target is None:
                    moves.append(Move(pos, current, piece))
                elif target.faction != piece.faction:
                    moves.append(Move(pos, current, piece, target))
                    break
                else:
                    break
                current = current + direction

        return moves

    def _get_interceptor_moves(self, pos: HexCoord, piece: Piece) -> List[Move]:
        """Interceptor jumps to specific positions (like knight)"""
        moves: List[Move] = []
        jump_offsets = [
            HexCoord(2, -1),
            HexCoord(1, -2),
            HexCoord(-1, -1),
            HexCoord(-2, 1),
            HexCoord(-1, 2),
            HexCoord(1, 1),
            HexCoord(2, 0),
            HexCoord(0, -2),
            HexCoord(-2, 0),
            HexCoord(0, 2),
            HexCoord(2, -2),
            HexCoord(-2, 2),
        ]

        for offset in jump_offsets:
            target_pos = pos + offset
            if self.is_valid_hex(target_pos):
                target = self.get_piece(target_pos)
                if target is None or target.faction != piece.faction:
                    moves.append(Move(pos, target_pos, piece, target))

        return moves

    def _get_destroyer_moves(self, pos: HexCoord, piece: Piece) -> List[Move]:
        """Destroyer moves diagonally on hex grid"""
        moves: List[Move] = []
        diagonal_directions = [
            HexCoord(1, -1),
            HexCoord(-1, 1),
            HexCoord(1, 1),
            HexCoord(-1, -1),
        ]

        max_steps = 4

        for direction in diagonal_directions:
            current = pos + direction
            steps = 0
            while self.is_valid_hex(current) and steps < max_steps:
                target = self.get_piece(current)
                if target is None:
                    moves.append(Move(pos, current, piece))
                elif target.faction != piece.faction:
                    moves.append(Move(pos, current, piece, target))
                    break
                else:
                    break
                current = current + direction
                steps += 1

        return moves

    def _get_scout_moves(self, pos: HexCoord, piece: Piece) -> List[Move]:
        """Scout moves 1-2 hexes forward, captures diagonally"""
        moves: List[Move] = []

        forward_directions = {
            0: [HexCoord(0, 1), HexCoord(1, 0), HexCoord(-1, 1)],
            1: [HexCoord(1, -1), HexCoord(1, 0), HexCoord(0, -1)],
            2: [HexCoord(-1, 0), HexCoord(-1, 1), HexCoord(0, 1)],
        }

        faction_forward = forward_directions.get(piece.faction, [])

        for direction in faction_forward:
            target_pos = pos + direction
            if self.is_valid_hex(target_pos) and self.get_piece(target_pos) is None:
                moves.append(Move(pos, target_pos, piece))

                if not piece.has_moved:
                    target_pos2 = target_pos + direction
                    if self.is_valid_hex(target_pos2) and self.get_piece(target_pos2) is None:
                        moves.append(Move(pos, target_pos2, piece))

        forward_positions = [pos + fd for fd in faction_forward]
        capture_directions = [n for n in pos.neighbors() if n not in forward_positions]

        for neighbor in capture_directions:
            if self.is_valid_hex(neighbor):
                target = self.get_piece(neighbor)
                if target is not None and target.faction != piece.faction:
                    moves.append(Move(pos, neighbor, piece, target))

        return moves

    def _get_wormhole_moves(
        self,
        pos: HexCoord,
        piece: Piece,
        existing_moves: List[Move],
    ) -> List[Move]:
        """Add wormhole-enhanced moves"""
        wormhole_moves: List[Move] = []
        seen_destinations = set()

        for move in existing_moves:
            wormhole_exit = self.get_wormhole_exit(move.end)

            if (
                wormhole_exit
                and self.is_valid_hex(wormhole_exit)
                and wormhole_exit != pos
                and wormhole_exit not in seen_destinations
            ):
                target = self.get_piece(wormhole_exit)
                if target is None or target.faction != piece.faction:
                    wormhole_moves.append(
                        Move(pos, wormhole_exit, piece, target, used_wormhole=True)
                    )
                    seen_destinations.add(wormhole_exit)

        return wormhole_moves

    def make_move(self, move: Move, track_history: bool = False) -> "GameState":
        """Execute a move and return new state - OPTIMIZED"""
        new_state = GameState.__new__(GameState)

        new_state.board_radius = self.board_radius
        new_state.current_player = self.current_player
        new_state.turn_number = self.turn_number
        new_state.eliminated_players = self.eliminated_players.copy()

        new_state.board = {}
        for pos, piece in self.board.items():
            if piece is not None:
                new_state.board[pos] = Piece(
                    piece.piece_type,
                    piece.faction,
                    piece.has_moved,
                )
            else:
                new_state.board[pos] = None

        new_state.wormholes = [
            Wormhole(w.entry, w.exit, w.turns_remaining) for w in self.wormholes
        ]

        if track_history:
            new_state.move_history = list(self.move_history)
            new_state.move_history.append(move)
        else:
            new_state.move_history = []

        new_state.board[move.start] = None
        moved_piece = Piece(move.piece.piece_type, move.piece.faction, True)
        new_state.board[move.end] = moved_piece

        if move.captured and move.captured.piece_type == PieceType.COMMANDER:
            new_state.eliminated_players.add(move.captured.faction)

        return new_state

    def advance_turn(self) -> None:
        """Move to next player's turn"""
        self.turn_number += 1

        for _ in range(3):
            self.current_player = (self.current_player + 1) % 3
            if self.current_player not in self.eliminated_players:
                break

        if self.current_player == 0:
            self.update_wormholes()
            self.spawn_wormhole()

    def is_game_over(self) -> bool:
        """Check if game has ended"""
        return len(self.eliminated_players) >= 2

    def get_winner(self) -> Optional[int]:
        """Get winning faction if game is over"""
        if self.is_game_over():
            for faction in range(3):
                if faction not in self.eliminated_players:
                    return faction
        return None

    def copy(self) -> "GameState":
        """Create a copy of the state - OPTIMIZED"""
        new_state = GameState.__new__(GameState)

        new_state.board_radius = self.board_radius
        new_state.current_player = self.current_player
        new_state.turn_number = self.turn_number
        new_state.eliminated_players = self.eliminated_players.copy()

        new_state.board = {}
        for pos, piece in self.board.items():
            if piece is not None:
                new_state.board[pos] = Piece(
                    piece.piece_type,
                    piece.faction,
                    piece.has_moved,
                )
            else:
                new_state.board[pos] = None

        new_state.wormholes = [
            Wormhole(w.entry, w.exit, w.turns_remaining) for w in self.wormholes
        ]
        new_state.move_history = []

        return new_state
