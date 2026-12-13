"""The documented agent extra must support PDF resume extraction."""

import io
import sys
from pathlib import Path

from reportlab.pdfgen import canvas

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "agent"))
from resume_parser import _extract_pdf_text


def test_pdf_resume_text_uses_declared_parser_dependency():
    document = io.BytesIO()
    pdf = canvas.Canvas(document)
    pdf.drawString(72, 720, "Jane Doe - Python developer")
    pdf.save()

    text = _extract_pdf_text(document.getvalue())

    assert "Jane Doe" in text
    assert "Python developer" in text
