"""Interactive CLI for slide_god."""

from __future__ import annotations

import logging
import os
import sys

from .parser import parse_file
from .builder import PresentationBuilder
from .pdf_converter import convert_to_pdf

log = logging.getLogger(__name__)


def main() -> None:
    """Interactive entry point."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    print()
    print("=" * 48)
    print("  Markdown to Chubb Presentation Generator")
    print("=" * 48)
    print()

    # 1. Input file
    md_path = _prompt_input_file()

    # 2. Reference deck (optional)
    _prompt_reference_deck()

    # 3. Output format
    fmt = _prompt_output_format()

    # 4. Output name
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

        # If user only wanted PDF, remove PPTX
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


def _prompt_reference_deck() -> None:
    """Ask if the user wants to base the deck on a reference PPTX.

    Lists any .pptx files in the project's ``reference/`` directory.
    If the user selects one, reads its slide layout names using python-pptx
    and prints a suggested SlideGod structure they can follow.
    """
    root = _project_root()
    ref_dir = os.path.join(root, "reference")

    pptx_files: list[str] = []
    if os.path.isdir(ref_dir):
        pptx_files = sorted(
            f for f in os.listdir(ref_dir) if f.lower().endswith(".pptx")
        )

    print()
    if not pptx_files:
        ans = input(
            "Use a reference deck to match its style? "
            "[y/N — drop a .pptx into reference/ first]: "
        ).strip().lower()
        if ans in ("y", "yes"):
            print(
                "  No reference decks found in reference/.\n"
                "  Drop a .pptx file into tools/slidegod/SG/reference/ and re-run."
            )
        return

    print("Reference decks available in reference/:")
    for i, name in enumerate(pptx_files, 1):
        print(f"  {i}) {name}")
    print("  0) No reference — start fresh")
    print()

    while True:
        raw = input("Use a reference deck? [0 to skip]: ").strip()
        if raw == "" or raw == "0":
            return
        if raw.isdigit():
            idx = int(raw) - 1
            if 0 <= idx < len(pptx_files):
                _show_reference_structure(os.path.join(ref_dir, pptx_files[idx]))
                return
        print(f"  Please enter 0–{len(pptx_files)}.")


def _show_reference_structure(pptx_path: str) -> None:
    """Read a reference PPTX and print its slide structure as SlideGod guidance."""
    try:
        from pptx import Presentation as PptxPresentation
        prs = PptxPresentation(pptx_path)
    except Exception as e:
        print(f"  Could not read reference deck: {e}")
        return

    print()
    print(f"  Reference: {os.path.basename(pptx_path)}")
    print(f"  {len(prs.slides)} slides — suggested SlideGod structure:")
    print()

    # Map common PowerPoint layout name fragments to SlideGod layout directives
    _LAYOUT_MAP = [
        ("title",       "TITLE PLAIN 01"),
        ("divider",     "DIVIDER 01"),
        ("section",     "DIVIDER 01"),
        ("agenda",      "AGENDA"),
        ("two col",     "2x COLUMNS 01"),
        ("2 col",       "2x COLUMNS 01"),
        ("statement",   "LARGE STATEMENT"),
        ("call out",    "CALL OUT RIGHT 01"),
        ("end",         "END SLIDE 01"),
        ("closing",     "END SLIDE 01"),
        ("blank",       "BLANK 01"),
        ("content",     "TITLE + CONTENT 01"),
    ]

    for i, slide in enumerate(prs.slides, 1):
        layout_name = slide.slide_layout.name if slide.slide_layout else ""
        # Try to extract slide title
        title = ""
        for shape in slide.shapes:
            if shape.has_text_frame and shape.shape_id <= 3:
                t = shape.text_frame.text.strip()
                if t:
                    title = t[:60]
                    break

        # Map layout name to SlideGod equivalent
        sg_layout = ""
        layout_lower = layout_name.lower()
        for fragment, sg in _LAYOUT_MAP:
            if fragment in layout_lower:
                sg_layout = sg
                break

        directive = f"<!-- layout: {sg_layout} -->" if sg_layout else "(auto-detect)"
        slide_label = f'"{title}"' if title else "(no title)"
        print(f"    Slide {i:2d}  {directive:<35}  {slide_label}")

    print()
    print(
        "  Use these layout directives in your markdown to match the reference structure.\n"
        "  See SlideGod README for all 63 available layout names.\n"
    )


def _project_root() -> str:
    """Return the project root (parent of the slide_god package)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _resolve_output_dir(md_path: str) -> str:
    """Use the output/ directory when the input lives in input/, else co-locate."""
    root = _project_root()
    input_dir = os.path.join(root, "input")
    output_dir = os.path.join(root, "output")
    if os.path.abspath(os.path.dirname(md_path)).startswith(os.path.abspath(input_dir)):
        os.makedirs(output_dir, exist_ok=True)
        return output_dir
    return os.path.dirname(os.path.abspath(md_path))


def _prompt_input_file() -> str:
    """Prompt for markdown file path.

    If files exist in the project's ``input/`` directory, lists them
    for quick selection before falling back to a raw path prompt.
    """
    root = _project_root()
    input_dir = os.path.join(root, "input")

    # Show available .md files in input/
    md_files: list[str] = []
    if os.path.isdir(input_dir):
        md_files = sorted(
            f for f in os.listdir(input_dir) if f.lower().endswith(".md")
        )
    if md_files:
        print("Available decks in input/:")
        for i, name in enumerate(md_files, 1):
            print(f"  {i}) {name}")
        print()

    while True:
        raw = input("Enter path or number: ").strip()

        # Allow selection by number
        if md_files and raw.isdigit():
            idx = int(raw) - 1
            if 0 <= idx < len(md_files):
                return os.path.join(input_dir, md_files[idx])
            print(f"  Please enter 1-{len(md_files)} or a file path.")
            continue

        path = _clean_path(raw)
        if not path:
            print("  Please enter a file path.")
            continue
        if not os.path.exists(path):
            print(f"  File not found: {path}")
            continue
        if not path.lower().endswith(".md"):
            print("  File must have .md extension.")
            continue
        return path


def _prompt_output_format() -> str:
    """Prompt for output format."""
    print()
    print("Output format:")
    print("  1) PowerPoint only")
    print("  2) PDF only")
    print("  3) Both (PowerPoint + PDF)")
    print()
    while True:
        choice = input("Choose format [default: 3]: ").strip()
        if choice == "" or choice == "3":
            return "both"
        if choice == "1":
            return "pptx"
        if choice == "2":
            return "pdf"
        print("  Please enter 1, 2, or 3.")


def _prompt_output_name(input_path: str) -> str:
    """Prompt for output filename (without extension)."""
    default = os.path.splitext(os.path.basename(input_path))[0]
    raw = input(f"Output filename (without extension) [default: {default}]: ").strip()
    if not raw:
        return default
    # Remove any extension the user might have typed
    return os.path.splitext(raw)[0]


def _clean_path(raw: str) -> str:
    """Clean up a file path from user input."""
    # Strip surrounding quotes (drag-and-drop)
    raw = raw.strip().strip('"').strip("'")
    # Normalize
    return os.path.normpath(raw) if raw else ""
