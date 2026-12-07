"""Compile pll programs into Linux x86-64 executables.

The pipeline: textX parses the program with ``grammar.tx``, the object
processors below turn each statement into ppci IR, and ppci compiles the IR,
links it with the small runtime in ``runtime/`` and writes an ELF file.

Based on the ``toydsl`` example of ppci by Windel Bouwman (BSD-2-Clause).
"""

import logging
import struct
from importlib.resources import files
from pathlib import Path

from ppci import api, ir
from ppci.irutils import verify_module
from textx import metamodel_from_file

PACKAGE = files("pll")
GRAMMAR = PACKAGE / "grammar.tx"
RUNTIME = PACKAGE / "runtime"
ARCH = "x86_64"

logger = logging.getLogger("pll")


def pack_string(txt):
    """Encode a string the way the runtime expects it: length, then bytes."""
    ln = struct.pack("<Q", len(txt))
    return ln + txt.encode("ascii")


class Compiler:
    """Translate a pll program into a ppci IR module."""

    def __init__(self):
        self.int_size = 8
        self.int_type = ir.i64
        self.metamodel = metamodel_from_file(str(GRAMMAR))
        self.metamodel.register_obj_processors(
            {
                "PrintStatement": self.handle_print,
                "AssignmentStatement": self.handle_assignment,
                "Expression": self.handle_expression,
                "Conjunction": self.handle_conj,
                "Negation": self.handle_neg,
            }
        )

    def compile(self, source, filename=None):
        """Return the IR module for the program text ``source``."""
        self.variables = {}

        ir_module = ir.Module("toy")
        self.io_print2 = ir.ExternalProcedure("io_print2", [ir.ptr, self.int_type])
        ir_module.add_external(self.io_print2)
        ir_function = ir.Procedure("toy_toy", ir.Binding.GLOBAL)
        ir_module.add_function(ir_function)
        self.ir_block = ir.Block("entry")
        ir_function.entry = self.ir_block
        ir_function.add_block(self.ir_block)

        # The object processors emit the IR while textX builds the model.
        self.metamodel.model_from_str(source, file_name=filename)

        self.emit(ir.Exit())

        verify_module(ir_module)
        return ir_module

    def emit(self, instruction):
        self.ir_block.add_instruction(instruction)
        return instruction

    def handle_print(self, print_statement):
        logger.debug("print statement %s", print_statement.var)
        name = print_statement.var
        value = self.load_var(name)
        label_data = pack_string(f"{name} :")
        label = self.emit(ir.LiteralData(label_data, "label"))
        label_ptr = self.emit(ir.AddressOf(label, "label_ptr"))
        self.emit(ir.ProcedureCall(self.io_print2, [label_ptr, value]))

    def handle_assignment(self, assignment):
        logger.debug("assign %s = %s", assignment.var, assignment.expr)
        name = assignment.var
        assert isinstance(name, str)

        # Create the variable on the stack the first time it is assigned.
        if name not in self.variables:
            alloc = self.emit(ir.Alloc(name + "_alloc", self.int_size, self.int_size))
            addr = self.emit(ir.AddressOf(alloc, name + "_addr"))
            self.variables[name] = addr
        mem_loc = self.variables[name]
        value = assignment.expr.ir_value
        self.emit(ir.Store(value, mem_loc))

    def handle_expression(self, expr):
        logger.debug("expression")
        expr.ir_value = expr.val.ir_value

    def handle_conj(self, conj):
        """Process a chain of conjunctions and disjunctions."""
        logger.debug("conj")
        lhs = conj.base.ir_value
        for term in conj.terms:
            op = term.operator
            rhs = term.value.ir_value
            lhs = self.emit(ir.Binop(lhs, op, rhs, "conj", self.int_type))
        conj.ir_value = lhs

    def handle_neg(self, neg):
        logger.debug("neg")
        lhs = self.get_value(neg.base)
        for factor in neg.factors:
            rhs = self.get_value(factor.value)
            lhs = self.emit(ir.Binop(lhs, "!", rhs, "neg", self.int_type))
        neg.ir_value = lhs

    def get_value(self, value):
        if isinstance(value, int):
            ir_value = self.emit(ir.Const(value, "constant", self.int_type))
        elif isinstance(value, str):
            ir_value = self.load_var(value)
        else:  # It must be an expression.
            ir_value = value.ir_value
        return ir_value

    def load_var(self, var_name):
        mem_loc = self.variables[var_name]
        return self.emit(ir.Load(mem_loc, var_name, self.int_type))


def build(source_path, output_path, object_path=None):
    """Compile ``source_path`` into the executable ``output_path``.

    If ``object_path`` is given, the linked ppci object file is also saved
    there (JSON), which is useful to inspect the generated code.
    """
    source_path = Path(source_path)
    ir_module = Compiler().compile(source_path.read_text(), str(source_path))

    program = api.ir_to_object([ir_module], ARCH)
    runtime = api.c3c([str(RUNTIME / "bsp.c3"), str(RUNTIME / "io.c3")], [], ARCH)
    startup = api.asm(str(RUNTIME / "linux.asm"), ARCH)
    obj = api.link([program, runtime, startup], layout=str(RUNTIME / "layout.mmap"))

    if object_path is not None:
        with open(object_path, "w") as f:
            obj.save(f)

    api.objcopy(obj, "code", "elf", str(output_path))
    Path(output_path).chmod(0o755)
    return obj


__all__ = ["Compiler", "build"]
