// Output of pll programs: one "label: value" line per print statement.
module pll;
import bsp;
import io;

public function void print_value(string label, int value)
{
    io.print(label);
    bsp.putc(58);          // ':'
    bsp.putc(32);          // ' '
    bsp.putc(48 + value);  // '0' or '1'
    bsp.putc(10);          // newline
}
