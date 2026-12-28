"""Tests of the greeting, the message and the number of Invoice / Exotic India."""

import pytest
from checks import only
from exotic_india import list_leftovers, read_complete, vary


@pytest.mark.parametrize(
    "printed", ["Hello Sam,", "Hey Sam", "Hey you Sam, 5", "Hey there,", "Hey There,", "Hey 77,", "Hey -,"]
)
def test_other_greeting_is_a_leftover(printed: str) -> None:
    assert printed in list_leftovers(vary(greeting=(printed,)))


@pytest.mark.parametrize("printed", ["Paid", "VOID", "-"])
def test_word_instead_of_the_number_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary(number=(f"INVOICE NO. {printed}",))) == [printed]


@pytest.mark.parametrize("printed", ["Amount due: EUR 45.00", "Thank you. Amount due: EUR 45.00", "Paid:"])
def test_label_in_the_message_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary(message=(printed,))) == [printed]


@pytest.mark.parametrize("printed", ["Cancelled", "This is a credit note."])
def test_other_message_is_a_warning(printed: str) -> None:
    answer = read_complete(vary(message=(printed,)))

    warning = only(answer.warnings)
    assert (warning.code, warning.text) == ("unknown_message", printed)
    assert only(answer.variable_texts).text == printed
