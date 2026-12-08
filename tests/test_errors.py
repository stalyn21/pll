"""Programs that must be rejected, with the position of the error."""

import pytest

from pll import CompileError, Compiler


@pytest.fixture(scope="module")
def compiler():
    return Compiler()


@pytest.mark.parametrize(
    ("source", "line", "col", "message"),
    [
        ("print x;", 1, 7, "'x' is used before it is assigned"),
        ("a := 1;\nb := a & c;", 2, 10, "'c' is used before it is assigned"),
        ("a := 2;", 1, 6, "'2' is not a truth value"),
        ("print 01;", 1, 7, "'01' is not a truth value"),
        ("print True;", 1, 7, "'True' is used before it is assigned"),
        ("a := 1\nprint a;", 2, 1, "syntax error: Expected"),
        ("a -> 1;", 1, 3, "syntax error: Expected ':='"),
        ("a := 1 ! 0;", 1, 8, "syntax error"),
        ("print := 1;", 1, 7, "Expected '!' or '¬' or a value or a variable or '('"),
        ("print (1;", 1, 9, "syntax error"),
        ("table := 1;", 1, 7, "syntax error"),
        (
            "a := 1;\ntable " + " | ".join(f"v{i}" for i in range(17)) + ";",
            2,
            1,
            "a table can have at most 16 variables, this one has 17",
        ),
        # Columns count characters, not UTF-8 bytes.
        ("print ¬¬∧ x;", 1, 9, "Expected '!' or '¬' or a value"),
        ("a := 1 ⇒ 0;", 1, 8, "Expected '&' or '∧'"),
    ],
)
def test_error_position_and_message(compiler, source, line, col, message):
    with pytest.raises(CompileError) as info:
        compiler.compile(source, "test.pll")
    err = info.value
    assert (err.line, err.col) == (line, col)
    assert message in err.message
    assert str(err).startswith(f"test.pll:{line}:{col}: ")


@pytest.mark.parametrize("name", ["printer", "tablet", "true_x", "false1", "_p", "P2"])
def test_names_that_start_like_keywords(compiler, name):
    compiler.compile(f"{name} := 1; print {name};")
