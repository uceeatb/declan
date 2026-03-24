"""Chubb brand icon registry - resolves icon names to image files."""

from __future__ import annotations

import logging
import os
import re
import tempfile
from functools import lru_cache

from . import brand

log = logging.getLogger(__name__)

# Cache directory for converted PNGs
_PNG_CACHE_DIR = os.path.join(tempfile.gettempdir(), "chubb_icon_cache")


def _ensure_cache_dir() -> None:
    os.makedirs(_PNG_CACHE_DIR, exist_ok=True)


@lru_cache(maxsize=1)
def _build_icon_index() -> dict:
    """Scan the icons directory and build a name -> SVG path mapping."""
    index = {}
    icons_dir = brand.ICONS_DIR
    if not os.path.isdir(icons_dir):
        return index
    for fname in os.listdir(icons_dir):
        if not fname.lower().endswith(".svg"):
            continue
        name = fname[:-4]  # strip .svg
        # Index by exact filename (lowercase)
        index[name.lower()] = os.path.join(icons_dir, fname)
        # Also index by normalized form (spaces/hyphens collapsed)
        normalized = re.sub(r"[\s\-]+", "-", name.lower())
        index[normalized] = os.path.join(icons_dir, fname)
    return index


def list_icons() -> list[str]:
    """Return sorted list of available icon names."""
    seen = set()
    result = []
    for path in _build_icon_index().values():
        name = os.path.splitext(os.path.basename(path))[0]
        if name not in seen:
            seen.add(name)
            result.append(name)
    return sorted(result)


def resolve_icon(icon_text: str) -> str | None:
    """Resolve an icon name to its SVG file path.

    Returns None if the icon text doesn't match any brand icon
    (i.e. it's a Unicode emoji or unknown name).
    """
    if not icon_text or not icon_text.strip():
        return None

    text = icon_text.strip().lower()

    # Skip obvious Unicode emoji (single char or emoji sequences)
    if len(text) <= 2 and not text.isascii():
        return None

    index = _build_icon_index()

    # Exact match
    if text in index:
        return index[text]

    # Try with hyphens instead of spaces
    normalized = re.sub(r"[\s]+", "-", text)
    if normalized in index:
        return index[normalized]

    # Try with spaces instead of hyphens
    spaced = re.sub(r"[-]+", " ", text)
    if spaced in index:
        return index[spaced]

    return None


def get_icon_png(icon_text: str, size: int = 128, color: str | None = None) -> str | None:
    """Get a PNG version of the icon, converting from SVG if needed.

    Pipeline: SVG -> (recolor) -> PDF (svglib/reportlab) -> PNG (PyMuPDF)

    Args:
        icon_text: Icon name to look up.
        size: Desired PNG size in pixels.
        color: Optional hex color (e.g. '#FFFFFF') to recolor the icon.

    Returns:
        Path to PNG file, or None if icon not found or conversion fails.
    """
    svg_path = resolve_icon(icon_text)
    if not svg_path:
        return None

    _ensure_cache_dir()

    # Build cache key from icon name + size + color
    icon_name = os.path.splitext(os.path.basename(svg_path))[0]
    color_suffix = f"_{color.replace('#', '')}" if color else ""
    png_name = f"{icon_name}_{size}{color_suffix}.png"
    png_path = os.path.join(_PNG_CACHE_DIR, png_name)

    # Return cached version if it exists and is newer than SVG
    if os.path.exists(png_path):
        if os.path.getmtime(png_path) >= os.path.getmtime(svg_path):
            return png_path

    # Prepare SVG (recolor if needed)
    if color:
        with open(svg_path, "r", encoding="utf-8") as f:
            svg_data = f.read()
        svg_data = _recolor_svg(svg_data, color)
        tmp_svg = os.path.join(_PNG_CACHE_DIR, f"_tmp_{icon_name}.svg")
        with open(tmp_svg, "w", encoding="utf-8") as f:
            f.write(svg_data)
        source_svg = tmp_svg
    else:
        source_svg = svg_path

    # Primary: svglib -> PDF -> PNG (via PyMuPDF)
    try:
        from svglib.svglib import svg2rlg
        from reportlab.graphics import renderPDF
        import fitz  # PyMuPDF

        drawing = svg2rlg(source_svg)
        if drawing:
            # Render to PDF in memory
            pdf_path = os.path.join(_PNG_CACHE_DIR, f"_tmp_{icon_name}.pdf")
            renderPDF.drawToFile(drawing, pdf_path)

            # Convert PDF to PNG at desired resolution
            doc = fitz.open(pdf_path)
            page = doc[0]
            # Scale factor to get desired pixel size
            scale = size / max(page.rect.width, page.rect.height)
            mat = fitz.Matrix(scale, scale)
            pix = page.get_pixmap(matrix=mat, alpha=True)
            pix.save(png_path)
            doc.close()

            # Cleanup temp files
            try:
                os.remove(pdf_path)
            except OSError:
                pass
            if color and os.path.exists(source_svg):
                try:
                    os.remove(source_svg)
                except OSError:
                    pass

            return png_path
    except ImportError:
        pass
    except Exception:
        log.debug("svglib conversion failed for %s", icon_text, exc_info=True)

    # Fallback: cairosvg (works on Linux/Mac with Cairo installed)
    try:
        import cairosvg
        with open(source_svg, "r", encoding="utf-8") as f:
            svg_bytes = f.read().encode("utf-8")
        cairosvg.svg2png(
            bytestring=svg_bytes,
            write_to=png_path,
            output_width=size,
            output_height=size,
        )
        return png_path
    except (ImportError, OSError):
        pass

    return None


def _recolor_svg(svg_data: str, color: str) -> str:
    """Replace fill colors in SVG with the specified color."""
    # Replace fill in style attributes
    svg_data = re.sub(r'fill:#[0-9a-fA-F]{3,6}', f'fill:{color}', svg_data)
    # Replace fill= attributes
    svg_data = re.sub(r'fill="#[0-9a-fA-F]{3,6}"', f'fill="{color}"', svg_data)
    return svg_data
