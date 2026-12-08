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

// Truth tables: the header line, one cell per variable, then the result.

public function void print_line(string text)
{
    io.print(text);
    bsp.putc(10);
}

// The value, then enough spaces to reach the next column: the column is as
// wide as the variable name, plus one space between columns.
public function void print_cell(int value, int width)
{
    var int i;
    bsp.putc(48 + value);
    for (i = 0; i < width; i = i + 1)
    {
        bsp.putc(32);
    }
}

public function void print_result(int value)
{
    bsp.putc(124);         // '|'
    bsp.putc(32);
    bsp.putc(48 + value);
    bsp.putc(10);
}
