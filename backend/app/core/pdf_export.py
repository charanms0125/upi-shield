"""Minimal zero-dependency PDF 1.4 report generator for real downloadable analytics exports."""

from typing import List


def _escape_pdf_text(text: str) -> str:
    safe = text.encode("latin-1", "replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_analytics_pdf(title: str, subtitle: str, lines: List[str]) -> bytes:
    """Generate a valid single- or multi-page PDF document from structured text lines."""
    lines_per_page = 46
    chunks = [lines[i : i + lines_per_page] for i in range(0, max(len(lines), 1), lines_per_page)]
    num_pages = len(chunks)

    objects: List[bytes] = []

    def add_obj(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    # 1: Catalog, 2: Pages (placeholder updated later), 3: Regular Font, 4: Bold Font
    add_obj(b"<< /Type /Catalog /Pages 2 0 R >>")
    add_obj(b"")  # placeholder for Pages
    font_regular_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    font_bold_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")

    page_ids: List[int] = []
    for page_idx, chunk in enumerate(chunks):
        stream_parts = ["BT"]
        y = 755
        if page_idx == 0:
            stream_parts.append(f"/F2 18 Tf 50 {y} Td ({_escape_pdf_text(title)}) Tj")
            y -= 20
            stream_parts.append(f"/F1 9 Tf 0 -20 Td ({_escape_pdf_text(subtitle)}) Tj")
            y -= 18
            stream_parts.append("0 -18 Td () Tj")
            stream_parts.append("ET")
            # Horizontal accent line
            stream_parts.append(f"0.14 0.39 0.92 RG 1.5 w 50 {y + 6} m 545 {y + 6} l S")
            y -= 16
            stream_parts.append(f"BT /F1 9.5 Tf 50 {y} Td")
        else:
            stream_parts.append(f"/F2 11 Tf 50 {y} Td ({_escape_pdf_text(title)} - Page {page_idx + 1}) Tj")
            y -= 24
            stream_parts.append(f"/F1 9.5 Tf 0 -24 Td")

        for line in chunk:
            if line.startswith("## "):
                stream_parts.append(f"/F2 11 Tf ({_escape_pdf_text(line[3:])}) Tj")
                stream_parts.append("/F1 9.5 Tf 0 -16 Td")
            else:
                stream_parts.append(f"({_escape_pdf_text(line[:105])}) Tj")
                stream_parts.append("0 -14 Td")

        stream_parts.append("ET")
        stream_data = "\n".join(stream_parts).encode("latin-1", "replace")
        content_id = add_obj(
            f"<< /Length {len(stream_data)} >>\nstream\n".encode("ascii")
            + stream_data
            + b"\nendstream"
        )
        page_id = add_obj(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                f"/Resources << /Font << /F1 {font_regular_id} 0 R /F2 {font_bold_id} 0 R >> >> "
                f"/Contents {content_id} 0 R >>"
            ).encode("ascii")
        )
        page_ids.append(page_id)

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {num_pages} >>".encode("ascii")

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for idx, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode("ascii"))
        out.extend(obj)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    out.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(out)
