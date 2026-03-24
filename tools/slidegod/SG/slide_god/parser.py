"""Markdown parser - converts .md files into Presentation models."""

from __future__ import annotations

import logging
import os
import re

import yaml

from .models import (
    Presentation, Slide, SlideType, InlineText,
    BulletItem, TableData, ImageRef, FlowchartData, FlowRow, FlowStep,
    FlowConnection, CardsData, CardColumn,
)

log = logging.getLogger(__name__)


def parse_file(filepath: str) -> Presentation:
    """Parse a markdown file and return a Presentation model."""
    with open(filepath, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("\r\n", "\n")
    base_dir = os.path.dirname(os.path.abspath(filepath))
    return _parse_text(text, base_dir)


def _parse_text(text: str, base_dir: str = "") -> Presentation:
    """Parse markdown text into a Presentation."""
    metadata, body = _extract_front_matter(text)
    pres = Presentation(
        title=metadata.get("title") or "",
        subtitle=metadata.get("subtitle") or "",
        author=metadata.get("author") or "",
        date=str(metadata.get("date") or ""),
        layout=metadata.get("layout") or "",
    )

    raw_slides = _split_slides(body)
    for raw in raw_slides:
        raw = raw.strip()
        if not raw:
            continue
        slide = _parse_slide(raw, base_dir)
        if slide:
            pres.slides.append(slide)

    return pres


def _extract_front_matter(text: str) -> tuple[dict[str, str], str]:
    """Extract YAML front-matter from markdown text."""
    text = text.strip()
    if not text.startswith("---"):
        return {}, text

    rest = text[3:].lstrip("\n")
    end_idx = rest.find("\n---")
    if end_idx == -1:
        return {}, text

    yaml_str = rest[:end_idx]
    body = rest[end_idx + 4:]

    try:
        metadata = yaml.safe_load(yaml_str) or {}
    except yaml.YAMLError:
        metadata = {}

    return metadata, body


def _split_slides(body: str) -> list[str]:
    """Split body text on --- slide separators, respecting fenced blocks."""
    lines = body.split("\n")
    slides = []
    current = []
    in_fence = False

    for line in lines:
        stripped = line.strip()

        # Track fenced blocks (:::cards, :::flow, etc.)
        if stripped.startswith(":::") and stripped != ":::":
            in_fence = True
        elif stripped == ":::" and in_fence:
            in_fence = False

        # Only split on --- when not inside a fenced block
        if not in_fence and re.match(r"^\s*---\s*$", line):
            slides.append("\n".join(current))
            current = []
        else:
            current.append(line)

    if current:
        slides.append("\n".join(current))

    return slides


def _parse_slide(raw: str, base_dir: str) -> Slide | None:
    """Parse a single slide's raw content into a Slide model."""
    raw, notes = _extract_speaker_notes(raw)
    raw, layout = _extract_layout(raw)
    raw = raw.strip()
    if not raw:
        return None

    lines = raw.split("\n")
    first_line = lines[0].strip()

    # Section divider - only when layout explicitly requests it
    if first_line.startswith("## ") and not first_line.startswith("### "):
        if layout and "divider" in layout.lower():
            slide = _parse_section_divider(lines, notes)
        else:
            # Treat ## as a regular content slide (rewrite ## to #)
            lines[0] = lines[0].replace("## ", "# ", 1)
            slide = _parse_content_slide(lines, notes)
        slide.layout = layout
        return slide

    # Check for cards layout
    has_cards = any(l.strip() == ":::cards" for l in lines)
    if has_cards:
        slide = _parse_cards_slide(lines, notes)
        slide.layout = layout
        return slide

    # Check for flowchart
    has_flow = any(l.strip() == ":::flow" for l in lines)
    if has_flow:
        slide = _parse_flowchart_slide(lines, notes)
        slide.layout = layout
        return slide

    # Check for image
    has_image = any(re.match(r"!\[.*?\]\(.*?\)", line.strip()) for line in lines)
    # Check for table
    has_table = any(re.match(r"\|.*\|", line.strip()) for line in lines)

    if has_image:
        slide = _parse_image_slide(lines, base_dir, notes)
        slide.layout = layout
        return slide
    if has_table:
        slide = _parse_table_slide(lines, notes)
        slide.layout = layout
        return slide

    slide = _parse_content_slide(lines, notes)
    slide.layout = layout
    return slide


def _parse_section_divider(lines: list[str], notes: str) -> Slide:
    """Parse a section divider slide (## heading)."""
    title = lines[0].strip().lstrip("# ").strip()
    subtitle_parts = []
    for line in lines[1:]:
        line = line.strip()
        if line:
            subtitle_parts.append(line)
    return Slide(
        slide_type=SlideType.SECTION_DIVIDER,
        title=title,
        subtitle=" ".join(subtitle_parts),
        speaker_notes=notes,
    )


def _parse_flowchart_slide(lines: list[str], notes: str) -> Slide:
    """Parse a slide with a :::flow block.

    Supports two syntaxes:

    Inline (original):
        Step A -> Step B -> Step C

    Detailed (Visio-like):
        icon | Step Label
          - Sub-item one
          - Sub-item two
        ->
        icon | Next Step
          - Sub-item
    """
    title = ""
    subtitle = ""

    if lines[0].strip().startswith("# "):
        title = lines[0].strip().lstrip("# ").strip()
        lines = lines[1:]

    # Collect text before :::flow as subtitle
    pre_flow = []
    flow_lines = []
    in_flow = False

    for line in lines:
        stripped = line.strip()
        if stripped == ":::flow":
            in_flow = True
            continue
        if stripped == ":::" and in_flow:
            in_flow = False
            continue
        if in_flow:
            flow_lines.append(line)
        else:
            if stripped:
                pre_flow.append(stripped)

    subtitle = " ".join(pre_flow)

    # Separate connection lines (==>) from step-definition lines
    connection_lines = []
    step_lines_only = []
    for line in flow_lines:
        stripped = line.strip()
        if stripped.startswith("==>"):
            connection_lines.append(stripped)
        else:
            step_lines_only.append(line)

    # Detect format: if any line is just "->" on its own, use detailed mode
    is_detailed = any(l.strip() == "->" for l in step_lines_only)

    flowchart = FlowchartData()

    if is_detailed:
        # Detailed mode: steps separated by standalone "->" lines,
        # rows separated by blank lines or "---"
        rows = [[]]  # list of lists of step-line-groups
        current_step_lines = []

        for line in step_lines_only:
            stripped = line.strip()

            if stripped == "---":
                # End current step, end current row
                if current_step_lines:
                    rows[-1].append(current_step_lines)
                    current_step_lines = []
                rows.append([])
                continue

            if stripped == "->":
                # End current step, stay in same row
                if current_step_lines:
                    rows[-1].append(current_step_lines)
                    current_step_lines = []
                continue

            if not stripped:
                continue

            current_step_lines.append(stripped)

        if current_step_lines:
            rows[-1].append(current_step_lines)

        # Parse each step group
        for row_groups in rows:
            if not row_groups:
                continue
            flow_row = FlowRow()
            for step_lines in row_groups:
                step = _parse_flow_step_block(step_lines)
                flow_row.steps.append(step)
            flowchart.rows.append(flow_row)
    else:
        # Inline mode (original): each non-empty line is a row
        for line in flow_lines:
            stripped = line.strip()
            if not stripped:
                continue
            steps_raw = [s.strip() for s in stripped.split("->")]
            steps = []
            for s in steps_raw:
                step = _parse_flow_step_inline(s)
                steps.append(step)
            flowchart.rows.append(FlowRow(steps=steps))

    # Parse explicit connections: ==> Source -> Target : Label
    for cline in connection_lines:
        conn = _parse_flow_connection(cline)
        if conn:
            flowchart.connections.append(conn)

    return Slide(
        slide_type=SlideType.FLOWCHART,
        title=title,
        subtitle=subtitle,
        flowchart=flowchart,
        speaker_notes=notes,
    )


def _parse_flow_connection(line: str) -> FlowConnection | None:
    """Parse a connection line: ==> Source -> Target : Label"""
    line = line.lstrip("=").lstrip(">").strip()

    # Split on -> to get source and target
    parts = line.split("->", 1)
    if len(parts) < 2:
        return None

    from_label = parts[0].strip()
    rest = parts[1].strip()

    # Check for label after :
    text = ""
    if ":" in rest:
        target_part, label_part = rest.rsplit(":", 1)
        to_label = target_part.strip()
        text = label_part.strip()
    else:
        to_label = rest

    return FlowConnection(from_label=from_label, to_label=to_label, text=text)


def _parse_flow_step_inline(text: str) -> FlowStep:
    """Parse inline step: 'icon | label {#color}'."""
    icon = ""
    label = text
    color = ""

    # Check for color override: "{#color}" at end
    color_match = re.match(r"(.+?)\s*\{(#[0-9a-fA-F]{6})\}\s*$", label)
    if color_match:
        label = color_match.group(1).strip()
        color = color_match.group(2)

    # Check for icon: "icon | label"
    if "|" in label:
        parts = label.split("|", 1)
        icon = parts[0].strip()
        label = parts[1].strip()

    return FlowStep(label=label, icon=icon, color=color)


def _parse_flow_step_block(lines: list[str]) -> FlowStep:
    """Parse a multi-line step block:

        icon | Label {#color}
        - Sub-item one
        - Sub-item two
    """
    if not lines:
        return FlowStep(label="")

    # First line is header
    header = lines[0].strip()
    icon = ""
    label = header
    color = ""
    items = []

    # Check for color override
    color_match = re.match(r"(.+?)\s*\{(#[0-9a-fA-F]{6})\}\s*$", label)
    if color_match:
        label = color_match.group(1).strip()
        color = color_match.group(2)

    # Check for icon
    if "|" in label:
        parts = label.split("|", 1)
        icon = parts[0].strip()
        label = parts[1].strip()

    # Remaining lines are sub-items
    for line in lines[1:]:
        line = line.strip()
        if line.startswith("- "):
            items.append(line[2:].strip())
        elif line:
            items.append(line)

    return FlowStep(label=label, icon=icon, color=color, items=items)


def _parse_cards_slide(lines: list[str], notes: str) -> Slide:
    """Parse a slide with :::cards column layout.

    Syntax:
        # Slide Title
        Optional subtitle text
        :::cards
        icon | Title {#hexcolor}
        - Item one
        - Item two
        ---
        icon | Title {#hexcolor}
        - Item one
        :::
    """
    title = ""
    if lines[0].strip().startswith("# "):
        title = lines[0].strip().lstrip("# ").strip()
        lines = lines[1:]

    pre_cards = []
    card_lines = []
    in_cards = False

    for line in lines:
        stripped = line.strip()
        if stripped == ":::cards":
            in_cards = True
            continue
        if stripped == ":::" and in_cards:
            in_cards = False
            continue
        if in_cards:
            card_lines.append(stripped)
        else:
            if stripped:
                pre_cards.append(stripped)

    subtitle = " ".join(pre_cards)

    # Split card_lines by --- separator
    cards_data = CardsData()
    current_card_lines = []
    for line in card_lines:
        if line.strip() == "---":
            if current_card_lines:
                cards_data.columns.append(_parse_single_card(current_card_lines))
                current_card_lines = []
        else:
            current_card_lines.append(line)
    if current_card_lines:
        cards_data.columns.append(_parse_single_card(current_card_lines))

    return Slide(
        slide_type=SlideType.CARDS,
        title=title,
        subtitle=subtitle,
        cards=cards_data,
        speaker_notes=notes,
    )


def _parse_single_card(lines: list[str]) -> CardColumn:
    """Parse lines for a single card column."""
    card = CardColumn()
    if not lines:
        return card

    # First line: "icon | Title {#color}" or just "Title {#color}"
    header = lines[0].strip()
    if "|" in header:
        parts = header.split("|", 1)
        card.icon = parts[0].strip()
        header = parts[1].strip()

    # Extract color {#hex}
    color_match = re.match(r"(.+?)\s*\{(#[0-9a-fA-F]{6})\}\s*$", header)
    if color_match:
        card.title = color_match.group(1).strip()
        card.color = color_match.group(2)
    else:
        card.title = header

    # Remaining lines are items (with or without - prefix)
    for line in lines[1:]:
        line = line.strip()
        if not line:
            continue
        if line.startswith("- "):
            card.items.append(line[2:].strip())
        else:
            card.items.append(line)

    return card


def _parse_content_slide(lines: list[str], notes: str) -> Slide:
    """Parse a regular content slide."""
    title = ""
    content_lines = lines

    if lines[0].strip().startswith("# "):
        title = lines[0].strip().lstrip("# ").strip()
        content_lines = lines[1:]

    paragraphs = []
    bullets = []
    current_para = []

    for line in content_lines:
        stripped = line.rstrip()

        if not stripped:
            if current_para:
                paragraphs.append(_parse_inline(" ".join(current_para)))
                current_para = []
            continue

        bullet_match = re.match(r"^(\s*)-\s+(.+)", stripped)
        if bullet_match:
            if current_para:
                paragraphs.append(_parse_inline(" ".join(current_para)))
                current_para = []
            indent = len(bullet_match.group(1))
            level = 1 if indent >= 2 else 0
            text = bullet_match.group(2)
            bullets.append(BulletItem(segments=_parse_inline(text), level=level))
            continue

        current_para.append(stripped)

    if current_para:
        paragraphs.append(_parse_inline(" ".join(current_para)))

    return Slide(
        slide_type=SlideType.CONTENT,
        title=title,
        paragraphs=paragraphs,
        bullets=bullets,
        speaker_notes=notes,
    )


def _parse_image_slide(lines: list[str], base_dir: str, notes: str) -> Slide:
    """Parse a slide containing an image."""
    title = ""
    image = None

    if lines[0].strip().startswith("# "):
        title = lines[0].strip().lstrip("# ").strip()

    for line in lines:
        m = re.match(r"!\[(.*?)\]\((.*?)\)", line.strip())
        if m:
            alt_text = m.group(1)
            path = m.group(2)
            if not os.path.isabs(path):
                path = os.path.join(base_dir, path)
            image = ImageRef(alt_text=alt_text, path=path)
            break

    content_lines = [l for l in lines if not re.match(r"!\[.*?\]\(.*?\)", l.strip())
                     and not l.strip().startswith("# ")]
    bullets = []
    paragraphs = []
    for line in content_lines:
        stripped = line.strip()
        if not stripped:
            continue
        bullet_match = re.match(r"^(\s*)-\s+(.+)", line.rstrip())
        if bullet_match:
            indent = len(bullet_match.group(1))
            level = 1 if indent >= 2 else 0
            bullets.append(BulletItem(segments=_parse_inline(bullet_match.group(2)), level=level))
        else:
            paragraphs.append(_parse_inline(stripped))

    return Slide(
        slide_type=SlideType.IMAGE,
        title=title,
        image=image,
        paragraphs=paragraphs,
        bullets=bullets,
        speaker_notes=notes,
    )


def _parse_table_slide(lines: list[str], notes: str) -> Slide:
    """Parse a slide containing a table."""
    title = ""
    table_lines = []
    other_bullets = []
    other_paragraphs = []

    if lines[0].strip().startswith("# "):
        title = lines[0].strip().lstrip("# ").strip()
        lines = lines[1:]

    in_table = False
    for line in lines:
        stripped = line.strip()
        if re.match(r"\|.*\|", stripped):
            in_table = True
            table_lines.append(stripped)
        else:
            if in_table:
                in_table = False
            if stripped:
                bullet_match = re.match(r"^(\s*)-\s+(.+)", line.rstrip())
                if bullet_match:
                    indent = len(bullet_match.group(1))
                    level = 1 if indent >= 2 else 0
                    other_bullets.append(BulletItem(
                        segments=_parse_inline(bullet_match.group(2)), level=level))
                else:
                    other_paragraphs.append(_parse_inline(stripped))

    table = _parse_table(table_lines)

    return Slide(
        slide_type=SlideType.TABLE,
        title=title,
        table=table,
        bullets=other_bullets,
        paragraphs=other_paragraphs,
        speaker_notes=notes,
    )


def _parse_table(lines: list[str]) -> TableData:
    """Parse pipe-delimited table lines into TableData."""
    if len(lines) < 2:
        return TableData()

    def split_row(line: str) -> list:
        cells = line.strip().strip("|").split("|")
        return [c.strip() for c in cells]

    headers = split_row(lines[0])
    rows = []
    for line in lines[2:]:
        if re.match(r"\|[\s\-:|]+\|", line):
            continue
        rows.append(split_row(line))

    for row in rows:
        while len(row) < len(headers):
            row.append("")

    return TableData(headers=headers, rows=rows)


def _parse_inline(text: str) -> list[InlineText]:
    """Parse bold/italic inline formatting into InlineText segments."""
    segments = []
    pattern = re.compile(r"(\*\*\*(.+?)\*\*\*|\*\*(.+?)\*\*|\*(.+?)\*)")

    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            plain = text[pos:m.start()]
            if plain:
                segments.append(InlineText(text=plain))

        if m.group(2):
            segments.append(InlineText(text=m.group(2), bold=True, italic=True))
        elif m.group(3):
            segments.append(InlineText(text=m.group(3), bold=True))
        elif m.group(4):
            segments.append(InlineText(text=m.group(4), italic=True))

        pos = m.end()

    if pos < len(text):
        remaining = text[pos:]
        if remaining:
            segments.append(InlineText(text=remaining))

    if not segments:
        segments.append(InlineText(text=text))

    return segments


def _extract_speaker_notes(raw: str) -> tuple[str, str]:
    """Extract speaker notes from HTML comments."""
    notes_parts = []
    cleaned = raw

    pattern = re.compile(r"<!--\s*notes?:\s*(.*?)\s*-->", re.DOTALL)
    for m in pattern.finditer(raw):
        notes_parts.append(m.group(1).strip())
    cleaned = pattern.sub("", cleaned)

    return cleaned, "\n".join(notes_parts)


def _extract_layout(raw: str) -> tuple[str, str]:
    """Extract layout directive from HTML comment: <!-- layout: LAYOUT NAME -->."""
    layout = ""
    cleaned = raw

    pattern = re.compile(r"<!--\s*layout:\s*(.*?)\s*-->", re.DOTALL)
    m = pattern.search(raw)
    if m:
        layout = m.group(1).strip()
    cleaned = pattern.sub("", cleaned)

    return cleaned, layout
