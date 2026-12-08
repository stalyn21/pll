"""The pll command and the example programs."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import needs_x86_64_linux

from pll.__main__ import main

EXAMPLES = Path(__file__).parent.parent / "examples"


def output_of(executable):
    return subprocess.run(
        [executable], capture_output=True, encoding="utf-8", check=True, timeout=10
    ).stdout.splitlines()


@needs_x86_64_linux
def test_logic_example(tmp_path):
    assert main([str(EXAMPLES / "logic.pll"), "-o", str(tmp_path / "logic")]) == 0
    assert output_of(tmp_path / "logic") == ["b: 0", "c: 1", "d: 1", "e: 0"]


@needs_x86_64_linux
def test_de_morgan_example(tmp_path):
    main([str(EXAMPLES / "de_morgan.pll"), "-o", str(tmp_path / "dm")])
    assert [line[-1] for line in output_of(tmp_path / "dm")] == ["1", "1", "1", "1"]


@needs_x86_64_linux
@pytest.mark.parametrize("example", sorted(p.name for p in EXAMPLES.glob("*.pll")))
def test_every_example_builds_and_runs(tmp_path, example):
    assert main([str(EXAMPLES / example), "-o", str(tmp_path / "out")]) == 0
    assert output_of(tmp_path / "out")


def test_default_output_name_and_object_file(tmp_path):
    source = tmp_path / "logic.pll"
    shutil.copy(EXAMPLES / "logic.pll", source)
    assert main([str(source), "--obj", str(tmp_path / "logic.oj")]) == 0
    assert (tmp_path / "logic").is_file()
    assert json.loads((tmp_path / "logic.oj").read_text())["arch"] == "x86_64"


def test_errors_exit_with_1(tmp_path, capsys):
    source = tmp_path / "bad.pll"
    source.write_text("print x;\n")
    assert main([str(source), "-o", str(tmp_path / "bad")]) == 1
    assert f"{source}:1:7: 'x' is used before it is assigned" in capsys.readouterr().err
    assert not (tmp_path / "bad").exists()


def test_missing_file_exits_with_1(tmp_path, capsys):
    assert main([str(tmp_path / "missing.pll")]) == 1
    assert "No such file" in capsys.readouterr().err


def test_refuses_to_overwrite_the_source(tmp_path):
    source = tmp_path / "program"
    source.write_text("print 1;\n")
    with pytest.raises(SystemExit):
        main([str(source)])
    assert source.read_text() == "print 1;\n"
