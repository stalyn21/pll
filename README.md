# pll
In process

## example.tcf

```
b = 1;
c = True and False or 0;
d = False and c or b;
print b;
print c;
```

## example.oj

```
{
  "arch": "x86_64",
  "images": [],
  "relocations": [
    {
      "offset": "0x4",
      "section": "code",
      "symbol": "pll_pll_epilog",
      "type": "apply_b_jmp32"
    }
  ],
  "sections": [
    {
      "address": "0x0",
      "alignment": "0x4",
      "data": "",
      "name": "data"
    },
    {
      "address": "0x0",
      "alignment": "0x4",
      "data": "55488bece9000000005dc3",
      "name": "code"
    }
  ],
  "symbols": [
    {
      "name": "pll_pll",
      "section": "code",
      "value": "0x0"
    },
    {
      "name": "pll_pll_block_entry",
      "section": "code",
      "value": "0x4"
    },
    {
      "name": "pll_pll_epilog",
      "section": "code",
      "value": "0x9"
    }
  ]
}
```

## pll.tex

```
Program: statements*=Statement;
Statement: (PrintStatement | AssignmentStatement) ';';
PrintStatement: 'print' var=ID;
AssignmentStatement: var=ID '=' expr=Expression;
Expression: Conjunction;
Conjunction: Disjunction ('and' Disjunction)*;
Disjunction: Value ('or' Value)*;
Value: ID | 0 | 1 | ('(' Expression ')');
```

## pll.py

```
from textx.metamodel import metamodel_from_file

pll_mm = metamodel_from_file('pll.tx')

# Load the program:
program = pll_mm.model_from_file('example.tcf')

for statement in program.statements:
    print(statement)
```

OUTPUT:

```
(dslenv) ulyssa@ulyssa:~/Documents/PL/project$ python toy.py
<textx:AssignmentStatement object at 0xff20ccd87cc0>
<textx:AssignmentStatement object at 0xff20ccd87908>
<textx:AssignmentStatement object at 0xff20ccd870b8>
<textx:PrintStatement object at 0xff20c9d87ac8>
<textx:PrintStatement object at 0xff20c9d95588>
```

```
from textx.metamodel import metamodel_from_file

pll_mm = metamodel_from_file('pll.tx')

# Load the program:
program = pll_mm.model_from_file('example.tcf')

#creates an IR-module
from ppci import ir
ir_module = ir.Module('pll')
ir_function = ir.Procedure('pll', ir.Binding.GLOBAL)
ir_module.add_function(ir_function)
ir_block = ir.Block('entry')
ir_function.entry = ir_block
ir_function.add_block(ir_block)

#translates the program from IR-code into an object for 
#the given target architecture, in this case x86_64
from ppci.irutils import Verifier
from ppci import api
Verifier().verify(ir_module)
obj1 = api.ir_to_object([ir_module], 'x86_64')
obj = api.link([obj1])
print(obj)

with open('example.oj', 'w') as f:
    obj.save(f)
    
```

## Finall code
```
import logging
import struct
from textx.metamodel import metamodel_from_file
from ppci import ir
from ppci.irutils import verify_module
from ppci import api


def pack_string(txt):
    ln = struct.pack('<Q', len(txt))
    return ln + txt.encode('ascii')


class TcfCompiler:
    """ Compiler for the Tcf language """
    logger = logging.getLogger('tcfcompiler')

    def __init__(self):
        self.int_size = 8
        self.int_type = ir.i64
        self.toy_mm = metamodel_from_file('pll.tx')
        self.toy_mm.register_obj_processors({
            'PrintStatement': self.handle_print,
            'AssignmentStatement': self.handle_assignment,
            'Expression': self.handle_expression,
            'Conjunction': self.handle_conjunction,
            'Disjunction': self.handle_disjuntion,
            })

    def compile(self, filename):
        self.variables = {}

        # Prepare the module:
        ir_module = ir.Module('pll')
        self.io_print2 = ir.ExternalProcedure('io_print2', [ir.ptr, self.int_type])
        ir_module.add_external(self.io_print2)
        ir_function = ir.Procedure('pll_pll', ir.Binding.GLOBAL)
        ir_module.add_function(ir_function)
        self.ir_block = ir.Block('entry')
        ir_function.entry = self.ir_block
        ir_function.add_block(self.ir_block)

        # Load the program:
        self.pll_mm.model_from_file('example.tcf')

        # Close the procedure:
        self.emit(ir.Exit())

        verify_module(ir_module)
        return ir_module

    def emit(self, instruction):
        self.ir_block.add_instruction(instruction)
        return instruction

    def handle_print(self, print_statement):
        self.logger.debug('print statement %s', print_statement.var)
        name = print_statement.var
        value = self.load_var(name)
        label_data = pack_string('{} :'.format(name))
        label = self.emit(ir.LiteralData(label_data, 'label'))
        label_ptr = self.emit(ir.AddressOf(label, 'label_ptr'))
        self.emit(ir.ProcedureCall(self.io_print2, [label_ptr, value]))

    def handle_assignment(self, assignment):
        self.logger.debug(
            'assign %s = %s', assignment.var, assignment.expr)
        name = assignment.var
        assert isinstance(name, str)

        # Create the variable on stack, if not already present:
        if name not in self.variables:
            alloc = self.emit(
                ir.Alloc(name + '_alloc', self.int_size, self.int_size))
            addr = self.emit(ir.AddressOf(alloc, name + '_addr'))
            self.variables[name] = addr
        mem_loc = self.variables[name]
        value = assignment.expr.ir_value
        self.emit(ir.Store(value, mem_loc))

    def handle_expression(self, expr):
        self.logger.debug('expression')
        expr.ir_value = expr.val.ir_value

    def handle_conjunction(self, conjunction):
        """ Process a conjunction element """
        self.logger.debug('conjunction')
        lhs = conjunction.base.ir_value
        for term in conjunction.terms:
            op = term.operator
            rhs = term.value.ir_value
            lhs = self.emit(ir.Binop(lhs, 'and', rhs, 'conjunction', self.int_type))
        sum.ir_value = lhs

    def handle_disjunction(self, disjunction):
        self.logger.debug('disjunction')
        lhs = self.get_value(diskunction.base)
        for factor in disjunction.factors:
            rhs = self.get_value(factor.value)
            lhs = self.emit(ir.Binop(lhs, 'or', rhs, 'disjuntion', self.int_type))
        product.ir_value = lhs

    def get_value(self, value):
        if isinstance(value, int):
            ir_value = self.emit(ir.Const(value, 'constant', self.int_type))
        elif isinstance(value, str):
            ir_value = self.load_var(value)
        else:  # It must be an expression!
            ir_value = value.ir_value
        return ir_value

    def load_var(self, var_name):
        mem_loc = self.variables[var_name]
        return self.emit(ir.Load(mem_loc, var_name, self.int_type))


tcf_compiler = TcfCompiler()
ir_module = tcf_compiler.compile('example.tcf')

obj1 = api.ir_to_object([ir_module], 'x86_64')
obj2 = api.c3c(['bsp.c3', '../../librt/io.c3'], [], 'x86_64')
obj3 = api.asm('linux.asm', 'x86_64')
obj = api.link([obj1, obj2, obj3], layout='layout.mmap')

print(obj)
with open('example.oj', 'w') as f:
    obj.save(f)

# Create a linux elf file:
api.objcopy(obj, 'code', 'elf', 'example')
```





