"""Random expressions checked against an independent Python evaluator.

Each expression is written with the fewest parentheses the precedence
rules allow, so a wrong precedence or associativity changes the result.
Every operator is spelled at random in ASCII or in Unicode.
"""

import itertools
import random

from conftest import needs_x86_64_linux

pytestmark = needs_x86_64_linux

# Higher binds tighter. -> is right associative, the others left associative.
PRECEDENCE = {"<->": 1, "->": 2, "|": 3, "^": 4, "&": 5}
ATOM = 9
OPERATORS = {
    "&": lambda a, b: a & b,
    "^": lambda a, b: a ^ b,
    "|": lambda a, b: a | b,
    "->": lambda a, b: (1 - a) | b,
    "<->": lambda a, b: int(a == b),
}
SPELLINGS = {
    "!": ["!", "¬"],
    "&": ["&", "∧"],
    "^": ["^", "⊕"],
    "|": ["|", "∨"],
    "->": ["->", "→"],
    "<->": ["<->", "↔"],
}
CONSTANTS = {"0": 0, "1": 1, "true": 1, "false": 0}
LEAVES = ["p", "q", "r", *CONSTANTS]


def generate(rng, depth):
    if depth == 0 or rng.random() < 0.25:
        return rng.choice(LEAVES)
    if rng.random() < 0.2:
        return ("!", rng.choice(SPELLINGS["!"]), generate(rng, depth - 1))
    op = rng.choice(list(OPERATORS))
    spelling = rng.choice(SPELLINGS[op])
    return (op, spelling, generate(rng, depth - 1), generate(rng, depth - 1))


def evaluate(tree, env):
    if isinstance(tree, str):
        return env[tree] if tree in env else CONSTANTS[tree]
    if tree[0] == "!":
        return 1 - evaluate(tree[2], env)
    op, _, left, right = tree
    return OPERATORS[op](evaluate(left, env), evaluate(right, env))


def precedence(tree):
    return ATOM if isinstance(tree, str) or tree[0] == "!" else PRECEDENCE[tree[0]]


def render(tree):
    if isinstance(tree, str):
        return tree
    if tree[0] == "!":
        inner = render(tree[2])
        return tree[1] + (inner if precedence(tree[2]) == ATOM else f"({inner})")
    op, spelling, left, right = tree
    level = PRECEDENCE[op]
    right_assoc = op == "->"
    a, b = render(left), render(right)
    if precedence(left) < level or (precedence(left) == level and right_assoc):
        a = f"({a})"
    if precedence(right) < level or (precedence(right) == level and not right_assoc):
        b = f"({b})"
    return f"{a} {spelling} {b}"


def test_random_expressions(run):
    rng = random.Random(2021)
    trees = [generate(rng, 4) for _ in range(150)]
    for p, q, r in itertools.product([0, 1], repeat=3):
        env = {"p": p, "q": q, "r": r}
        source = f"p := {p}; q := {q}; r := {r};\n"
        source += "".join(f"print {render(tree)};\n" for tree in trees)
        expected = [f"{render(tree)}: {evaluate(tree, env)}" for tree in trees]
        assert run(source) == expected, env
