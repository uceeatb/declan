"""Chubb brand constants - colors, fonts, dimensions."""

import os
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

# --- Brand Assets ---
_ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets")
ICONS_DIR = os.path.join(_ASSETS_DIR, "icons")
TEMPLATE_PATH = os.path.join(_ASSETS_DIR, "template",
                              "Chubb Powerpoint Template_2025_temp.pptx")
LOGO_WHITE = os.path.join(_ASSETS_DIR, "logo", "CHUBB_Logo_White.png")
LOGO_BLACK = os.path.join(_ASSETS_DIR, "logo", "CHUBB_Logo_Black_RBG.png")

# --- Template Layout Names ---
LAYOUT_TITLE = "TITLE PLAIN 01"       # Title slide (no image)
LAYOUT_CONTENT = "TITLE + CONTENT 01"  # Title + body content
LAYOUT_DIVIDER = "DIVIDER 01"          # Section divider
LAYOUT_TITLE_ONLY = "TITLE ONLY 01"    # Title only (for flowchart/cards/table)
LAYOUT_BLANK = "BLANK 01"              # Truly blank (no decorations)
LAYOUT_TWO_COL = "2x COLUMNS 01"       # Two-column layout

# --- Chubb Brand Colors ---
NEAR_BLACK = RGBColor(0x14, 0x14, 0x14)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT_GRAY = RGBColor(0xF0, 0xF0, 0xF0)
MID_GRAY = RGBColor(0x6C, 0x70, 0x70)
RED_ACCENT = RGBColor(0xF0, 0x3C, 0x28)
TEAL = RGBColor(0x08, 0xAC, 0xC4)
GREEN = RGBColor(0x33, 0xC6, 0x9C)
DARK_TEAL = RGBColor(0x04, 0x82, 0x74)
PURPLE = RGBColor(0x65, 0x26, 0xD9)
DARK_NAVY = RGBColor(0x00, 0x0C, 0x4F)

ACCENT_COLORS = [DARK_NAVY, DARK_NAVY, DARK_NAVY, DARK_NAVY, DARK_NAVY]

# --- Fonts ---
FONT_HEADING = "Chubb Publico Roman"  # Headings and sub-headings
FONT_BODY = "Chubb Publico Roman"     # Body content, bullets, tables
FONT_FAMILY = FONT_HEADING            # Legacy alias

# --- Embedded Font Files (resolved from Windows Fonts directory) ---
_WIN_FONTS = r"C:\Windows\Fonts"
FONT_EMBED_REGULAR    = os.path.join(_WIN_FONTS, "Chubb Publico-Roman.otf")
FONT_EMBED_BOLD       = os.path.join(_WIN_FONTS, "Chubb Publico-Bold.otf")
FONT_EMBED_ITALIC     = os.path.join(_WIN_FONTS, "Chubb Publico-Italic.otf")
FONT_EMBED_BOLD_ITALIC = os.path.join(_WIN_FONTS, "Chubb Publico-Bold Italic.otf")

# --- Slide Dimensions (16:9) ---
SLIDE_WIDTH = Inches(13.333)
SLIDE_HEIGHT = Inches(7.5)

# --- Title Slide ---
TITLE_FONT_SIZE = Pt(20)
SUBTITLE_FONT_SIZE = Pt(18)
META_FONT_SIZE = Pt(12)
ACCENT_BAR_HEIGHT = Inches(0.15)

# --- Content Slide ---
CONTENT_TITLE_SIZE = Pt(20)
BODY_FONT_SIZE = Pt(14)
BULLET_FONT_SIZE = Pt(14)
BULLET_NESTED_SIZE = Pt(12)
TOP_STRIPE_HEIGHT = Inches(0.08)

# --- Section Divider ---
SECTION_TITLE_SIZE = Pt(20)
SECTION_SUBTITLE_SIZE = Pt(14)

# --- Table ---
TABLE_HEADER_SIZE = Pt(12)
TABLE_BODY_SIZE = Pt(11)

# --- Flowchart / Cards ---
CARD_TITLE_SIZE = Pt(14)
CARD_ITEM_SIZE = Pt(12)
FLOW_TITLE_SIZE = Pt(13)
FLOW_ITEM_SIZE = Pt(11)
FLOW_LABEL_SIZE = Pt(14)

# --- Margins ---
MARGIN_LEFT = Inches(0.5)
MARGIN_RIGHT = Inches(0.5)
MARGIN_TOP = Inches(0.4)
CONTENT_TOP = Inches(1.2)
