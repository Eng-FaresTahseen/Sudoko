# Colors and font sizes shared by all screens, so the look stays consistent.

BG        = "#14181f"    # window background
PANEL     = "#1e2430"    # cards / panels
PANEL_HOV = "#2a3345"    # card when the mouse is over it
ACCENT    = "#4f9dff"    # main accent (blue)
ACCENT_2  = "#ffb454"    # second accent (orange)
TEXT      = "#e8ecf3"
MUTED     = "#8d97a8"
DANGER    = "#ff6b6b"

FONT = "Segoe UI"        # falls back to a default font if not installed


def scaled(root, size):
    """Scale a font size to the screen height (1080p = factor 1), so the
    screen looks right on small laptops and on big monitors."""
    factor = root.winfo_screenheight() / 1080
    return max(8, int(size * factor))

# ---- game screen colors ----
GREEN     = "#5fd38d"    # values found by the agent
CELL_A    = "#232a38"    # cell background (boxes alternate to make 3x3 boxes visible)
CELL_B    = "#1a202b"
SEL       = "#2f4a75"    # selected cell
CONFLICT  = "#6b2a35"    # cell that breaks a rule
HL_I      = "#7a5220"    # animation: cell Xi that lost values
HL_J      = "#1f5088"    # animation: cell Xj that caused it
GRID_LINE = "#4a5670"
