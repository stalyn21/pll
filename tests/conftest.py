import platform
import subprocess

import pytest

from pll import build

# The executables are Linux x86-64 ELF files: they can only run there.
can_run = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
needs_x86_64_linux = pytest.mark.skipif(
    not can_run, reason="runs Linux x86-64 executables"
)


@pytest.fixture
def run(tmp_path):
    """Compile a pll program, run it and return its output lines."""
    counter = 0

    def _run(source):
        nonlocal counter
        counter += 1
        program = tmp_path / f"program{counter}.pll"
        program.write_text(source)
        executable = tmp_path / f"program{counter}"
        build(program, executable)
        result = subprocess.run(
            [executable],
            capture_output=True,
            encoding="utf-8",
            check=True,
            timeout=10,
        )
        return result.stdout.splitlines()

    return _run
