from __future__ import annotations

import io

import pytest

from rag_assistant.pdf_loader import PDFExtractionError, extract_pdf_text


def make_text_pdf(*pages: str) -> bytes:
    """Build a small text PDF fixture without adding a test dependency."""
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"",  # Filled with the page references below.
    ]
    page_ids = [3 + index * 3 for index in range(len(pages))]
    kids = " ".join(f"{page_id} 0 R" for page_id in page_ids)
    objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode()

    for page_id, text in zip(page_ids, pages):
        escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        content = f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("ascii")
        content_id = page_id + 1
        font_id = page_id + 2
        objects.extend(
            [
                (
                    f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                    f"/Resources << /Font << /F1 {font_id} 0 R >> >> "
                    f"/Contents {content_id} 0 R >>"
                ).encode(),
                (
                    f"<< /Length {len(content)} >>\nstream\n".encode()
                    + content
                    + b"\nendstream"
                ),
                b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            ]
        )

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{number} 0 obj\n".encode() + body + b"\nendobj\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode())
    pdf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode()
    )
    return bytes(pdf)


def test_extracts_text_from_pdf_path_and_keeps_page_breaks(tmp_path):
    pdf_path = tmp_path / "sample.pdf"
    pdf_path.write_bytes(make_text_pdf("First page text", "Second page text"))

    text = extract_pdf_text(pdf_path)

    assert text == "First page text\n\nSecond page text"


def test_extracts_bytes_and_restores_file_position():
    stream = io.BytesIO(make_text_pdf("Readable PDF text"))
    stream.seek(9)

    text = extract_pdf_text(stream)

    assert text == "Readable PDF text"
    assert stream.tell() == 9
    assert not stream.closed


def test_rejects_invalid_pdf_bytes():
    with pytest.raises(PDFExtractionError, match="Could not read PDF text"):
        extract_pdf_text(b"not a PDF")


def test_reports_pdf_without_extractable_text():
    blank_pdf = make_text_pdf("", "")

    with pytest.raises(PDFExtractionError, match="no extractable text"):
        extract_pdf_text(blank_pdf)
