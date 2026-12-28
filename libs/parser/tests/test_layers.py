"""Tests of the parse operation: text in a layer that is switched off is not seen."""

from typing import TYPE_CHECKING

import pytest
from checks import only, parse_as, read_text
from deterministic_parser import Complete
from made_pdfs import DRAWING, FORM, draw_text, make_pdf, make_stream

if TYPE_CHECKING:
    from conftest import MakeLibrary

READ_ALL = 'document.data.read("text", page)'
SEEN = draw_text(50, 100, "Seen")
SECRET = draw_text(50, 200, "secret text")
GROUP = b"<< /Type /OCG /Name (Notes) %b >>"
PLAIN_GROUP = GROUP % b""
IN_LAYER = b" /OC /L0 BDC %b EMC " % SECRET
# The layer 1001 is the one that the tests switch, and 1002 stays on.
LAYERS = b"/OCProperties << /OCGs [1001 0 R 1002 0 R] /D << %b >> >>"
OFF = b"/OFF [1001 0 R]"
SEEN_ON_SCREEN = b"/Usage << /View << /ViewState /ON >> >>"
UNSEEN_ON_SCREEN = b"/Usage << /View << /ViewState /OFF >> >>"
AUTOMATIC = b"/AS [<< /Event /View /Category [/%b] /OCGs [1001 0 R] >>]"


def make_layer_pdf(
    settings: bytes,
    *,
    group: bytes = PLAIN_GROUP,
    membership: bytes = b"1001 0 R",
    drawing: bytes = IN_LAYER,
    page: bytes = b"",
) -> bytes:
    """Makes a PDF whose layer L0 is a group or the given membership of groups."""
    extra = {
        1000: make_stream(SECRET, FORM + b" /OC 1001 0 R"),
        1001: group,
        1002: PLAIN_GROUP,
        1003: b"<< /Type /Annot /Subtype /FreeText /Rect [100 700 200 720] /Contents (note) /OC 1001 0 R >>",
    }
    resources = DRAWING + b" /Properties << /L0 %b >>" % membership
    return make_pdf(
        SEEN + drawing,
        extra=extra,
        resources=resources,
        page=page,
        catalog=LAYERS % settings,
    )


@pytest.mark.parametrize(
    "pdf",
    [
        make_layer_pdf(OFF),
        make_layer_pdf(b"/BaseState /OFF /ON [1002 0 R]"),
        make_layer_pdf(OFF, drawing=b"/OC /L0 BDC /Span BMC EMC q %b Q EMC EMC" % SECRET),
        make_layer_pdf(OFF, drawing=b"/X0 Do"),
        make_layer_pdf(OFF, drawing=b"/OC /L0 BDC /X0 Do EMC", group=GROUP % b"/Intent [/View /Design]"),
        make_layer_pdf(OFF, group=GROUP % UNSEEN_ON_SCREEN),
        make_layer_pdf(AUTOMATIC % b"View", group=GROUP % UNSEEN_ON_SCREEN),
        make_layer_pdf(OFF + AUTOMATIC % b"Zoom"),
        make_layer_pdf(OFF, membership=b"<< /Type /OCMD /OCGs 1001 0 R >>"),
        make_layer_pdf(OFF, membership=b"<< /Type /OCMD /P /AllOn /OCGs [1001 0 R 1002 0 R null] >>"),
        make_layer_pdf(OFF, membership=b"<< /Type /OCMD /P /AnyOff /OCGs [1002 0 R] >>"),
        make_layer_pdf(OFF, membership=b"<< /Type /OCMD /P /AllOff /OCGs [1001 0 R 1002 0 R] >>"),
        make_layer_pdf(OFF, membership=b"<< /Type /OCMD /VE [/And [/Not 1001 0 R] [/Or 1001 0 R]] >>"),
    ],
    ids=[
        "off",
        "all off",
        "nested marks",
        "drawing in a layer",
        "drawing in a mark",
        "off on screen",
        "switched off by the viewer",
        "unused category",
        "member of one",
        "not all on",
        "none off",
        "not all off",
        "expression",
    ],
)
def test_text_in_a_layer_that_is_off_is_only_a_warning(make_library: MakeLibrary, pdf: bytes) -> None:
    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "Seen"
    warning = only(answer.warnings)
    assert (warning.code, warning.page, warning.character_count) == ("invisible_text", 1, 10)


@pytest.mark.parametrize(
    "pdf",
    [
        make_layer_pdf(b""),
        make_layer_pdf(b"/BaseState /OFF /ON [1001 0 R]"),
        make_layer_pdf(OFF + b"/ON [1001 0 R]"),
        make_layer_pdf(OFF).replace(b"/OCGs [1001 0 R 1002 0 R] /D", b"/OCGs [1002 0 R] /D"),
        make_layer_pdf(OFF, group=GROUP % b"/Intent /Design"),
        make_layer_pdf(OFF + b"/Intent /Design"),
        make_layer_pdf(OFF, group=GROUP % SEEN_ON_SCREEN),
        make_layer_pdf(b"", group=GROUP % UNSEEN_ON_SCREEN),
        make_layer_pdf(OFF + AUTOMATIC % b"View", group=GROUP % SEEN_ON_SCREEN),
        make_layer_pdf(OFF + AUTOMATIC % b"Zoom", group=GROUP % b"/Usage << /Zoom << /min 1 >> >>"),
        make_layer_pdf(OFF, membership=b"<< /Type /OCMD /OCGs [1001 0 R 1002 0 R] >>"),
        make_layer_pdf(OFF, membership=b"<< /Type /OCMD /OCGs [null] >>"),
        make_layer_pdf(OFF, membership=b"<< /Type /OCMD /VE [/Maybe 1001 0 R] >>"),
        make_layer_pdf(OFF, membership=PLAIN_GROUP),
        make_layer_pdf(OFF, membership=b"1009 0 R"),
        make_layer_pdf(OFF, drawing=b"/OC /L0 BDC EMC EMC " + SECRET),
        make_layer_pdf(OFF, drawing=b"/OC /L9 BDC %b EMC /Span /L0 BDC EMC" % SECRET),
    ],
    ids=[
        "on",
        "only this one on",
        "on and off",
        "not a layer of the document",
        "layer for another use",
        "settings for another use",
        "on on screen",
        "off on screen, but on",
        "switched on by the viewer",
        "depends on the zoom",
        "one of two is on",
        "member of nothing",
        "unknown expression",
        "nameless group",
        "missing group",
        "after the layer",
        "unknown layer",
    ],
)
def test_text_in_a_layer_that_may_be_on_is_offered(make_library: MakeLibrary, pdf: bytes) -> None:
    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "Seen\nsecret text"
    assert answer.warnings == ()


def test_unreadable_text_in_a_layer_that_is_off(make_library: MakeLibrary) -> None:
    text = SECRET.replace(b"/F1", b"/F9")
    pdf = make_layer_pdf(OFF, drawing=b"/OC /L0 BDC %b EMC" % text)

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert only(answer.warnings).code == "invisible_text"


def test_image_in_a_layer_that_is_off_is_not_listed(make_library: MakeLibrary) -> None:
    inline = b" q 9 0 0 9 300 300 cm BI /W 1 /H 1 /BPC 8 /CS /G ID a EI Q "
    pdf = make_layer_pdf(OFF, drawing=b"/OC /L0 BDC %b EMC" % inline)

    assert parse_as(Complete, pdf, make_library({"first": READ_ALL})).images == ()


def test_annotation_in_a_layer_that_is_off(make_library: MakeLibrary) -> None:
    pdf = make_layer_pdf(OFF, drawing=b"", page=b"/Annots [1003 0 R]")

    parse_as(Complete, pdf, make_library({"first": READ_ALL}))


def test_expression_that_contains_itself(make_library: MakeLibrary) -> None:
    membership = b"<< /Type /OCMD /VE 1000 0 R >>"
    endless = make_pdf(
        SEEN + IN_LAYER,
        resources=b"/Properties << /L0 %b >>" % membership,
        catalog=LAYERS % OFF,
        extra={1000: b"[/And 1000 0 R 1000 0 R 1001 0 R]", 1001: PLAIN_GROUP, 1002: PLAIN_GROUP},
    )

    answer = parse_as(Complete, endless, make_library({"first": READ_ALL}))

    assert read_text(answer) == "Seen\nsecret text"
