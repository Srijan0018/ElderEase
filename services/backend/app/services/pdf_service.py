"""Minimal, dependency-free PDF writer for the review sheet.

The built-in PDF fonts cover Latin-1 only. If a value contains Kannada or
Devanagari characters we:
  - keep the value on screen (web app / extension review),
  - write a clear note inside the PDF,
  - and point the user to the printable review page, which uses the browser's
    own fonts and supports all three languages.
This limitation is documented in docs/API.md and docs/TEST-REPORT.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from textwrap import wrap

PAGE_WIDTH = 595
PAGE_HEIGHT = 842
MARGIN = 56
LINE_HEIGHT = 18
MAX_CHARS = 88


def _sanitize(text: str) -> tuple[str, bool]:
    out_chars = []
    replaced = False
    for char in text:
        try:
            char.encode("latin-1")
            out_chars.append(char)
        except UnicodeEncodeError:
            out_chars.append("?")
            replaced = True
    return "".join(out_chars), replaced


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


@dataclass
class _Line:
    text: str
    bold: bool = False
    gap_before: int = 0


def build_pdf(title: str, subtitle: str, rows: list[tuple[str, str]], note: str = "") -> bytes:
    lines: list[_Line] = [_Line(title, bold=True, gap_before=0), _Line(subtitle)]
    replaced_any = False
    for label, value in rows:
        label_clean, r1 = _sanitize(label)
        value_clean, r2 = _sanitize(value)
        replaced_any = replaced_any or r1 or r2
        wrapped = wrap(f"{label_clean}: {value_clean}", width=MAX_CHARS) or [f"{label_clean}:"]
        lines.append(_Line(wrapped[0], gap_before=8))
        for extra in wrapped[1:]:
            lines.append(_Line(extra))
    lines.append(_Line("", gap_before=14))
    footer = note or (
        "ElderEase AI prepared this review sheet from information you approved. "
        "No form was submitted and no document was signed. Please check every value "
        "on the website before you submit the application yourself."
    )
    footer_clean, _ = _sanitize(footer)
    for chunk in wrap(footer_clean, width=MAX_CHARS):
        lines.append(_Line(chunk))
    if replaced_any:
        note_clean, _ = _sanitize(
            "Note: some Kannada/Hindi characters cannot be shown with the built-in PDF font. "
            "The full-language version is available in the printable review page in ElderEase."
        )
        for chunk in wrap(note_clean, width=MAX_CHARS):
            lines.append(_Line(chunk))

    lines.append(_Line(f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}", gap_before=14))

    # Lay out across pages.
    pages: list[list[tuple[int, _Line]]] = []
    current: list[tuple[int, _Line]] = []
    y = PAGE_HEIGHT - MARGIN
    for line in lines:
        y -= line.gap_before
        if y < MARGIN + 20:
            pages.append(current)
            current = []
            y = PAGE_HEIGHT - MARGIN - line.gap_before
        y -= LINE_HEIGHT
        current.append((y, line))
    pages.append(current)

    objects: list[bytes] = []
    # 1 catalog, 2 pages, 3 regular font, 4 bold font, then pages + contents
    page_ids = []
    content_ids = []
    next_id = 5
    for _ in pages:
        page_ids.append(next_id)
        content_ids.append(next_id + 1)
        next_id += 2

    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode("latin-1"))
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")

    for page_index, page_lines in enumerate(pages):
        content_parts = ["BT", "/F1 11 Tf", f"{MARGIN} 0 Td"]
        first = True
        for ypos, line in page_lines:
            if first:
                content_parts.append(f"1 0 0 1 {MARGIN} {ypos} Tm")
                first = False
            else:
                content_parts.append(f"1 0 0 1 {MARGIN} {ypos} Tm")
            font = "/F2" if line.bold else "/F1"
            size = 16 if line.bold else 11
            content_parts.append(f"{font} {size} Tf")
            text_clean, _ = _sanitize(line.text)
            content_parts.append(f"({_escape(text_clean)}) Tj")
        content_parts.append("ET")
        stream = "\n".join(content_parts).encode("latin-1", "replace")
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_WIDTH} {PAGE_HEIGHT}] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {content_ids[page_index]} 0 R >>"
            ).encode("latin-1")
        )
        objects.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")

    # Serialize with a cross-reference table.
    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = []
    for index, body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += f"{index} 0 obj\n".encode("latin-1") + body + b"\nendobj\n"
    xref_start = len(pdf)
    pdf += f"xref\n0 {len(objects) + 1}\n".encode("latin-1")
    pdf += b"0000000000 65535 f \n"
    for offset in offsets:
        pdf += f"{offset:010d} 00000 n \n".encode("latin-1")
    pdf += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_start}\n%%EOF\n"
    ).encode("latin-1")
    return bytes(pdf)
