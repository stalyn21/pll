"""Command line: ``pll program.pll -o program``."""

import argparse
import sys
from pathlib import Path

from pll.compiler import CompileError, build


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="pll",
        description="Compile a pll program into a Linux x86-64 executable.",
    )
    parser.add_argument("source", type=Path, help="program to compile (.pll)")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="executable to write (default: the source name without .pll)",
    )
    parser.add_argument(
        "--obj",
        type=Path,
        metavar="FILE",
        help="also save the linked ppci object file (JSON) to FILE",
    )
    args = parser.parse_args(argv)

    output = args.output or args.source.with_suffix("")
    if output == args.source:
        parser.error("the output would overwrite the source; use -o")
    try:
        build(args.source, output, args.obj)
    except CompileError as err:
        print(f"pll: {err}", file=sys.stderr)
        return 1
    except OSError as err:
        print(f"pll: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
