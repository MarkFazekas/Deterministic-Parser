"""Finds out which layers of a PDF, called optional content in its specification, are switched off.

Viewers differ in the rare settings, so a layer is off only if every reading of its settings says so. The answer is
None if they disagree or cannot be read, and such a layer counts as visible.
"""

from collections.abc import Callable, Iterable
from functools import lru_cache
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

from pdfminer.pdftypes import PDFObjRef, resolve1
from pdfminer.psparser import PSLiteral, literal_name

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

    from pdfminer.pdfdocument import PDFDocument

State = bool | None
Dictionary = dict[str, Any]

# More parts than any expression has; it stops one that contains itself.
MAX_EXPRESSION_PARTS = 200
SWITCHES: Mapping[str, State] = MappingProxyType({"ON": True, "OFF": False})


def is_switched_off(reference: object) -> bool:
    """Tells whether a viewer certainly hides what belongs to a layer, or to a membership in several layers."""
    if isinstance(reference, PDFObjRef) and reference.doc is not None:
        return _judge(reference.doc, reference.objid) is False
    entries = _read_dictionary(reference)
    is_membership = _read_name(entries.get("Type")) == "OCMD"
    return is_membership and _judge_membership(entries) is False


# A page may name the same layer for each of its strings.
@lru_cache
def _judge(document: PDFDocument, number: int) -> State:
    reference = PDFObjRef(document, number)
    entries = _read_dictionary(reference)
    is_membership = _read_name(entries.get("Type")) == "OCMD"
    return _judge_membership(entries) if is_membership else _judge_group(reference)


def _judge_membership(entries: Dictionary) -> State:
    expression = resolve1(entries.get("VE"))
    if isinstance(expression, list):
        return _judge_expression(expression, iter(range(MAX_EXPRESSION_PARTS)))
    groups = entries.get("OCGs")
    members = _read_list(groups) or [groups]
    states = [_judge_group(member) for member in members if resolve1(member)]
    if not states:
        return True
    policy = _read_name(entries.get("P")) or "AnyOn"
    judge = POLICIES.get(policy)
    return judge(states) if judge else None


def _judge_expression(expression: list[Any], budget: Iterator[int]) -> State:
    """Judges an expression as long as the budget, which it shares with the expressions inside it, is not used up."""
    operator, *operands = expression or [None]
    affordable = zip(operands, budget, strict=False)
    states = [_judge_operand(operand, budget) for operand, _ in affordable]
    if not states or len(states) < len(operands):
        return None
    name = _read_name(operator)
    if name == "Not" and len(states) == 1:
        return _negate(states[0])
    judge = OPERATORS.get(name)
    return judge(states) if judge else None


def _judge_operand(operand: object, budget: Iterator[int]) -> State:
    inner = resolve1(operand)
    if isinstance(inner, list):
        return _judge_expression(inner, budget)
    return _judge_group(operand)


def _judge_group(reference: object) -> State:
    """Tells whether a single layer is on when the document is opened."""
    if not isinstance(reference, PDFObjRef) or reference.doc is None:
        return None
    group = _read_dictionary(reference)
    catalog = _read_dictionary(reference.doc.catalog)
    layers = _read_dictionary(catalog.get("OCProperties"))
    settings = _read_dictionary(layers.get("D"))
    is_for_viewing = _is_for_viewing(group) and _is_for_viewing(settings)
    if not is_for_viewing or not _is_listed(reference, layers.get("OCGs")):
        return None
    configured = _read_switch(reference, settings)
    return _apply_usage(configured, group, _find_categories(reference, settings))


def _read_switch(reference: PDFObjRef, settings: Dictionary) -> State:
    is_on = _is_listed(reference, settings.get("ON"))
    is_off = _is_listed(reference, settings.get("OFF"))
    if is_on or is_off:
        return None if is_on and is_off else is_on
    return _read_name(settings.get("BaseState")) != "OFF"


def _apply_usage(configured: State, group: Dictionary, categories: set[str]) -> State:
    """Takes into account what the layer says about its use, which some viewers read only if they are told to."""
    usage = _read_dictionary(group.get("Usage"))
    view = _read_dictionary(usage.get("View"))
    shown = SWITCHES.get(_read_name(view.get("ViewState")))
    automatic = categories.intersection(usage)
    if automatic:
        # Every other category depends on the viewer, such as on its zoom or its language.
        return shown if automatic == {"View"} else None
    return configured if shown in {None, configured} else None


def _find_categories(reference: PDFObjRef, settings: Dictionary) -> set[str]:
    """Finds the kinds of use by which a viewer switches the layer without being asked."""
    categories: set[str] = set()
    for rule in map(_read_dictionary, _read_list(settings.get("AS"))):
        is_for_layer = _is_listed(reference, rule.get("OCGs"))
        if is_for_layer and _read_name(rule.get("Event")) == "View":
            names = _read_list(rule.get("Category"))
            categories.update(map(_read_name, names))
    return categories


def _is_for_viewing(entries: Dictionary) -> bool:
    intent = entries.get("Intent")
    if intent is None:
        return True
    names = map(_read_name, _read_list(intent) or [intent])
    return bool({"View", "All"}.intersection(names))


def _is_listed(reference: PDFObjRef, references: object) -> bool:
    listed = [one.objid for one in _read_list(references) if isinstance(one, PDFObjRef)]
    return reference.objid in listed


def _is_any(states: Iterable[State]) -> State:
    known = set(states)
    if True in known:
        return True
    return None if None in known else False


def _negate(state: State) -> State:
    return None if state is None else not state


def _is_all(states: Iterable[State]) -> State:
    return _negate(_is_any(map(_negate, states)))


def _is_any_off(states: Iterable[State]) -> State:
    return _negate(_is_all(states))


def _is_all_off(states: Iterable[State]) -> State:
    return _negate(_is_any(states))


def _read_dictionary(reference: object) -> Dictionary:
    entries = resolve1(reference)
    return entries if isinstance(entries, dict) else {}


def _read_list(reference: object) -> list[Any]:
    parts = resolve1(reference)
    return parts if isinstance(parts, list) else []


def _read_name(reference: object) -> str:
    name = resolve1(reference)
    return str(literal_name(name)) if isinstance(name, PSLiteral) else ""


Judge = Callable[[Iterable[State]], State]
OPERATORS: Mapping[str, Judge] = MappingProxyType({"And": _is_all, "Or": _is_any})
POLICIES: Mapping[str, Judge] = MappingProxyType(
    {
        "AllOn": _is_all,
        "AnyOn": _is_any,
        "AnyOff": _is_any_off,
        "AllOff": _is_all_off,
    }
)
