"""Data models for parsed presentation content."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto


class SlideType(Enum):
    TITLE = auto()
    CONTENT = auto()
    SECTION_DIVIDER = auto()
    IMAGE = auto()
    TABLE = auto()
    FLOWCHART = auto()
    CARDS = auto()


@dataclass
class InlineText:
    """A segment of text with optional bold/italic formatting."""
    text: str
    bold: bool = False
    italic: bool = False


@dataclass
class BulletItem:
    """A single bullet point with formatted text segments."""
    segments: list[InlineText] = field(default_factory=list)
    level: int = 0  # 0 = top-level, 1 = nested


@dataclass
class TableData:
    """A table with headers and rows."""
    headers: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)


@dataclass
class ImageRef:
    """Reference to an image file."""
    alt_text: str = ""
    path: str = ""


@dataclass
class FlowStep:
    """A single step in a flowchart."""
    label: str
    icon: str = ""   # optional icon character
    color: str = ""  # optional override
    items: list[str] = field(default_factory=list)  # sub-items inside box


@dataclass
class FlowRow:
    """A row of connected steps in a flowchart."""
    steps: list[FlowStep] = field(default_factory=list)


@dataclass
class FlowConnection:
    """An explicit arrow between two named steps."""
    from_label: str          # source step label (or unique prefix)
    to_label: str            # target step label (or unique prefix)
    text: str = ""           # optional label on the arrow (e.g. "YES", "NO")


@dataclass
class FlowchartData:
    """Flowchart with multiple rows of steps."""
    rows: list[FlowRow] = field(default_factory=list)
    connections: list[FlowConnection] = field(default_factory=list)


@dataclass
class CardColumn:
    """A single card/column with icon, title, and items."""
    icon: str = ""       # Unicode icon character
    title: str = ""
    color: str = ""      # hex color for header
    items: list[str] = field(default_factory=list)


@dataclass
class CardsData:
    """Multi-column card layout."""
    columns: list[CardColumn] = field(default_factory=list)


@dataclass
class Slide:
    """Represents one parsed slide."""
    slide_type: SlideType
    title: str = ""
    subtitle: str = ""
    paragraphs: list[list[InlineText]] = field(default_factory=list)
    bullets: list[BulletItem] = field(default_factory=list)
    table: TableData | None = None
    image: ImageRef | None = None
    flowchart: FlowchartData | None = None
    cards: CardsData | None = None
    speaker_notes: str = ""
    layout: str = ""  # explicit template layout name, e.g. "TITLE PLAIN 01"


@dataclass
class Presentation:
    """Top-level parsed presentation."""
    title: str = ""
    subtitle: str = ""
    author: str = ""
    date: str = ""
    layout: str = ""  # explicit layout for the title slide
    slides: list[Slide] = field(default_factory=list)
