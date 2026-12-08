"""Compile pll programs into Linux x86-64 executables.

The pipeline: textX parses the program with ``grammar.tx`` into a model, the
``Compiler`` walks that model and emits ppci IR, and ppci compiles the IR,
links it with the small runtime in ``runtime/`` and writes an ELF file.

It started from the ``toydsl`` example of ppci by Windel Bouwman
(BSD-2-Clause).
"""

import logging
import struct
from importlib.resources import files
from pathlib import Path

from ppci import api, ir
from ppci.irutils import verify_module
from textx import get_location, metamodel_from_file
from textx.exceptions import TextXSyntaxError

PACKAGE = files("pll")
GRAMMAR = PACKAGE / "grammar.tx"
RUNTIME = PACKAGE / "runtime"
RUNTIME_SOURCES = ["bsp.c3", "io.c3", "pll.c3"]
ARCH = "x86_64"

# Truth values are 0 and 1 held in a c3 ``int``, which is 32 bits on x86-64.
INT = ir.i32
INT_SIZE = 4

LITERALS = {"0": 0, "1": 1, "false": 0, "true": 1}

# textX names terminals by their regular expression in syntax errors.
READABLE = {
    r"'[0-9]+|true\b|false\b'": "a value",
    "'[A-Za-z_][A-Za-z0-9_]*'": "a variable",
}

logger = logging.getLogger("pll")


class CompileError(Exception):
    """An error in the pll program, with its position."""

    def __init__(self, message, filename=None, line=None, col=None):
        super().__init__(message)
        self.message = message
        self.filename = filename
        self.line = line
        self.col = col

    def __str__(self):
        where = ":".join(
            str(part) for part in (self.filename, self.line, self.col) if part
        )
        return f"{where}: {self.message}" if where else self.message


def pack_string(txt):
    """Encode a string as a c3 ``string``: a 32-bit length, then the bytes.

    The text is UTF-8, so the length counts bytes, not characters.
    """
    data = txt.encode("utf-8")
    return struct.pack("<I", len(data)) + data


class Compiler:
    """Translate a pll program into a ppci IR module."""

    def __init__(self):
        self.metamodel = metamodel_from_file(str(GRAMMAR), autokwd=True)

    def compile(self, source, filename=None):
        """Return the IR module for the program text ``source``."""
        self.source = source
        self.filename = filename
        try:
            model = self.metamodel.model_from_str(source, file_name=filename)
        except TextXSyntaxError as err:
            message = err.message.split(" => ")[0]
            for pattern, readable in READABLE.items():
                message = message.replace(pattern, readable)
            raise CompileError(
                f"syntax error: {message}", filename, err.line, err.col
            ) from None

        module = ir.Module("pll")
        self.print_value = ir.ExternalProcedure("pll_print_value", [ir.ptr, INT])
        module.add_external(self.print_value)
        main = ir.Procedure("pll_main", ir.Binding.GLOBAL)
        module.add_function(main)
        self.block = ir.Block("entry")
        main.entry = self.block
        main.add_block(self.block)

        self.variables = {}
        self.labels = 0
        # textX returns an empty string, not a model, for an empty program.
        for statement in getattr(model, "statements", []):
            if statement.__class__.__name__ == "Print":
                self.compile_print(statement)
            else:
                self.compile_assignment(statement)

        self.emit(ir.Exit())
        verify_module(module)
        return module

    # Statements

    def compile_assignment(self, assignment):
        value = self.expression(assignment.expr)
        name = assignment.var
        if name not in self.variables:
            alloc = self.emit(ir.Alloc(f"{name}_alloc", INT_SIZE, INT_SIZE))
            self.variables[name] = self.emit(ir.AddressOf(alloc, f"{name}_addr"))
        self.emit(ir.Store(value, self.variables[name]))

    def compile_print(self, statement):
        value = self.expression(statement.expr)
        label = self.emit(
            ir.LiteralData(pack_string(self.text(statement.expr)), "label")
        )
        label_ptr = self.emit(ir.AddressOf(label, "label_ptr"))
        self.emit(ir.ProcedureCall(self.print_value, [label_ptr, value]))

    # Expressions: every rule of the grammar has a method with its name.

    def expression(self, node):
        return getattr(self, node.__class__.__name__)(node)

    def Equivalence(self, node):
        # a <-> b is true when both are equal: not (a xor b).
        return self.chain(
            node.operands, lambda a, b: self.xor(self.xor(a, b), self.one())
        )

    def Implication(self, node):
        left = self.expression(node.left)
        if node.right is None:
            return left
        # a -> b is (not a) or b. The right side was parsed first as a nested
        # Implication, which makes the operator right associative.
        right = self.expression(node.right)
        return self.binop(self.xor(left, self.one()), "|", right)

    def Disjunction(self, node):
        return self.chain(node.operands, lambda a, b: self.binop(a, "|", b))

    def Xor(self, node):
        return self.chain(node.operands, self.xor)

    def Conjunction(self, node):
        return self.chain(node.operands, lambda a, b: self.binop(a, "&", b))

    def Negation(self, node):
        value = self.expression(node.operand)
        if node.negated:
            value = self.xor(value, self.one())
        return value

    def Group(self, node):
        return self.expression(node.expr)

    def Literal(self, node):
        if node.value not in LITERALS:
            raise self.error(
                node, f"'{node.value}' is not a truth value: use 0, 1, true or false"
            )
        return self.emit(ir.Const(LITERALS[node.value], "literal", INT))

    def Variable(self, node):
        if node.name not in self.variables:
            raise self.error(node, f"'{node.name}' is used before it is assigned")
        return self.emit(ir.Load(self.variables[node.name], node.name, INT))

    # Helpers

    def chain(self, operands, combine):
        """Fold a left associative chain of operands with ``combine``."""
        result = self.expression(operands[0])
        for operand in operands[1:]:
            result = combine(result, self.expression(operand))
        return result

    def binop(self, a, op, b):
        return self.emit(ir.Binop(a, op, b, "tmp", INT))

    def xor(self, a, b):
        return self.binop(a, "^", b)

    def one(self):
        return self.emit(ir.Const(1, "one", INT))

    def emit(self, instruction):
        self.block.add_instruction(instruction)
        return instruction

    def text(self, node):
        """The source text of ``node``, with runs of whitespace collapsed."""
        return " ".join(self.source[node._tx_position : node._tx_position_end].split())

    def error(self, node, message):
        location = get_location(node)
        return CompileError(message, self.filename, location["line"], location["col"])


def build(source_path, output_path, object_path=None):
    """Compile ``source_path`` into the executable ``output_path``.

    If ``object_path`` is given, the linked ppci object file is also saved
    there (JSON), which is useful to inspect the generated code.
    """
    source_path = Path(source_path)
    module = Compiler().compile(
        source_path.read_text(encoding="utf-8"), str(source_path)
    )

    program = api.ir_to_object([module], ARCH)
    runtime = api.c3c([str(RUNTIME / name) for name in RUNTIME_SOURCES], [], ARCH)
    startup = api.asm(str(RUNTIME / "linux.asm"), ARCH)
    obj = api.link([program, runtime, startup], layout=str(RUNTIME / "layout.mmap"))

    if object_path is not None:
        with open(object_path, "w") as f:
            obj.save(f)

    api.objcopy(obj, "code", "elf", str(output_path))
    Path(output_path).chmod(0o755)
    return obj


__all__ = ["CompileError", "Compiler", "build"]
