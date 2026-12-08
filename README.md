# pll: a propositional logic language compiled to Linux executables

[![CI](https://github.com/stalyn21/pll/actions/workflows/ci.yml/badge.svg)](https://github.com/stalyn21/pll/actions/workflows/ci.yml)

**[Versión en español](README.es.md)**

pll is a small language for propositional logic. A program assigns truth values to variables, prints formulas and their truth tables; the `pll` compiler turns it into a native x86-64 Linux executable of about 10 KB, with no C library and no interpreter behind it.

```
# de_morgan.pll
p := true;
q := false;

print !(p & q) <-> (!p | !q);
print !(p | q) <-> (!p & !q);
```

```console
$ pll de_morgan.pll -o de_morgan
$ ./de_morgan
!(p & q) <-> (!p | !q): 1
!(p | q) <-> (!p & !q): 1
```

Operators can also be written in Unicode, and `table` prints a whole truth table:

```console
$ cat modus_ponens.pll
table (p ∧ (p → q)) → q;
$ pll modus_ponens.pll && ./modus_ponens
p q | (p ∧ (p → q)) → q
0 0 | 1
0 1 | 1
1 0 | 1
1 1 | 1
```

More programs are in [`examples/`](examples).

## Install

pll is written in Python on top of [textX](https://textx.github.io/textX/) and [ppci](https://github.com/windelbouwman/ppci). ppci 0.5.8 does not run on Python 3.13 or later, so use Python 3.10 to 3.12:

```bash
uv venv -p 3.12 .venv && source .venv/bin/activate
uv pip install -e '.[dev]'          # or: python3.12 -m venv .venv && pip install -e '.[dev]'

pll examples/connectives.pll -o connectives && ./connectives
pll program.pll                      # writes ./program
pll program.pll --obj program.oj     # also saves the linked object file (JSON)
```

The executables run on Linux x86-64 only; the compiler itself runs anywhere Python does.

## The language

| Operator | Unicode | Meaning | Example | Precedence | Associativity |
|---|---|---|---|---|---|
| `!` | `¬` | not | `!p` | 1 (tightest) | prefix |
| `&` | `∧` | and | `p & q` | 2 | left |
| `^` | `⊕` | exclusive or | `p ^ q` | 3 | left |
| `\|` | `∨` | or | `p \| q` | 4 | left |
| `->` | `→` | implication | `p -> q` | 5 | right |
| `<->` | `↔` | equivalence | `p <-> q` | 6 (loosest) | left |

So `1 | 0 & 0` is `1 | (0 & 0)` and `p -> q -> r` is `p -> (q -> r)`, as in logic textbooks. Parentheses group as usual. The ASCII and Unicode spellings can be mixed, and `print` shows the expression as it was written.

| Element | Syntax |
|---|---|
| Values | `0`, `1`, `true`, `false` |
| Assignment | `name := expression;` |
| Output | `print expression;` prints `expression: 0` or `expression: 1` |
| Truth table | `table expression;` prints one row for every combination of values of the variables in the expression, in alphabetical order, up to 16 variables. Values assigned before do not count inside the table |
| Comments | `#` to the end of the line |
| Names | letters, digits and `_`, not starting with a digit; `print`, `table`, `true` and `false` are reserved |

Errors point to the place in the program and make `pll` exit with status 1. Three examples, from three different programs:

```console
pll: bad.pll:2:10: 'c' is used before it is assigned
pll: bad.pll:1:6: '2' is not a truth value: use 0, 1, true or false
pll: bad.pll:1:8: syntax error: Expected '&' or '∧' or '^' or '⊕' or '|' or '∨' or '->' or '→' or '<->' or '↔' or ';'
```

The full grammar is [`src/pll/grammar.tx`](src/pll/grammar.tx), one rule per precedence level. [`docs/grammar.svg`](docs/grammar.svg) shows the classes textX builds from it, generated with `textx generate src/pll/grammar.tx --target dot` and Graphviz.

## How it works

```mermaid
flowchart LR
    A[program.pll] -->|textX + grammar.tx| B[model]
    B -->|Compiler| C[ppci IR]
    C -->|ppci backend| D[x86-64 object]
    R[runtime: c3 + assembly] -->|ppci| E[objects]
    D --> L[ppci linker]
    E --> L
    L --> F[ELF executable]
```

1. **Parsing.** textX reads the program with the grammar and builds a model: one object per statement and per operator.
2. **Code generation.** [`Compiler`](src/pll/compiler.py) walks the model and emits ppci's intermediate representation. Truth values are 32-bit integers holding 0 or 1, so every operator becomes one or two machine operations: `!a` is `a ^ 1`, `a -> b` is `(a ^ 1) | b`, `a <-> b` is `(a ^ b) ^ 1`. Each variable is a slot on the stack. `table` compiles to a loop: a counter runs over the 2ⁿ rows and each variable takes one of its bits, so the executable stays the same size however many rows the table has.
3. **Runtime.** [`src/pll/runtime/`](src/pll/runtime) holds the code every program links with: the functions that print values and table rows, written in c3 (ppci's own systems language), and an assembly entry point that calls the program and exits through Linux system calls.
4. **Linking.** ppci compiles everything to x86-64, links it with a fixed memory layout and writes a statically linked ELF file.

## Tests

```bash
pytest -q      # 63 tests, about 20 seconds
```

The tests compile programs and run the executables. They check the truth table of every operator, precedence and associativity, the position of compile errors, the command line, and 150 random expressions against an independent Python evaluator, each with every combination of values. The random expressions are written with the fewest parentheses the precedence allows, so a precedence mistake changes their results; each operator is spelled at random in ASCII or Unicode. 60 random truth tables are checked row by row the same way. [CI](.github/workflows/ci.yml) runs ruff, the tests and the examples on Python 3.10, 3.11 and 3.12.

## History

pll started in June 2021 from the `toydsl` example of ppci, an arithmetic toy language: the compiler, the startup code and the memory layout came from there, and the grammar and the example programs were new. It was left unfinished. In 2026 it was reorganized and completed:

- The 2021 code is now an installable package with a `pll` command. The runtime file `io.c3`, which was missing, was added; with it, the 2021 program compiles to an executable byte-identical to the one committed in 2021.
- **Fixed:** `!` was a binary operator that crashed the compiler; `&` and `|` had the same precedence; any integer was accepted (`2 | 1` gave 3); `true` and `false` crashed the compiler; and the labels were printed cut, because the string length was packed as 8 bytes while a c3 `int` is 4 bytes on x86-64.
- **New:** exclusive or, implication and equivalence; `:=` for assignment (`->` is now implication); `print` of any expression; comments; error positions; tests and CI.
- **Version 0.2.0:** Unicode spellings of the operators, the `table` statement and the grammar diagram.

## License

[BSD-2-Clause](LICENSE). The compiler started from ppci's `toydsl` example and the runtime files come from ppci, both by Windel Bouwman under the same license.
