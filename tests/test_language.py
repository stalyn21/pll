"""Truth tables, precedence and associativity of the compiled programs."""

import pytest
from conftest import needs_x86_64_linux

pytestmark = needs_x86_64_linux

PAIRS = [(0, 0), (0, 1), (1, 0), (1, 1)]

TRUTH_TABLES = {
    "&": [0, 0, 0, 1],
    "^": [0, 1, 1, 0],
    "|": [0, 1, 1, 1],
    "->": [1, 1, 0, 1],
    "<->": [1, 0, 0, 1],
}


UNICODE = {"&": "∧", "^": "⊕", "|": "∨", "->": "→", "<->": "↔"}
ASCII = {u: a for a, u in UNICODE.items()}


@pytest.mark.parametrize("op", [*TRUTH_TABLES, *UNICODE.values()])
def test_truth_table(run, op):
    source = "".join(f"print {a} {op} {b};\n" for a, b in PAIRS)
    expected = [
        f"{a} {op} {b}: {v}"
        for (a, b), v in zip(PAIRS, TRUTH_TABLES[ASCII.get(op, op)], strict=True)
    ]
    assert run(source) == expected


def test_negation(run):
    assert run("print !0; print !1; print !!1;") == ["!0: 1", "!1: 0", "!!1: 1"]


def test_unicode_negation_and_mixed_spellings(run):
    source = "p := ¬0;\nprint ¬p;\nprint ¬(p ∧ 0) ↔ (!p | ¬0);\nprint 0 → 0 -> 0;"
    assert run(source) == ["¬p: 0", "¬(p ∧ 0) ↔ (!p | ¬0): 1", "0 → 0 -> 0: 1"]


def test_true_and_false(run):
    assert run("print true; print false;") == ["true: 1", "false: 0"]


def test_variables(run):
    source = """
        a := 1;
        b := a & 0;
        a := !a;        # reassignment
        print a;
        print b;
    """
    assert run(source) == ["a: 0", "b: 0"]


@pytest.mark.parametrize(
    ("expression", "value"),
    [
        ("!0 & 0", 0),  # (!0) & 0, not !(0 & 0)
        ("1 | 0 & 0", 1),  # 1 | (0 & 0), not (1 | 0) & 0
        ("1 ^ 1 & 0", 1),  # 1 ^ (1 & 0), not (1 ^ 1) & 0
        ("1 | 1 ^ 1", 1),  # 1 | (1 ^ 1), not (1 | 1) ^ 1
        ("1 | 1 -> 0", 0),  # (1 | 1) -> 0, not 1 | (1 -> 0)
        ("0 -> 0 -> 0", 1),  # 0 -> (0 -> 0), not (0 -> 0) -> 0
        ("1 <-> 0 -> 0", 1),  # 1 <-> (0 -> 0), not (1 <-> 0) -> 0
        ("0 <-> 0 <-> 0", 0),  # (0 <-> 0) <-> 0, left associative
        ("(1 | 0) & 0", 0),  # parentheses override precedence
    ],
)
def test_precedence_and_associativity(run, expression, value):
    assert run(f"print {expression};") == [f"{expression}: {value}"]


def test_label_collapses_whitespace(run):
    assert run("print   1  &\n   0;") == ["1 & 0: 0"]


def test_comments_and_empty_program(run):
    assert run("# nothing but a comment\n") == []
    assert run("") == []
