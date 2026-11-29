"""Rebuild PDF bookmarks (the outline) from the printed table of contents.

The TOC pages contain /Link annotations that point at named destinations
(e.g. ``/introduction-overview``). For each link we read the text drawn inside
its rectangle to get the title, use the section number ("1", "1.2", "1.2.3")
to get the nesting level, and add an outline item pointing at the same
destination.

Usage:
    python scripts/add_pdf_bookmarks.py input.pdf [output.pdf]
"""

import io
import re
import sys
from dataclasses import dataclass

from pypdf import PdfReader, PdfWriter
from pypdf.generic import Fit

SECTION_NUMBER = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+")


@dataclass
class TocEntry:
    title: str
    level: int
    dest_name: str
    page_number: int


def _page_text_spans(page):
    """Return (x, y, text) for every text run on a page, in user space."""
    spans = []

    def visitor(text, cm, tm, font_dict, font_size):
        if text.strip():
            # Combine the text matrix with the current transformation matrix.
            x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
            y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            spans.append((x, y, text))

    page.extract_text(visitor_text=visitor)
    return spans


def _dest_name(annot):
    dest = annot.get("/Dest")
    if dest is None:
        action = annot.get("/A")
        if action is not None and action.get("/S") == "/GoTo":
            dest = action.get("/D")
    if dest is None:
        return None
    return str(dest)


def _text_in_rect(spans, rect, pad=2.0):
    x0, y0, x1, y1 = (float(v) for v in rect)
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    inside = [
        (x, y, t)
        for x, y, t in spans
        if x0 - pad <= x <= x1 + pad and y0 - pad <= y <= y1 + pad
    ]
    # Top-to-bottom, then left-to-right.
    inside.sort(key=lambda s: (-round(s[1]), s[0]))
    return inside


def extract_toc(reader: PdfReader) -> list[TocEntry]:
    named = reader.named_destinations
    entries: list[TocEntry] = []
    seen_toc = False

    for page in reader.pages:
        annots = page.get("/Annots") or []
        links = []
        for ref in annots:
            annot = ref.get_object()
            if annot.get("/Subtype") != "/Link":
                continue
            name = _dest_name(annot)
            if name is not None and name in named:
                links.append((annot, name))

        if not links:
            # The TOC is a contiguous run of pages; stop once we leave it.
            if seen_toc:
                break
            continue
        seen_toc = True

        spans = _page_text_spans(page)
        min_x = min(float(a["/Rect"][0]) for a, _ in links)
        for annot, name in links:
            parts = _text_in_rect(spans, annot["/Rect"])
            words = [t.strip() for _, _, t in parts if t.strip()]
            # Drop the trailing page number and any dot leaders.
            while words and (words[-1].isdigit() or set(words[-1]) <= {"."}):
                words.pop()
            title = " ".join(words)
            title = re.sub(r"\s*\.{3,}\s*", " ", title).strip()
            if not title:
                continue

            m = SECTION_NUMBER.match(title)
            if m:
                level = m.group(1).count(".")
            else:
                # Fall back on indentation (~13.5pt per level here).
                level = round((float(annot["/Rect"][0]) - min_x) / 13.5)

            dest = named[name]
            entries.append(
                TocEntry(title, level, name, reader.get_destination_page_number(dest))
            )

    return entries


def add_bookmarks(src: str, dst: str) -> int:
    with open(src, "rb") as fh:  # load fully so dst may equal src
        reader = PdfReader(io.BytesIO(fh.read()))
    entries = extract_toc(reader)

    writer = PdfWriter(clone_from=reader)
    # Drop any existing outline so re-running is idempotent.
    if "/Outlines" in writer._root_object:
        del writer._root_object["/Outlines"]

    parents: list = []  # parents[level] = outline item at that depth
    for entry in entries:
        level = min(entry.level, len(parents))  # never skip a level
        parent = parents[level - 1] if level > 0 else None
        dest = reader.named_destinations[entry.dest_name]
        top = dest.get("/Top")
        fit = Fit.xyz(left=dest.get("/Left"), top=top, zoom=None) if top is not None else Fit.fit()
        item = writer.add_outline_item(title=entry.title, page_number=entry.page_number, parent=parent, fit=fit)
        del parents[level:]
        parents.append(item)

    writer.page_mode = "/UseOutlines"  # open with the bookmarks panel visible
    with open(dst, "wb") as fh:
        writer.write(fh)
    return len(entries)


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) == 3 else src
    n = add_bookmarks(src, dst)
    print(f"Added {n} bookmarks -> {dst}")
