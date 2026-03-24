"""Interactive CLI for slide_god."""

from __future__ import annotations

import logging
import os
import re
import sys
from datetime import date

from .parser import parse_file
from .builder import PresentationBuilder
from .pdf_converter import convert_to_pdf

log = logging.getLogger(__name__)

# Maps fragments of PowerPoint layout names → SlideGod layout directives.
# Checked in order — first match wins.
_LAYOUT_MAP = [
    ("title plain",       "TITLE PLAIN 01"),
    ("title only",        "TITLE ONLY 01"),
    ("divider image",     "DIVIDER IMAGE 02"),
    ("divider",           "DIVIDER 01"),
    ("section",           "DIVIDER 01"),
    ("agenda",            "AGENDA"),
    ("two col",           "2x COLUMNS 01"),
    ("2x col",            "2x COLUMNS 01"),
    ("2 col",             "2x COLUMNS 01"),
    ("large statement",   "LARGE STATEMENT"),
    ("small statement",   "SMALL STATEMENT"),
    ("statement",         "LARGE STATEMENT"),
    ("call out right",    "CALL OUT RIGHT 01"),
    ("call out left",     "CALL OUT LEFT 01"),
    ("call out",          "CALL OUT RIGHT 01"),
    ("half image",        "HALF IMAGE + COPY 01"),
    ("third image",       "TITLE + THIRD IMAGE 01"),
    ("end + contact",     "END + CONTACT 01"),
    ("end slide",         "END SLIDE 01"),
    ("end",               "END SLIDE 01"),
    ("closing",           "END SLIDE 01"),
    ("blank 02",          "BLANK 02"),
    ("blank",             "BLANK 01"),
    ("title + content",   "TITLE + CONTENT 01"),
    ("content",           "TITLE + CONTENT 01"),
    ("title",             "TITLE PLAIN 01"),
]


# ─── Main entry point ────────────────────────────────────────────────────────

def main() -> None:
    """Interactive entry point."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    print()
    print("=" * 48)
    print("  Markdown to Chubb Presentation Generator")
    print("=" * 48)
    print()

    # 1. Choose mode: existing .md or scaffold a new deck
    md_path = _prompt_input_or_scaffold()

    # 2. Output format
    fmt = _prompt_output_format()

    # 3. Output name
    out_name = _prompt_output_name(md_path)
    out_dir = _resolve_output_dir(md_path)

    # Parse
    print()
    print("Parsing markdown...", end=" ")
    try:
        pres = parse_file(md_path)
    except Exception as e:
        log.error("Failed to parse %s: %s", md_path, e)
        sys.exit(1)
    slide_count = len(pres.slides) + 1  # +1 for title slide
    print(f"done ({slide_count} slides found)")

    # Build PPTX
    pptx_path = os.path.join(out_dir, out_name + ".pptx")
    print("Building PowerPoint...", end=" ")
    try:
        builder = PresentationBuilder(pres)
        builder.build()
        builder.save(pptx_path)
    except Exception as e:
        log.error("Failed to build PPTX: %s", e)
        sys.exit(1)
    print("done")

    # Convert to PDF
    pdf_path: str | None = None
    if fmt in ("pdf", "both"):
        pdf_path = os.path.join(out_dir, out_name + ".pdf")
        print("Converting to PDF...", end=" ")
        if convert_to_pdf(pptx_path, pdf_path):
            print("done")
        else:
            print("skipped (see error above)")
            pdf_path = None

        if fmt == "pdf" and pdf_path:
            os.remove(pptx_path)
            pptx_path = None

    # Summary
    print()
    print("Output files:")
    if pptx_path and os.path.exists(pptx_path):
        print(f"  PPTX: {os.path.abspath(pptx_path)}")
    if pdf_path and os.path.exists(pdf_path):
        print(f"  PDF:  {os.path.abspath(pdf_path)}")
    print()


# ─── Input / scaffold prompt ─────────────────────────────────────────────────

def _prompt_input_or_scaffold() -> str:
    """Ask whether to use an existing .md or scaffold a new deck.

    Returns the path to the .md file to generate from.
    """
    root = _project_root()
    input_dir = os.path.join(root, "input")

    md_files: list[str] = []
    if os.path.isdir(input_dir):
        md_files = sorted(f for f in os.listdir(input_dir) if f.lower().endswith(".md"))

    print("What would you like to do?")
    print("  N) Create a new deck (scaffold from reference or starter template)")
    if md_files:
        print("  — or pick an existing deck —")
        for i, name in enumerate(md_files, 1):
            print(f"  {i}) {name}")
    print()

    while True:
        raw = input("Enter N to create new, or a number/path: ").strip()

        if raw.lower() in ("n", "new"):
            return _scaffold_new_deck(input_dir)

        if md_files and raw.isdigit():
            idx = int(raw) - 1
            if 0 <= idx < len(md_files):
                return os.path.join(input_dir, md_files[idx])
            print(f"  Please enter N or 1–{len(md_files)}.")
            continue

        path = _clean_path(raw)
        if not path:
            print("  Please enter N or a file path.")
            continue
        if not os.path.exists(path):
            print(f"  File not found: {path}")
            continue
        if not path.lower().endswith(".md"):
            print("  File must have .md extension.")
            continue
        return path


# ─── New deck scaffolding ─────────────────────────────────────────────────────

def _scaffold_new_deck(input_dir: str) -> str:
    """Guide the user through creating a new deck markdown file.

    Asks for a title and optionally a reference PPTX. Writes a scaffolded
    .md to input/ and returns its path.
    """
    print()
    title = input("Deck title: ").strip() or "My Presentation"

    # Slug for filename
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    md_filename = f"{slug}.md"
    md_path = os.path.join(input_dir, md_filename)
    os.makedirs(input_dir, exist_ok=True)

    # Ask about reference deck
    ref_path = _prompt_pick_reference()

    if ref_path:
        print()
        print(f"  Reading reference: {os.path.basename(ref_path)}...")
        content = _scaffold_from_reference(title, ref_path)
        source_label = f"reference: {os.path.basename(ref_path)}"
    else:
        content = _scaffold_starter(title)
        source_label = "starter template"

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(content)

    print()
    print(f"  Scaffolded from {source_label}")
    print(f"  Saved to: {os.path.abspath(md_path)}")
    print()
    print("  Edit the file to fill in your content, then generate below.")
    print("  Tip: placeholders are marked with TODO.")
    print()

    return md_path


def _prompt_pick_reference() -> str | None:
    """List PPTX files in reference/ and let the user pick one (or skip)."""
    root = _project_root()
    ref_dir = os.path.join(root, "reference")

    pptx_files: list[str] = []
    if os.path.isdir(ref_dir):
        pptx_files = sorted(f for f in os.listdir(ref_dir) if f.lower().endswith(".pptx"))

    print()
    if not pptx_files:
        print("  No reference decks found in reference/.")
        print("  Drop a .pptx into tools/slidegod/SG/reference/ to use one as a style guide.")
        print("  Proceeding with starter template.")
        return None

    print("Reference decks available:")
    for i, name in enumerate(pptx_files, 1):
        print(f"  {i}) {name}")
    print("  0) No reference — use starter template")
    print()

    while True:
        raw = input("Use a reference deck? [0 to skip]: ").strip()
        if raw == "" or raw == "0":
            return None
        if raw.isdigit():
            idx = int(raw) - 1
            if 0 <= idx < len(pptx_files):
                return os.path.join(ref_dir, pptx_files[idx])
        print(f"  Please enter 0–{len(pptx_files)}.")


def _scaffold_from_reference(title: str, pptx_path: str) -> str:
    """Read a reference PPTX and generate a scaffolded .md matching its structure.

    Extracts each slide's layout name, title, and body text. Maps the layout
    to the nearest SlideGod equivalent and writes a markdown file with:
      - Correct <!-- layout: ... --> directives
      - Original slide titles (user can keep or replace)
      - Original body text as bullets (marked TODO where empty)
    """
    try:
        from pptx import Presentation as PptxPresentation
    except ImportError:
        log.warning("python-pptx not available — falling back to starter template.")
        return _scaffold_starter(title)

    try:
        prs = PptxPresentation(pptx_path)
    except Exception as e:
        log.warning("Could not read reference deck (%s) — falling back to starter template.", e)
        return _scaffold_starter(title)

    today = date.today().isoformat()
    lines: list[str] = [
        "---",
        f"title: {title}",
        "subtitle: TODO — add subtitle",
        "author: TODO — add author",
        f"date: {today}",
        "layout: TITLE PLAIN 01",
        "---",
        "",
    ]

    total = len(prs.slides)
    for idx, slide in enumerate(prs.slides, 1):
        sg_layout = _map_layout(slide.slide_layout.name if slide.slide_layout else "")
        slide_title, body_lines = _extract_slide_content(slide)

        # Skip if this is clearly just the cover (first slide, title layout) —
        # already handled by front matter above.
        if idx == 1 and "TITLE" in sg_layout and "ONLY" not in sg_layout:
            # Use the reference title for front matter if none provided
            continue

        slide_md = _slide_to_markdown(idx, total, slide_title, body_lines, sg_layout)
        lines.append(slide_md)
        lines.append("")
        lines.append("---")
        lines.append("")

    # Remove trailing separator
    while lines and lines[-1] in ("", "---"):
        lines.pop()

    return "\n".join(lines) + "\n"


def _scaffold_starter(title: str) -> str:
    """Generate a generic starter .md with common slide patterns."""
    today = date.today().isoformat()
    slug = re.sub(r"[^a-z0-9]+", " ", title.lower()).strip().title()

    return f"""---
title: {title}
subtitle: TODO — add subtitle
author: TODO — add author
date: {today}
layout: TITLE PLAIN 01
---

<!-- layout: LARGE STATEMENT -->
# TODO — Opening Statement

TODO — Write one bold sentence that frames the problem or opportunity.

---

<!-- layout: DIVIDER 01 -->
## TODO — Section One

TODO — Add a short section description.

---

# TODO — Slide Title

TODO — Add your key message here.

- TODO — Key point one
- TODO — Key point two
- TODO — Key point three

---

# TODO — Slide Title

:::cards
shield | TODO — Card One {{#F03C28}}
- TODO — item
- TODO — item
---
gears | TODO — Card Two {{#08ACC4}}
- TODO — item
- TODO — item
---
checklist | TODO — Card Three {{#33C69C}}
- TODO — item
- TODO — item
:::

---

<!-- layout: DIVIDER 01 -->
## TODO — Section Two

TODO — Add a short section description.

---

# TODO — Slide Title

| Column A | Column B | Column C |
|----------|----------|----------|
| TODO     | TODO     | TODO     |
| TODO     | TODO     | TODO     |

---

# TODO — Slide Title

:::flow
gears | TODO — Step One
  - TODO — detail
->
rocket | TODO — Step Two
  - TODO — detail
->
shield | TODO — Step Three
  - TODO — detail
:::

---

<!-- layout: END SLIDE 01 -->
# {slug}

TODO — Closing tagline or call to action.
"""


# ─── Reference deck helpers ───────────────────────────────────────────────────

def _map_layout(pptx_layout_name: str) -> str:
    """Map a PowerPoint layout name to the nearest SlideGod layout directive."""
    lower = pptx_layout_name.lower()
    for fragment, sg in _LAYOUT_MAP:
        if fragment in lower:
            return sg
    return "TITLE + CONTENT 01"


def _extract_slide_content(slide) -> tuple[str, list[str]]:
    """Extract title and body text lines from a PPTX slide."""
    title = ""
    body_lines: list[str] = []

    try:
        for ph in slide.placeholders:
            idx = ph.placeholder_format.idx
            text = ph.text_frame.text.strip() if ph.has_text_frame else ""
            if not text:
                continue
            if idx == 0:  # title
                title = text[:80]
            elif idx in (1, 2, 3):  # body / subtitle
                for para in ph.text_frame.paragraphs:
                    t = para.text.strip()
                    if t:
                        body_lines.append(t)
    except Exception:
        pass

    # Fallback: scan all shapes if placeholders gave nothing
    if not title:
        for shape in slide.shapes:
            if shape.has_text_frame:
                t = shape.text_frame.text.strip()
                if t:
                    title = t[:80]
                    break

    return title, body_lines[:6]


def _slide_to_markdown(
    slide_num: int,
    total: int,
    title: str,
    body_lines: list[str],
    sg_layout: str,
) -> str:
    """Convert extracted slide content to a SlideGod markdown slide block."""
    md: list[str] = []
    t = title or f"TODO — Slide {slide_num} title"

    # Layout directive (skip for plain content — it's the default)
    if sg_layout and sg_layout not in ("TITLE + CONTENT 01", "BLANK 01"):
        md.append(f"<!-- layout: {sg_layout} -->")

    is_divider = "DIVIDER" in sg_layout
    is_statement = "STATEMENT" in sg_layout
    is_end = "END" in sg_layout or slide_num == total

    if is_divider:
        md.append(f"## {t}")
        if body_lines:
            md.append("")
            md.append(body_lines[0])

    elif is_statement:
        md.append(f"# {t}")
        md.append("")
        if body_lines:
            md.append(body_lines[0])
        else:
            md.append("TODO — Bold statement text here.")

    elif is_end:
        md.append(f"# {t}")
        if body_lines:
            md.append("")
            md.append(body_lines[0])

    else:
        md.append(f"# {t}")
        md.append("")
        if body_lines:
            for bl in body_lines:
                md.append(f"- {bl}")
        else:
            md.append("- TODO — Key point one")
            md.append("- TODO — Key point two")
            md.append("- TODO — Key point three")

    return "\n".join(md)


# ─── Shared prompts ───────────────────────────────────────────────────────────

def _prompt_output_format() -> str:
    """Prompt for output format."""
    print()
    print("Output format:")
    print("  1) PowerPoint only")
    print("  2) PDF only")
    print("  3) Both (PowerPoint + PDF)")
    print()
    while True:
        choice = input("Choose format [default: 1]: ").strip()
        if choice == "" or choice == "1":
            return "pptx"
        if choice == "2":
            return "pdf"
        if choice == "3":
            return "both"
        print("  Please enter 1, 2, or 3.")


def _prompt_output_name(input_path: str) -> str:
    """Prompt for output filename (without extension)."""
    default = os.path.splitext(os.path.basename(input_path))[0]
    raw = input(f"Output filename (without extension) [default: {default}]: ").strip()
    if not raw:
        return default
    return os.path.splitext(raw)[0]


# ─── Utilities ────────────────────────────────────────────────────────────────

def _project_root() -> str:
    """Return the project root (parent of the slide_god package)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _resolve_output_dir(md_path: str) -> str:
    """Use output/ when the input lives in input/, else co-locate."""
    root = _project_root()
    input_dir = os.path.join(root, "input")
    output_dir = os.path.join(root, "output")
    if os.path.abspath(os.path.dirname(md_path)).startswith(os.path.abspath(input_dir)):
        os.makedirs(output_dir, exist_ok=True)
        return output_dir
    return os.path.dirname(os.path.abspath(md_path))


def _clean_path(raw: str) -> str:
    """Clean up a file path from user input."""
    raw = raw.strip().strip('"').strip("'")
    return os.path.normpath(raw) if raw else ""
