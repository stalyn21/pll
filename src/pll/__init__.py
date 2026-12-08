"""pll: a small propositional logic language compiled to Linux x86-64."""

import sys

if sys.version_info >= (3, 13):
    raise ImportError(
        "pll needs Python 3.10-3.12: its dependency ppci 0.5.8 imports the "
        "cgitb module, which was removed in Python 3.13."
    )

from pll.compiler import CompileError, Compiler, build  # noqa: E402

__all__ = ["CompileError", "Compiler", "build"]
__version__ = "0.2.0"
