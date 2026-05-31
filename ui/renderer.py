import math
import queue
import random
import threading
from typing import List, Optional, Tuple

import pygame

from galactic_chess.ai.agent import AIAgent
from galactic_chess.ai.learning import SelfPlayLearner
from galactic_chess.game.game_state import GameState
from galactic_chess.game.hex import HexCoord, pixel_to_hex
from galactic_chess.game.move import Move
from galactic_chess.game.pieces import Piece, PieceType
from galactic_chess.game.wormhole import Wormhole
from galactic_chess.utils.constants import (
    BOARD_RADIUS,
    COLORS,
    DEFAULT_SEARCH_DEPTH,
    FACTION_COLORS,
    FACTION_NAMES,
    FPS,
    HEX_SIZE,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    WORMHOLE_DURATION,
)


class Button:
    """Simple UI button"""

    def __init__(self, x: int, y: int, width: int, height: int, text: str, callback=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.callback = callback
        self.hovered = False

    def draw(self, screen, font) -> None:
        color = COLORS["button_hover"] if self.hovered else COLORS["button"]
        pygame.draw.rect(screen, color, self.rect, border_radius=5)
        pygame.draw.rect(screen, COLORS["text"], self.rect, 2, border_radius=5)

        text_surf = font.render(self.text, True, COLORS["text"])
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)

    def handle_event(self, event) -> bool:
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos) and self.callback:
                self.callback()
                return True
        return False


class GalacticChessUI:
    """Main game UI with pygame"""

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Galactic Chess - 3-Player Strategy Game")
        self.clock = pygame.time.Clock()

        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 32)
        self.font_small = pygame.font.Font(None, 24)

        self.game_state = GameState()
        self.selected_hex = None
        self.valid_moves: List[Move] = []
        self.hover_hex = None

        self.board_offset = (SCREEN_WIDTH // 3, SCREEN_HEIGHT // 2)

        self.player_types = ["human", "ai_maxn", "ai_paranoid"]
        self.ai_agents = {}
        self._setup_ai_agents()

        self.message = "Welcome to Galactic Chess!"
        self.thinking = False
        self.game_over = False

        self.animation_frame = 0

        self.buttons = self._create_buttons()

        self.learner = SelfPlayLearner(games_per_generation=5, population_size=4)
        self.learning_active = False

        self.ai_move_queue = queue.Queue()
        self.ai_thread = None
        self.ai_computing = False

        self.selfplay_queue = queue.Queue()
        self.selfplay_thread = None
        self.selfplay_progress = {"current": 0, "total": 0, "generation": 0}

    def _run_selfplay_threaded(self) -> None:
        """Run self-play learning in background thread"""
        try:
            def progress_callback(match, total, generation):
                self.selfplay_progress = {
                    "current": match,
                    "total": total,
                    "generation": generation,
                }

            best_weights = self.learner.run_generation(callback=progress_callback)
            self.selfplay_queue.put(("success", best_weights))
        except Exception as exc:
            self.selfplay_queue.put(("error", str(exc)))

    def check_selfplay_progress(self) -> None:
        """Check self-play progress and update UI"""
        if self.learning_active:
            prog = self.selfplay_progress
            if prog["total"] > 0:
                self.message = (
                    f"Learning Gen {prog['generation']}: {prog['current']}/{prog['total']} games"
                )

            try:
                result = self.selfplay_queue.get_nowait()
                status = result[0]

                if status == "success":
                    best_weights = result[1]
                    self.message = f"Learning complete! Gen {self.learner.generation}"
                    for _, agent in self.ai_agents.items():
                        agent.evaluator.weights = best_weights
                elif status == "error":
                    self.message = f"Learning error: {result[1]}"

                self.learning_active = False
                self.selfplay_progress = {"current": 0, "total": 0, "generation": 0}
            except queue.Empty:
                pass

    def _compute_ai_move_threaded(self, agent: AIAgent, state: GameState) -> None:
        """Run AI computation in background thread"""
        try:
            move = agent.get_move(state)
            stats = agent.get_stats()
            self.ai_move_queue.put(("success", move, stats))
        except Exception as exc:
            self.ai_move_queue.put(("error", str(exc), None))

    def _setup_ai_agents(self) -> None:
        """Initialize AI agents"""
        for i, ptype in enumerate(self.player_types):
            if ptype.startswith("ai"):
                algorithm = "maxn" if "maxn" in ptype else "paranoid"
                self.ai_agents[i] = AIAgent(i, algorithm, depth=DEFAULT_SEARCH_DEPTH)

    def _create_buttons(self) -> List[Button]:
        """Create UI buttons"""
        buttons = []
        panel_x = SCREEN_WIDTH - 280

        buttons.append(Button(panel_x, 400, 250, 40, "New Game", self._new_game))
        buttons.append(
            Button(panel_x, 450, 250, 40, "Toggle P1 AI", lambda: self._toggle_player(0))
        )
        buttons.append(
            Button(panel_x, 500, 250, 40, "Toggle P2 AI", lambda: self._toggle_player(1))
        )
        buttons.append(
            Button(panel_x, 550, 250, 40, "Toggle P3 AI", lambda: self._toggle_player(2))
        )
        buttons.append(Button(panel_x, 600, 250, 40, "Run Self-Play", self._run_self_play))
        buttons.append(
            Button(panel_x, 650, 250, 40, "Spawn Wormhole", self._spawn_wormhole)
        )

        return buttons

    def _new_game(self) -> None:
        """Start a new game"""
        self.game_state = GameState(BOARD_RADIUS)
        self.selected_hex = None
        self.valid_moves = []
        self.game_over = False
        self.message = "New game started!"
        self._setup_ai_agents()

    def _toggle_player(self, player: int) -> None:
        """Toggle player between human and AI"""
        current = self.player_types[player]
        if current == "human":
            self.player_types[player] = "ai_maxn"
            self.ai_agents[player] = AIAgent(player, "maxn", depth=DEFAULT_SEARCH_DEPTH)
        elif current == "ai_maxn":
            self.player_types[player] = "ai_paranoid"
            self.ai_agents[player] = AIAgent(player, "paranoid", depth=DEFAULT_SEARCH_DEPTH)
        else:
            self.player_types[player] = "human"
            if player in self.ai_agents:
                del self.ai_agents[player]

        self.message = f"Player {player + 1} is now {self.player_types[player]}"

    def _spawn_wormhole(self) -> None:
        """Manually spawn a wormhole"""
        empty_hexes = [h for h, p in self.game_state.board.items() if p is None]
        if len(empty_hexes) >= 2:
            entry, exit = random.sample(empty_hexes, 2)
            self.game_state.wormholes.append(Wormhole(entry, exit, WORMHOLE_DURATION + 2))
            self.message = "Wormhole spawned!"

    def _run_self_play(self) -> None:
        """Run self-play learning - threaded"""
        if self.learning_active:
            self.message = "Self-play already running!"
            return

        if self.selfplay_thread is None or not self.selfplay_thread.is_alive():
            self.learning_active = True
            self.message = "Starting self-play learning..."
            self.selfplay_progress = {"current": 0, "total": 0, "generation": 0}

            self.selfplay_thread = threading.Thread(
                target=self._run_selfplay_threaded,
                daemon=True,
            )
            self.selfplay_thread.start()

    def draw_hex(
        self,
        pos: HexCoord,
        color: Tuple[int, int, int],
        outline_color: Optional[Tuple[int, int, int]] = None,
    ) -> None:
        """Draw a hexagon at the given position"""
        center = pos.to_pixel(HEX_SIZE, self.board_offset)

        corners = []
        for i in range(6):
            angle = math.pi / 3 * i + math.pi / 6
            x = center[0] + HEX_SIZE * math.cos(angle)
            y = center[1] + HEX_SIZE * math.sin(angle)
            corners.append((x, y))

        pygame.draw.polygon(self.screen, color, corners)

        if outline_color:
            pygame.draw.polygon(self.screen, outline_color, corners, 2)

    def draw_piece(self, pos: HexCoord, piece: Piece) -> None:
        """Draw a piece at the given position"""
        center = pos.to_pixel(HEX_SIZE, self.board_offset)
        color = FACTION_COLORS[piece.faction]

        if piece.piece_type == PieceType.COMMANDER:
            self._draw_star(center, HEX_SIZE * 0.6, color)
        elif piece.piece_type == PieceType.CRUISER:
            self._draw_diamond(center, HEX_SIZE * 0.5, color)
        elif piece.piece_type == PieceType.INTERCEPTOR:
            self._draw_triangle(center, HEX_SIZE * 0.5, color)
        elif piece.piece_type == PieceType.DESTROYER:
            self._draw_square(center, HEX_SIZE * 0.4, color)
        else:
            pygame.draw.circle(
                self.screen,
                color,
                (int(center[0]), int(center[1])),
                int(HEX_SIZE * 0.35),
            )

        pygame.draw.circle(
            self.screen,
            (255, 255, 255),
            (int(center[0]), int(center[1])),
            int(HEX_SIZE * 0.4),
            2,
        )

    def _draw_star(self, center: Tuple[float, float], size: float, color: Tuple[int, int, int]) -> None:
        """Draw a star shape"""
        points = []
        for i in range(10):
            angle = math.pi / 2 + i * math.pi / 5
            radius = size if i % 2 == 0 else size * 0.5
            x = center[0] + radius * math.cos(angle)
            y = center[1] - radius * math.sin(angle)
            points.append((x, y))
        pygame.draw.polygon(self.screen, color, points)

    def _draw_diamond(self, center: Tuple[float, float], size: float, color: Tuple[int, int, int]) -> None:
        """Draw a diamond shape"""
        points = [
            (center[0], center[1] - size),
            (center[0] + size, center[1]),
            (center[0], center[1] + size),
            (center[0] - size, center[1]),
        ]
        pygame.draw.polygon(self.screen, color, points)

    def _draw_triangle(self, center: Tuple[float, float], size: float, color: Tuple[int, int, int]) -> None:
        """Draw a triangle shape"""
        points = [
            (center[0], center[1] - size),
            (center[0] + size * 0.866, center[1] + size * 0.5),
            (center[0] - size * 0.866, center[1] + size * 0.5),
        ]
        pygame.draw.polygon(self.screen, color, points)

    def _draw_square(self, center: Tuple[float, float], size: float, color: Tuple[int, int, int]) -> None:
        """Draw a square shape"""
        rect = pygame.Rect(center[0] - size, center[1] - size, size * 2, size * 2)
        pygame.draw.rect(self.screen, color, rect)

    def draw_wormhole(self, pos: HexCoord) -> None:
        """Draw wormhole effect"""
        center = pos.to_pixel(HEX_SIZE, self.board_offset)

        glow_size = HEX_SIZE * 0.7 + math.sin(self.animation_frame * 0.1) * 5

        for i in range(3):
            alpha = 150 - i * 40
            size = glow_size + i * 5
            surface = pygame.Surface((int(size * 2), int(size * 2)), pygame.SRCALPHA)
            pygame.draw.circle(
                surface,
                (*COLORS["wormhole_glow"], alpha),
                (int(size), int(size)),
                int(size),
            )
            self.screen.blit(surface, (center[0] - size, center[1] - size))

        pygame.draw.circle(
            self.screen,
            COLORS["wormhole"],
            (int(center[0]), int(center[1])),
            int(HEX_SIZE * 0.4),
        )

    def draw_board(self) -> None:
        """Draw the complete game board"""
        for pos in self.game_state.get_valid_hexes():
            if pos == self.selected_hex:
                color = COLORS["selected"]
            elif pos == self.hover_hex:
                color = COLORS["hex_hover"]
            elif any(m.end == pos for m in self.valid_moves):
                color = COLORS["valid_move"]
            else:
                color = COLORS["hex_fill"]

            self.draw_hex(pos, color, COLORS["hex_outline"])

        for wormhole in self.game_state.wormholes:
            self.draw_wormhole(wormhole.entry)
            self.draw_wormhole(wormhole.exit)

            start = wormhole.entry.to_pixel(HEX_SIZE, self.board_offset)
            end = wormhole.exit.to_pixel(HEX_SIZE, self.board_offset)
            pygame.draw.line(self.screen, COLORS["wormhole"], start, end, 2)

        for pos, piece in self.game_state.board.items():
            if piece is not None:
                self.draw_piece(pos, piece)

    def draw_panel(self) -> None:
        """Draw the side panel with game info"""
        panel_rect = pygame.Rect(SCREEN_WIDTH - 300, 0, 300, SCREEN_HEIGHT)
        pygame.draw.rect(self.screen, COLORS["panel_bg"], panel_rect)
        pygame.draw.line(
            self.screen,
            COLORS["text"],
            (SCREEN_WIDTH - 300, 0),
            (SCREEN_WIDTH - 300, SCREEN_HEIGHT),
            2,
        )

        y = 20

        title = self.font_large.render("Galactic Chess", True, COLORS["text"])
        self.screen.blit(title, (SCREEN_WIDTH - 280, y))
        y += 50

        current = self.game_state.current_player
        if current not in self.game_state.eliminated_players:
            player_text = f"Turn: {FACTION_NAMES[current]}"
            color = FACTION_COLORS[current]
        else:
            player_text = "Game Over!"
            color = COLORS["text"]

        text = self.font_medium.render(player_text, True, color)
        self.screen.blit(text, (SCREEN_WIDTH - 280, y))
        y += 35

        if current < len(self.player_types):
            ptype = self.player_types[current]
            type_text = f"({ptype})"
            text = self.font_small.render(type_text, True, COLORS["text"])
            self.screen.blit(text, (SCREEN_WIDTH - 280, y))
        y += 30

        turn_text = f"Turn: {self.game_state.turn_number}"
        text = self.font_small.render(turn_text, True, COLORS["text"])
        self.screen.blit(text, (SCREEN_WIDTH - 280, y))
        y += 30

        y += 10
        text = self.font_medium.render("Factions:", True, COLORS["text"])
        self.screen.blit(text, (SCREEN_WIDTH - 280, y))
        y += 30

        for faction in range(3):
            status = (
                "ELIMINATED" if faction in self.game_state.eliminated_players else "Active"
            )
            pieces = len(self.game_state.get_faction_pieces(faction))
            text = f"{FACTION_NAMES[faction][:10]}: {status} ({pieces}p)"
            color = FACTION_COLORS[faction]
            if faction in self.game_state.eliminated_players:
                color = (100, 100, 100)

            surf = self.font_small.render(text, True, color)
            self.screen.blit(surf, (SCREEN_WIDTH - 280, y))
            y += 25

        y += 20
        text = self.font_medium.render(
            f"Wormholes: {len(self.game_state.wormholes)}", True, COLORS["wormhole"]
        )
        self.screen.blit(text, (SCREEN_WIDTH - 280, y))
        y += 40

        if self.message:
            words = self.message.split()
            lines = []
            current_line = []
            for word in words:
                current_line.append(word)
                test_text = " ".join(current_line)
                if self.font_small.size(test_text)[0] > 260:
                    current_line.pop()
                    lines.append(" ".join(current_line))
                    current_line = [word]
            if current_line:
                lines.append(" ".join(current_line))

            for line in lines[:3]:
                surf = self.font_small.render(line, True, COLORS["text"])
                self.screen.blit(surf, (SCREEN_WIDTH - 280, y))
                y += 20

        for button in self.buttons:
            button.draw(self.screen, self.font_small)

        y = SCREEN_HEIGHT - 200
        text = self.font_medium.render("Pieces:", True, COLORS["text"])
        self.screen.blit(text, (SCREEN_WIDTH - 280, y))
        y += 25

        legend = [
            ("★ Commander", "Most valuable"),
            ("◆ Cruiser", "Long range"),
            ("▲ Interceptor", "Jumps"),
            ("■ Destroyer", "Diagonal"),
            ("● Scout", "Basic unit"),
        ]

        for symbol, desc in legend:
            text = self.font_small.render(f"{symbol}: {desc}", True, COLORS["text"])
            self.screen.blit(text, (SCREEN_WIDTH - 280, y))
            y += 20

    def handle_click(self, pos: Tuple[int, int]) -> None:
        """Handle mouse click on the board"""
        if self.game_over or self.thinking or self.ai_computing:
            return

        if pos[0] > SCREEN_WIDTH - 300:
            return

        hex_pos = pixel_to_hex(pos[0], pos[1], HEX_SIZE, self.board_offset)

        if not self.game_state.is_valid_hex(hex_pos):
            return

        current = self.game_state.current_player

        if self.player_types[current].startswith("ai"):
            return

        if self.selected_hex:
            for move in self.valid_moves:
                if move.end == hex_pos:
                    self._execute_move(move)
                    return

            self.selected_hex = None
            self.valid_moves = []

        piece = self.game_state.get_piece(hex_pos)
        if piece and piece.faction == current:
            self.selected_hex = hex_pos
            self.valid_moves = [
                move for move in self.game_state.get_legal_moves(current) if move.start == hex_pos
            ]
            self.message = f"Selected {piece.piece_type.value}"

    def _execute_move(self, move: Move) -> None:
        """Execute a move and update game state"""
        capture_msg = ""
        if move.captured:
            capture_msg = f" Captured {move.captured.piece_type.value}!"

        wormhole_msg = " (via wormhole)" if move.used_wormhole else ""

        self.message = (
            f"{FACTION_NAMES[move.piece.faction]} moved {move.piece.piece_type.value}"
            f"{capture_msg}{wormhole_msg}"
        )

        self.game_state = self.game_state.make_move(move, track_history=True)
        self.game_state.advance_turn()

        self.selected_hex = None
        self.valid_moves = []

        if self.game_state.is_game_over():
            winner = self.game_state.get_winner()
            self.message = f"Game Over! {FACTION_NAMES[winner or 0]} wins!"
            self.game_over = True

    def process_ai_turn(self) -> None:
        """Process AI turn with threading"""
        if self.game_over or self.ai_computing:
            return

        current = self.game_state.current_player

        if current in self.game_state.eliminated_players:
            self.game_state.advance_turn()
            return

        if self.player_types[current].startswith("ai"):
            if self.ai_thread is None or not self.ai_thread.is_alive():
                self.ai_computing = True
                self.thinking = True
                self.message = f"{FACTION_NAMES[current]} AI is thinking..."

                agent = self.ai_agents[current]
                state_copy = self.game_state.copy()

                self.ai_thread = threading.Thread(
                    target=self._compute_ai_move_threaded,
                    args=(agent, state_copy),
                    daemon=True,
                )
                self.ai_thread.start()

    def check_ai_move_ready(self) -> None:
        """Check if AI has finished computing"""
        if self.ai_computing:
            try:
                status, move, stats = self.ai_move_queue.get_nowait()

                if status == "success" and move:
                    if stats:
                        self.message = f"AI explored {stats['nodes_explored']} nodes"
                    self._execute_move(move)
                elif status == "error":
                    self.message = f"AI error: {move}"
                    self.game_state.advance_turn()
                else:
                    self.message = (
                        f"{FACTION_NAMES[self.game_state.current_player]} has no valid moves!"
                    )
                    self.game_state.advance_turn()

                self.ai_computing = False
                self.thinking = False

            except queue.Empty:
                pass

    def run(self) -> None:
        """Main game loop"""
        running = True
        ai_delay = 0

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        button_clicked = False
                        for button in self.buttons:
                            if button.handle_event(event):
                                button_clicked = True
                                break

                        if not button_clicked:
                            self.handle_click(event.pos)
                elif event.type == pygame.MOUSEMOTION:
                    for button in self.buttons:
                        button.handle_event(event)

                    if event.pos[0] < SCREEN_WIDTH - 300:
                        self.hover_hex = pixel_to_hex(
                            event.pos[0],
                            event.pos[1],
                            HEX_SIZE,
                            self.board_offset,
                        )
                        if not self.game_state.is_valid_hex(self.hover_hex):
                            self.hover_hex = None
                    else:
                        self.hover_hex = None

            self.check_ai_move_ready()

            if not self.game_over and not self.thinking:
                current = self.game_state.current_player
                if self.player_types[current].startswith("ai"):
                    ai_delay += 1
                    if ai_delay > 3:
                        self.process_ai_turn()
                        ai_delay = 0
                else:
                    ai_delay = 0

            self.check_selfplay_progress()

            self.animation_frame += 1

            self.screen.fill(COLORS["background"])
            self.draw_board()
            self.draw_panel()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
