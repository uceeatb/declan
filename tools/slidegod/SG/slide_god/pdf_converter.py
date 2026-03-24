"""PDF converter - converts PPTX to PDF on Windows."""

from __future__ import annotations

import logging
import os
import subprocess
import time

log = logging.getLogger(__name__)


def convert_to_pdf(pptx_path: str, pdf_path: str) -> bool:
    """Convert a PPTX file to PDF. Returns True on success."""
    pptx_abs = os.path.abspath(pptx_path)
    pdf_abs = os.path.abspath(pdf_path)

    if _convert_via_com(pptx_abs, pdf_abs):
        return True

    log.info("PowerPoint COM not available, trying LibreOffice...")
    if _convert_via_libreoffice(pptx_abs, pdf_abs):
        return True

    log.error("Neither PowerPoint nor LibreOffice found.")
    log.error("Install Microsoft PowerPoint or LibreOffice for PDF export.")
    return False


def _convert_via_com(pptx_path: str, pdf_path: str) -> bool:
    """Convert using PowerPoint COM automation (Windows only)."""
    try:
        import comtypes.client
    except ImportError:
        return False

    powerpoint = None
    presentation = None
    try:
        powerpoint = comtypes.client.CreateObject("PowerPoint.Application")
        powerpoint.Visible = 1
        presentation = powerpoint.Presentations.Open(pptx_path)
        presentation.SaveAs(pdf_path, 32)  # 32 = ppSaveAsPDF
        time.sleep(1)
        return True
    except Exception as e:
        log.debug("COM conversion error: %s", e)
        return False
    finally:
        try:
            if presentation:
                presentation.Close()
        except Exception:
            pass
        try:
            if powerpoint:
                powerpoint.Quit()
        except Exception:
            pass


def _convert_via_libreoffice(pptx_path: str, pdf_path: str) -> bool:
    """Convert using LibreOffice headless mode."""
    soffice = _find_libreoffice()
    if not soffice:
        return False

    output_dir = os.path.dirname(pdf_path)
    try:
        result = subprocess.run(
            [soffice, "--headless", "--convert-to", "pdf",
             "--outdir", output_dir, pptx_path],
            capture_output=True, text=True, timeout=60,
        )
        if result.returncode == 0:
            # LibreOffice names output based on input filename
            base = os.path.splitext(os.path.basename(pptx_path))[0]
            lo_pdf = os.path.join(output_dir, base + ".pdf")
            if lo_pdf != pdf_path and os.path.exists(lo_pdf):
                os.replace(lo_pdf, pdf_path)
            return os.path.exists(pdf_path)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    return False


def _find_libreoffice() -> str:
    """Find LibreOffice executable on Windows."""
    candidates = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path

    # Check PATH
    try:
        result = subprocess.run(
            ["soffice", "--version"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0:
            return "soffice"
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    return ""
