# Screen settings
SCREEN_WIDTH = 1400
SCREEN_HEIGHT = 900
FPS = 60

# Colors
COLORS = {
    "background": (15, 15, 35),
    "hex_outline": (60, 60, 80),
    "hex_fill": (30, 30, 50),
    "hex_hover": (50, 50, 70),
    "wormhole": (138, 43, 226),
    "wormhole_glow": (180, 100, 255),
    "selected": (255, 215, 0),
    "valid_move": (0, 255, 100),
    "text": (255, 255, 255),
    "panel_bg": (25, 25, 45),
    "button": (70, 70, 100),
    "button_hover": (90, 90, 120),
}

# Faction colors
FACTION_COLORS = {
    0: (255, 80, 80),
    1: (80, 180, 255),
    2: (80, 255, 80),
}

FACTION_NAMES = {
    0: "Crimson Nebula",
    1: "Azure Void",
    2: "Emerald Cosmos",
}

# Board configuration
HEX_SIZE = 35
BOARD_RADIUS = 5

# AI configuration
DEFAULT_SEARCH_DEPTH = 3
MAX_SEARCH_DEPTH = 5
WORMHOLE_SPAWN_CHANCE = 0.05
WORMHOLE_DURATION = 5

# Move limits for performance
MAX_MOVES_IMPORTANT = 60
MAX_MOVES_TOTAL = 80
