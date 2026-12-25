"""
Theme color definitions and tokens for Light and Dark modes.
All colors are centralized here so changing a color changes it everywhere across the app.
"""

class LightPalette:
    # Canvas & Backgrounds
    BG_WINDOW = "#F4F4F5"
    BG_CARD = "#FFFFFF"
    BG_SIDEBAR = "#FFFFFF"
    BG_HEADER = "#FFFFFF"
    BG_INPUT = "#FFFFFF"
    BG_METRIC = "#F8FAFC"
    BG_TABLE_HEADER = "#F8FAFC"
    BG_TABLE_ROW_ALT = "#FAFAFA"
    BG_BADGE = "#F1F5F9"
    BG_TIMETABLE_SLOT = "#EFF6FF"
    BG_TIMETABLE_FREE = "#F4F4F5"

    # Borders
    BORDER_DEFAULT = "#E4E4E7"
    BORDER_INPUT = "#D4D4D8"
    BORDER_INPUT_HOVER = "#A1A1AA"
    BORDER_INPUT_FOCUS = "#2563EB"
    BORDER_METRIC = "#E2E8F0"
    BORDER_TABLE = "#E4E4E7"

    # Text
    TEXT_PRIMARY = "#09090B"
    TEXT_SECONDARY = "#52525B"
    TEXT_MUTED = "#71717A"
    TEXT_PLACEHOLDER = "#A1A1AA"
    TEXT_METRIC_LABEL = "#64748B"
    TEXT_SLOT_TITLE = "#1E40AF"

    # Brand / Buttons
    PRIMARY = "#2563EB"
    PRIMARY_HOVER = "#1D4ED8"
    PRIMARY_PRESSED = "#1E40AF"
    PRIMARY_TEXT = "#FFFFFF"

    SECONDARY_BG = "#F4F4F5"
    SECONDARY_HOVER = "#E4E4E7"
    SECONDARY_TEXT = "#27272A"

    SUCCESS = "#10B981"
    SUCCESS_HOVER = "#059669"
    SUCCESS_TEXT = "#FFFFFF"

    DANGER = "#EF4444"
    DANGER_HOVER = "#DC2626"
    DANGER_TEXT = "#FFFFFF"

    OUTLINE_DANGER_BG = "transparent"
    OUTLINE_DANGER_BORDER = "#FECACA"
    OUTLINE_DANGER_HOVER = "#FEE2E2"
    OUTLINE_DANGER_TEXT = "#EF4444"

    NAV_TEXT = "#374151"
    NAV_HOVER_BG = "#F4F4F5"
    NAV_HOVER_TEXT = "#18181B"
    NAV_ACTIVE_BG = "#EFF6FF"
    NAV_ACTIVE_TEXT = "#2563EB"


class DarkPalette:
    # Canvas & Backgrounds (Pure, modern dark tones with great contrast)
    BG_WINDOW = "#121212"
    BG_CARD = "#1E1E1E"
    BG_SIDEBAR = "#1A1A1A"
    BG_HEADER = "#1E1E1E"
    BG_INPUT = "#282828"
    BG_METRIC = "#282828"
    BG_TABLE_HEADER = "#282828"
    BG_TABLE_ROW_ALT = "#1E1E1E"
    BG_BADGE = "#2D3748"
    BG_TIMETABLE_SLOT = "#1E3A8A"
    BG_TIMETABLE_FREE = "#262626"

    # Borders
    BORDER_DEFAULT = "#383838"
    BORDER_INPUT = "#484848"
    BORDER_INPUT_HOVER = "#6B7280"
    BORDER_INPUT_FOCUS = "#3B82F6"
    BORDER_METRIC = "#383838"
    BORDER_TABLE = "#383838"

    # Text (Clean, luminous, bright contrast)
    TEXT_PRIMARY = "#F8FAFC"
    TEXT_SECONDARY = "#CBD5E1"
    TEXT_MUTED = "#94A3B8"
    TEXT_PLACEHOLDER = "#64748B"
    TEXT_METRIC_LABEL = "#94A3B8"
    TEXT_SLOT_TITLE = "#93C5FD"

    # Brand / Buttons
    PRIMARY = "#3B82F6"
    PRIMARY_HOVER = "#2563EB"
    PRIMARY_PRESSED = "#1D4ED8"
    PRIMARY_TEXT = "#FFFFFF"

    SECONDARY_BG = "#2E2E2E"
    SECONDARY_HOVER = "#3D3D3D"
    SECONDARY_TEXT = "#F1F5F9"

    SUCCESS = "#10B981"
    SUCCESS_HOVER = "#059669"
    SUCCESS_TEXT = "#FFFFFF"

    DANGER = "#EF4444"
    DANGER_HOVER = "#DC2626"
    DANGER_TEXT = "#FFFFFF"

    OUTLINE_DANGER_BG = "transparent"
    OUTLINE_DANGER_BORDER = "#7F1D1D"
    OUTLINE_DANGER_HOVER = "#451A1A"
    OUTLINE_DANGER_TEXT = "#F87171"

    NAV_TEXT = "#E2E8F0"
    NAV_HOVER_BG = "#2E2E2E"
    NAV_HOVER_TEXT = "#FFFFFF"
    NAV_ACTIVE_BG = "#1E3A8A"
    NAV_ACTIVE_TEXT = "#60A5FA"
