"""The table statement: truth tables computed by a loop in the executable."""

import itertools
import random

from conftest import needs_x86_64_linux
from test_random import evaluate, generate, render

pytestmark = needs_x86_64_linux


def expected_table(text, names, function):
    """The lines a correct table prints, computed in Python."""
    lines = [" ".join([*names, "|", text])]
    for bits in itertools.product([0, 1], repeat=len(names)):
        cells = "".join(
            f"{bit}{' ' * len(name)}" for bit, name in zip(bits, names, strict=True)
        )
        lines.append(f"{cells}| {function(dict(zip(names, bits, strict=True)))}")
    return lines


def variables(tree):
    if isinstance(tree, str):
        return {tree} if tree in ("p", "q", "r") else set()
    return set().union(*(variables(child) for child in tree[2:]))


def test_implication_table(run):
    assert run("table p -> q;") == [
        "p q | p -> q",
        "0 0 | 1",
        "0 1 | 1",
        "1 0 | 0",
        "1 1 | 1",
    ]


def test_random_tables(run):
    rng = random.Random(1996)
    trees = [generate(rng, 4) for _ in range(60)]
    source = "".join(f"table {render(tree)};\n" for tree in trees)
    expected = []
    for tree in trees:
        names = sorted(variables(tree))
        expected += expected_table(
            render(tree), names, lambda env, tree=tree: evaluate(tree, env)
        )
    assert run(source) == expected


def test_columns_are_as_wide_as_the_names(run):
    assert run("table rain ∧ cold → snow;") == expected_table(
        "rain ∧ cold → snow",
        ["cold", "rain", "snow"],
        lambda e: int(not (e["rain"] and e["cold"]) or e["snow"]),
    )


def test_assignments_do_not_change_the_table_and_survive_it(run):
    # The last row leaves p = 1 if the table wrote to the assigned p.
    source = """
        p := 0;
        table p & q;
        print p;
        x := !p;        # first assigned after the loop
        print x;
    """
    lines = run(source)
    assert lines[:5] == ["p q | p & q", "0 0 | 0", "0 1 | 0", "1 0 | 0", "1 1 | 1"]
    assert lines[5:] == ["p: 0", "x: 1"]


def test_table_without_variables(run):
    assert run("table 1 & 0; table true;") == ["| 1 & 0", "| 0", "| true", "| 1"]


def test_sixteen_variables(run):
    names = [f"v{i:02d}" for i in range(16)]
    text = " ^ ".join(names)
    lines = run(f"table {text};")
    assert len(lines) == 1 + 2**16
    assert lines == expected_table(text, names, lambda env: sum(env.values()) % 2)
