"""Tests of the parse operation: form fields, annotations, patterns, images and links."""

from typing import TYPE_CHECKING

import pytest
from checks import only, parse_as, read_text
from deterministic_parser import Complete, Incomplete, UnknownLayout, parse_pdf
from deterministic_parser.result import Box, FormField, Image, Link
from made_pdfs import DRAWING, FORM, HELLO, draw_text, make_pdf, make_stream

if TYPE_CHECKING:
    from conftest import MakeLibrary

READ_ALL = 'document.data.read("text", page)'
FONT = b"/Resources << /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >> >>"
APPEARANCE = make_stream(b"BT /F1 10 Tf 2 2 Td (Added later) Tj ET", FORM + FONT)
SHOWN_VALUE = make_stream(b"BT /F1 10 Tf 2 2 Td (An) Tj (n) Tj ET", FORM + FONT)
PLACE = b"/Rect [100 700 200 720]"
PLACE_BOX = Box(left=100, top=122, right=200, bottom=142)


# The font is not in the resources, so that a viewer takes a similar one.
OWN_FONT = make_stream(b"BT /Helv 10 Tf 2 2 Td (Added later) Tj ET", FORM)
CHECK_MARK = make_stream(b"BT /F1 10 Tf (4) Tj ET", FORM + FONT)


def make_annotated_pdf(entries: bytes, appearance: bytes = APPEARANCE, drawing: bytes = HELLO) -> bytes:
    annotation = b"<< /Type /Annot %b %b >>" % (PLACE, entries)
    extra = {1000: annotation, 1001: appearance, 1002: OWN_FONT}
    return make_pdf(drawing, page=b"/Annots [1000 0 R]", extra=extra)


def make_form_pdf(field: bytes, drawing: bytes = HELLO) -> bytes:
    """Makes a form with one field, which is also its own place on the page."""
    body = b"<< /Type /Annot /Subtype /Widget %b %b >>" % (PLACE, field)
    form = b"/AcroForm << /Fields [1000 0 R] >>"
    return make_pdf(
        drawing,
        page=b"/Annots [1000 0 R]",
        catalog=form,
        extra={
            1000: body,
            1001: APPEARANCE,
            1002: b"<< /T (form) >>",
            1003: make_stream(b"In a stream"),
            1004: SHOWN_VALUE,
            1005: CHECK_MARK,
        },
    )


@pytest.mark.parametrize(
    ("field", "name", "text"),
    [
        (b"/FT /Tx /T (customer) /V (Ann) /AP << /N 1004 0 R >>", "customer", "Ann"),
        (
            b"/FT /Tx /T (customer) /V <FEFF00C1> /Parent 1002 0 R",
            "form.customer",
            "\N{LATIN CAPITAL LETTER A WITH ACUTE}",
        ),
        (b"/FT /Ch /T (country) /V (hu) /Opt [[(at) (Austria)] [(hu) (Hungary)]]", "country", "Hungary"),
        (b"/FT /Ch /T (days) /V [(Mon) (Tue)] /Opt [(Mon) (Tue)]", "days", "Mon\nTue"),
        (b"/FT /Btn /T (agreed) /AS /Yes /V /Yes /AP << /N << /Yes 1005 0 R >> >>", "agreed", "Yes"),
        (b"/FT /Tx /T (long) /V 1003 0 R", "long", "In a stream"),
    ],
    ids=["text", "name with a parent", "choice", "several choices", "check box", "stream"],
)
def test_filled_form_field(make_library: MakeLibrary, field: bytes, name: str, text: str) -> None:
    pdf = make_form_pdf(field)
    ignoring = make_library({"first": READ_ALL})

    answer = parse_as(Incomplete, pdf, ignoring)

    expected = FormField(name=name, text=text, page=1, box=PLACE_BOX)
    assert answer.form_fields == (expected,)
    assert answer.leftovers == ()


@pytest.mark.parametrize("kind", [b"/FT /Tx", b"/FT /Ch /Opt [(Ann) (Bob)]"], ids=["text", "choice"])
def test_field_that_shows_other_text_is_not_complete(make_library: MakeLibrary, kind: bytes) -> None:
    pdf = make_form_pdf(kind + b" /T (customer) /V (Ann) /AP << /N 1001 0 R >>")
    body = 'document.data.read("text", page, document.form_field("customer"))'

    answer = parse_as(Incomplete, pdf, make_library({"first": body}))

    assert answer.form_fields == ()
    leftover = only(answer.leftovers)
    assert (leftover.text, leftover.box) == ("Added later", PLACE_BOX)


def test_schema_can_claim_a_form_field_once(make_library: MakeLibrary) -> None:
    pdf = make_form_pdf(b"/FT /Tx /T (customer) /V (Ann)")
    body = """
        assert document.form_field("missing") is None
        document.data.read("text", document.form_field("customer"))
        document.fixed_text(page, "Hello")
    """
    library = make_library({"ann/first": body})

    assert read_text(parse_as(Complete, pdf, library)) == "Ann"


def test_form_field_cannot_be_claimed_twice(make_library: MakeLibrary) -> None:
    body = """
        customer = document.form_field("customer")
        document.fixed_text(page, "Hello")
        document.data.read("text", customer, customer)
    """

    answer = parse_as(Incomplete, make_form_pdf(b"/FT /Tx /T (customer) /V (Ann)"), make_library({"first": body}))

    assert "claimed already" in str(answer.failure)
    assert only(answer.form_fields).name == "customer"


@pytest.mark.parametrize(
    "field",
    [
        b"/FT /Tx /T (customer)",
        b"/FT /Tx /T (customer) /V ( )",
        b"/FT /Btn /T (agreed) /AS /Off /V /Off",
        b"/FT /Btn /T (agreed) /AS /Off /AP << /N << /Off 1005 0 R >> >>",
        b"/FT /Btn /T (send) /Ff 65536 /V /Yes",
        b"/FT /Tx /T (customer) /V (Ann) /F 2 /AP << /N 1001 0 R >>",
        b"/FT /Sig /T (signature)",
    ],
    ids=["empty", "blank", "not checked", "box of a font", "button", "hidden", "not signed"],
)
def test_field_without_visible_content_blocks_nothing(make_library: MakeLibrary, field: bytes) -> None:
    parse_as(Complete, make_form_pdf(field), make_library({"first": READ_ALL}))


def test_field_without_a_place_is_reported(make_library: MakeLibrary) -> None:
    form = b"/AcroForm << /Fields [1000 0 R 1000 0 R] >>"
    fields = {
        1000: b"<< /T (order) /Kids [1001 0 R] >>",
        1001: b"<< /T (number) /FT /Tx /V (17) /Parent 1000 0 R >>",
    }

    pdf = make_pdf(HELLO, catalog=form, extra=fields)
    answer = parse_as(Incomplete, pdf, make_library({"first": READ_ALL}))

    expected = FormField(name="order.number", text="17", page=None, box=None)
    assert answer.form_fields == (expected,)


def test_page_with_only_form_fields_has_readable_text(make_library: MakeLibrary) -> None:
    pdf = make_form_pdf(b"/FT /Tx /T (customer) /V (Ann)", drawing=b"")

    assert parse_pdf(pdf) == UnknownLayout()
    library = make_library({"first": 'document.data.read("text", document.form_field("customer"))'})
    parse_as(Complete, pdf, library)


@pytest.mark.parametrize(
    "entries",
    [
        b"/Subtype /FreeText /AP << /N 1001 0 R >>",
        b"/Subtype /FreeText /Contents (Added later)",
        b"/Subtype /Stamp /AS /On /AP << /N << /On 1001 0 R >> >>",
        b"/Subtype /Widget /FT /Sig /AP << /N 1001 0 R >>",
        b"/Subtype /Widget /FT /Btn /Ff 65536 /AP << /N 1001 0 R >>",
        b"/Subtype /Widget /FT /Btn /Ff 65536 /MK << /CA (Added later) >>",
        b"/Subtype /FreeText /RC (<body><p>Added <b>later</b></p></body>)",
        b"/Subtype /Line /Cap true /Contents (Added later)",
        b"/Subtype /Redact /OverlayText (Added later)",
        b"/Subtype /Stamp /AP << /N 1002 0 R >>",
    ],
    ids=[
        "text box",
        "text box without a drawing",
        "stamp",
        "signature",
        "button",
        "caption",
        "formatted",
        "line",
        "redaction",
        "own font",
    ],
)
def test_text_of_an_annotation_prevents_a_success(make_library: MakeLibrary, entries: bytes) -> None:
    answer = parse_as(Incomplete, make_annotated_pdf(entries), make_library({"first": READ_ALL}))

    leftover = only(answer.leftovers)
    assert (leftover.text, leftover.page, leftover.box) == ("Added later", 1, PLACE_BOX)
    assert answer.failure is None


@pytest.mark.parametrize(
    ("entries", "appearance"),
    [
        (b"/Subtype /FreeText /F 2 /AP << /N 1001 0 R >>", APPEARANCE),
        (b"/Subtype /Popup /AP << /N 1001 0 R >>", APPEARANCE),
        (b"/Subtype /Highlight /Contents (A note) /AP << /N 1001 0 R >>", make_stream(b"0 0 9 9 re f", FORM)),
        (b"/Subtype /Text /Contents (A note)", APPEARANCE),
        (b"/Subtype /Line /Contents (A note)", APPEARANCE),
        (b"/Subtype /FreeText /AP << /N 1001 0 R >>", make_stream(b"BT 3 Tr /F1 9 Tf (no) Tj ET", FORM + FONT)),
    ],
    ids=["hidden", "popup", "highlight", "note", "line", "invisible text"],
)
def test_annotation_without_text_blocks_nothing(make_library: MakeLibrary, entries: bytes, appearance: bytes) -> None:
    parse_as(Complete, make_annotated_pdf(entries, appearance), make_library({"first": READ_ALL}))


def test_annotation_without_a_font_prevents_a_success(make_library: MakeLibrary) -> None:
    pdf = make_annotated_pdf(b"/Subtype /Stamp /AP << /N 1001 0 R >>", make_stream(b"BT (Lost) Tj ET", FORM))

    answer = parse_as(Incomplete, pdf, make_library({"first": READ_ALL}))

    assert set(only(answer.leftovers).text) == {"\N{REPLACEMENT CHARACTER}"}


def test_page_with_only_a_text_box_has_readable_text() -> None:
    pdf = make_annotated_pdf(b"/Subtype /FreeText /AP << /N 1001 0 R >>", drawing=b"")

    assert parse_pdf(pdf) == UnknownLayout()


def test_undecodable_annotation_is_a_leftover(make_library: MakeLibrary) -> None:
    font = b"/Resources << /Font << /F1 << /Type /Font /Subtype /Type1 /Encoding << /Differences [65 /g1] >> >> >> >>"
    appearance = make_stream(b"BT /F1 9 Tf (A) Tj ET", FORM + font)

    answer = parse_as(
        Incomplete,
        make_annotated_pdf(b"/Subtype /Stamp /AP << /N 1001 0 R >>", appearance),
        make_library({"first": READ_ALL}),
    )

    assert [leftover.text for leftover in answer.leftovers] == ["\N{REPLACEMENT CHARACTER}"]


@pytest.mark.parametrize(
    "command",
    [b"/Pattern cs /P0 scn 0 0 200 200 re f", b"/Pattern CS /P0 SCN 0 0 200 200 re S", b"/X0 Do"],
    ids=["area", "line", "inside a drawing"],
)
def test_text_of_a_pattern_prevents_a_success(make_library: MakeLibrary, command: bytes) -> None:
    tile = b"/Type /Pattern /PatternType 1 /PaintType 1 /TilingType 1 /BBox [0 0 50 50] /XStep 50 /YStep 50 "
    # The pattern uses itself, which must not hang.
    patterns = b"/Pattern << /P0 1000 0 R >>"
    font = b"/Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >>"
    own = b"/Resources << %b %b >>" % (font, patterns)
    extra = {
        1000: make_stream(b"BT /F1 9 Tf 5 5 Td (COPY) Tj ET /Pattern cs /P0 scn", tile + own),
        1001: make_stream(b"/Pattern cs /P0 scn 0 0 200 200 re f", FORM + own),
    }
    resources = patterns + b" /XObject << /X0 1001 0 R >>"
    drawing = b" ".join((HELLO, command, command))
    pdf = make_pdf(drawing, extra=extra, resources=resources)

    answer = parse_as(Incomplete, pdf, make_library({"first": READ_ALL}))

    leftover = only(answer.leftovers)
    assert (leftover.text, leftover.page) == ("COPY", 1)


@pytest.mark.parametrize(
    "pattern",
    [
        make_stream(b"0 0 9 9 re f", b"/PatternType 1 /BBox [0 0 50 50] /Resources << >>"),
        b"<< /PatternType 2 /Shading << >> >>",
    ],
    ids=["tiles", "colour gradient"],
)
def test_pattern_without_text_blocks_nothing(make_library: MakeLibrary, pattern: bytes) -> None:
    drawing = HELLO + b" /Pattern cs /P0 scn 0 0 200 200 re f /Missing scn"
    pdf = make_pdf(drawing, extra={1000: pattern}, resources=b"/Pattern << /P0 1000 0 R >>")

    parse_as(Complete, pdf, make_library({"first": READ_ALL}))


def test_images_and_links_are_listed(make_library: MakeLibrary) -> None:
    pixel = make_stream(b"\x00", b"/Subtype /Image /Width 1 /Height 1 /ColorSpace /DeviceGray /BitsPerComponent 8")
    address = b"<< /Subtype /Link %b /A << /S /URI /URI (https://example.com/) >> >>" % PLACE
    inside = b"<< /Subtype /Link %b /Dest [10 0 R /Fit] >>" % PLACE
    pdf = make_pdf(
        draw_text(50, 100, "Hello") + b"q 50 0 0 20 100 700 cm /X0 Do Q",
        resources=DRAWING,
        page=b"/Annots [1001 0 R 1002 0 R << /Subtype /Link >>]",
        extra={1000: pixel, 1001: address, 1002: inside},
    )

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    place = Box(left=100, top=122, right=150, bottom=142)
    assert answer.images == (Image(page=1, box=place),)
    assert answer.links == (
        Link(page=1, box=PLACE_BOX, url="https://example.com/"),
        Link(page=1, box=PLACE_BOX, url=None),
    )
