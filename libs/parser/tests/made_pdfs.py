"""Makes the small PDFs of the tests, object by object, so that each one shows what it is about."""

from io import BytesIO
from itertools import count
from zlib import compress

from pypdf import PdfReader, PdfWriter

HELLO = b"BT /F1 12 Tf 72 700 Td (Hello) Tj ET"

PAGE_HEIGHT = 842

ESCAPES = str.maketrans({"(": r"\(", ")": r"\)"})

HELVETICA = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"

ExtraObjects = dict[int, bytes]

# The resource that `/X0 Do` draws.
DRAWING = b"/XObject << /X0 1000 0 R >>"
FORM = b"/Type /XObject /Subtype /Form /BBox [0 0 595 842]"


def draw_text(left: float, baseline: float, text: str, size: float = 10) -> bytes:
    """Draws a text; the baseline counts from the top of the page. Signs such as a bullet work too."""
    encoded = text.translate(ESCAPES).encode("cp1252")
    return b"BT /F1 %g Tf %g %g Td (%b) Tj ET " % (size, left, PAGE_HEIGHT - baseline, encoded)


def move_down(drawing: bytes, distance: float) -> bytes:
    """Moves everything that a page draws."""
    return b"q 1 0 0 1 0 %g cm %b Q " % (-distance, drawing)


def draw_lines(*texts: str, left: float = 50) -> bytes:
    """Draws texts below each other, 15 points apart; the first baseline is 100 points from the top."""
    placed = zip(count(100, 15), texts, strict=False)
    return b"".join(draw_text(left, *line) for line in placed)


def make_pdf(
    *drawings: bytes,
    extra: ExtraObjects | None = None,
    resources: bytes = b"",
    page: bytes = b"",
    catalog: bytes = b"",
) -> bytes:
    """Makes a PDF with one page for each drawing.

    `extra` adds objects from number 1000, to which the entries for the `resources`, each `page` and the `catalog` can
    refer.
    """
    page_ids = range(10, 10 + 2 * len(drawings), 2)
    kids = " ".join(f"{page_id} 0 R" for page_id in page_ids)
    bodies = {
        1: b"<< /Type /Catalog /Pages 2 0 R %b >>" % catalog,
        2: f"<< /Type /Pages /Kids [{kids}] /Count {len(drawings)} >>".encode(),
        3: b"<< /Font << /F1 %b >> %b >>" % (HELVETICA, resources),
    }
    for page_id, drawing in zip(page_ids, drawings, strict=True):
        bodies[page_id] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources 3 0 R /Contents {page_id + 1} 0 R "
        ).encode() + b"%b >>" % page
        bodies[page_id + 1] = make_stream(compress(drawing), b"/Filter /FlateDecode")
    return _assemble(bodies | (extra or {}))


def fill_up(pdf: bytes, size: int) -> bytes:
    """Makes a PDF as large as wanted, in whole kilobytes, with blank lines after its end.

    One long line would take a reader several seconds, because it looks for the start of the last line.
    """
    lines = (b" " * 1023 + b"\n") * (size // 1024)
    return pdf + lines[len(pdf) :]


def make_hanging_pdf() -> bytes:
    """Makes a small PDF that takes years to draw: each of 12 nested drawings draws the next one 10 times."""
    last = 1012
    extra = {
        number: make_stream(
            b"/X0 Do " * 10,
            f"/Resources << /XObject << /X0 {number + 1} 0 R >> >> ".encode() + FORM,
        )
        for number in range(1000, last)
    }
    extra[last] = make_stream(b"", FORM)
    return make_pdf(b"/X0 Do", extra=extra, resources=DRAWING)


def encrypt(pdf: bytes, user_password: str) -> bytes:
    """Encrypts a PDF; without a user password anybody can open it."""
    writer = PdfWriter(PdfReader(BytesIO(pdf)))
    writer.encrypt(user_password, "owner", algorithm="AES-256")
    encrypted = BytesIO()
    writer.write(encrypted)
    return encrypted.getvalue()


def make_stream(raw: bytes, entries: bytes = b"") -> bytes:
    """Makes the body of a stream object."""
    dictionary = b"<< /Length %d %b >>" % (len(raw), entries)
    return b"\n".join([dictionary, b"stream", raw, b"endstream"])


def update_pdf(pdf: bytes, drawing: bytes) -> bytes:
    """Adds another content of the first page behind the end of a PDF, as a program does that saves only changes."""
    old_table = pdf.rindex(b"xref\n0 1")
    updated = b"%b\n11 0 obj\n%b\nendobj\n" % (pdf, make_stream(drawing))
    entry = b"%010d 00000 n " % (len(pdf) + 1)
    trailer = b"trailer << /Size 12 /Root 1 0 R /Prev %d >>" % old_table
    end = b"startxref\n%d\n%%%%EOF" % len(updated)
    lines = [b"xref", b"11 1", entry, trailer, end]
    return updated + b"\n".join(lines)


def _assemble(bodies: dict[int, bytes]) -> bytes:
    pdf = b"%PDF-1.7\n"
    table = [b"xref", b"0 1", b"0000000000 65535 f "]
    for number, body in bodies.items():
        table += [b"%d 1" % number, b"%010d 00000 n " % len(pdf)]
        pdf += b"\n".join([b"%d 0 obj" % number, body, b"endobj", b""])
    size = max(bodies) + 1
    trailer = b"trailer << /Size %d /Root 1 0 R >>" % size
    end = [trailer, b"startxref", b"%d" % len(pdf), b"%%EOF"]
    return pdf + b"\n".join(table + end)
