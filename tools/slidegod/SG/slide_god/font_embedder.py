"""Embed fonts into a saved PPTX file by patching the ZIP contents directly.

OOXML font embedding requires:
  1. Font binary files added to ppt/fonts/ inside the ZIP
  2. Relationships added to ppt/_rels/presentation.xml.rels
  3. Content type overrides added to [Content_Types].xml
  4. <p:embeddedFontLst> element added to ppt/presentation.xml
"""

from __future__ import annotations

import io
import logging
import os
import zipfile

log = logging.getLogger(__name__)

_FONT_REL_TYPE = (
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships/font"
)
_FONT_CONTENT_TYPE = "application/x-fontdata"


def embed_fonts_in_pptx(pptx_path: str, font_specs: list[dict]) -> bool:
    """Embed fonts into a saved PPTX file in-place.

    Args:
        pptx_path: Path to the .pptx file to modify.
        font_specs: List of font dicts, each with:
            - typeface     (str)  font name as used in slide runs (required)
            - regular      (str)  path to regular/roman font file (required)
            - bold         (str)  path to bold font file (optional)
            - italic       (str)  path to italic font file (optional)
            - bold_italic  (str)  path to bold+italic font file (optional)

    Returns:
        True on success, False if embedding was skipped due to an error.
    """
    try:
        _do_embed(pptx_path, font_specs)
        log.info("Fonts embedded successfully in %s", pptx_path)
        return True
    except Exception as exc:
        log.warning("Font embedding failed (%s) — file saved without embedded fonts.", exc)
        return False


def _do_embed(pptx_path: str, font_specs: list[dict]) -> None:
    # --- 1. Read entire ZIP into memory ---
    entries: dict[str, bytes] = {}
    with zipfile.ZipFile(pptx_path, "r") as zf:
        for name in zf.namelist():
            entries[name] = zf.read(name)

    content_types: str = entries["[Content_Types].xml"].decode("utf-8")
    rels: str = entries["ppt/_rels/presentation.xml.rels"].decode("utf-8")
    pres: str = entries["ppt/presentation.xml"].decode("utf-8")

    new_ct_lines: list[str] = []
    new_rel_lines: list[str] = []
    embedded_font_blocks: list[str] = []
    font_idx = 1

    for spec in font_specs:
        typeface = spec["typeface"]
        variants = [
            ("regular",    spec.get("regular")),
            ("bold",       spec.get("bold")),
            ("italic",     spec.get("italic")),
            ("boldItalic", spec.get("bold_italic")),
        ]

        variant_elems: list[str] = []

        for tag, path in variants:
            if not path or not os.path.exists(path):
                continue

            ext = os.path.splitext(path)[1].lower()  # .ttf or .otf
            part_name = f"ppt/fonts/font{font_idx}{ext}"
            rel_id = f"rIdFont{font_idx}"

            # Read font bytes and add to ZIP entries
            with open(path, "rb") as fh:
                entries[part_name] = fh.read()

            new_ct_lines.append(
                f'  <Override PartName="/{part_name}"'
                f' ContentType="{_FONT_CONTENT_TYPE}"/>'
            )
            new_rel_lines.append(
                f'  <Relationship Id="{rel_id}"'
                f' Type="{_FONT_REL_TYPE}"'
                f' Target="fonts/font{font_idx}{ext}"/>'
            )
            variant_elems.append(f'      <p:{tag} r:id="{rel_id}"/>')
            font_idx += 1

        if variant_elems:
            embedded_font_blocks.append(
                "    <p:embeddedFont>\n"
                f'      <p:font typeface="{typeface}"/>\n'
                + "\n".join(variant_elems) + "\n"
                "    </p:embeddedFont>"
            )

    if not embedded_font_blocks:
        log.warning("No valid font files found — nothing to embed.")
        return

    # --- 2. Patch [Content_Types].xml ---
    ct_insert = "\n".join(new_ct_lines) + "\n"
    content_types = content_types.replace("</Types>", ct_insert + "</Types>")

    # --- 3. Patch ppt/_rels/presentation.xml.rels ---
    rel_insert = "\n".join(new_rel_lines) + "\n"
    rels = rels.replace("</Relationships>", rel_insert + "</Relationships>")

    # --- 4. Patch ppt/presentation.xml ---
    fonts_xml = "\n".join(embedded_font_blocks)
    if "<p:embeddedFontLst" in pres:
        # Extend existing list
        pres = pres.replace(
            "</p:embeddedFontLst>",
            fonts_xml + "\n  </p:embeddedFontLst>",
        )
    else:
        # Insert new list before closing </p:presentation>
        lst_block = f"  <p:embeddedFontLst>\n{fonts_xml}\n  </p:embeddedFontLst>\n"
        pres = pres.replace("</p:presentation>", lst_block + "</p:presentation>")

    # --- 5. Write patched entries back ---
    entries["[Content_Types].xml"] = content_types.encode("utf-8")
    entries["ppt/_rels/presentation.xml.rels"] = rels.encode("utf-8")
    entries["ppt/presentation.xml"] = pres.encode("utf-8")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        for name, data in entries.items():
            zout.writestr(name, data)

    buf.seek(0)
    with open(pptx_path, "wb") as fh:
        fh.write(buf.read())
