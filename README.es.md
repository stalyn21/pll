# pll: un lenguaje de lógica proposicional que compila a ejecutables de Linux

[![CI](https://github.com/stalyn21/pll/actions/workflows/ci.yml/badge.svg)](https://github.com/stalyn21/pll/actions/workflows/ci.yml)

**[English version](README.md)**

pll es un lenguaje pequeño de lógica proposicional. Un programa asigna valores de verdad a variables e imprime fórmulas; el compilador `pll` lo convierte en un ejecutable nativo de Linux x86-64 de unos 10 KB, sin biblioteca de C ni intérprete detrás.

```
# de_morgan.pll
p := true;
q := false;

print !(p & q) <-> (!p | !q);
print !(p | q) <-> (!p & !q);
```

```console
$ pll de_morgan.pll -o de_morgan
$ ./de_morgan
!(p & q) <-> (!p | !q): 1
!(p | q) <-> (!p & !q): 1
```

Hay más programas en [`examples/`](examples).

## Instalación

pll está escrito en Python sobre [textX](https://textx.github.io/textX/) y [ppci](https://github.com/windelbouwman/ppci). ppci 0.5.8 no funciona en Python 3.13 o posterior, así que hace falta Python 3.10 a 3.12:

```bash
uv venv -p 3.12 .venv && source .venv/bin/activate
uv pip install -e '.[dev]'          # o: python3.12 -m venv .venv && pip install -e '.[dev]'

pll examples/connectives.pll -o connectives && ./connectives
pll programa.pll                     # escribe ./programa
pll programa.pll --obj programa.oj   # guarda también el archivo objeto enlazado (JSON)
```

Los ejecutables solo funcionan en Linux x86-64; el compilador funciona donde funcione Python.

## El lenguaje

| Operador | Significado | Ejemplo | Precedencia | Asociatividad |
|---|---|---|---|---|
| `!` | negación | `!p` | 1 (la más fuerte) | prefijo |
| `&` | conjunción | `p & q` | 2 | izquierda |
| `^` | disyunción exclusiva | `p ^ q` | 3 | izquierda |
| `\|` | disyunción | `p \| q` | 4 | izquierda |
| `->` | implicación | `p -> q` | 5 | derecha |
| `<->` | equivalencia | `p <-> q` | 6 (la más débil) | izquierda |

Así, `1 | 0 & 0` es `1 | (0 & 0)` y `p -> q -> r` es `p -> (q -> r)`, como en los libros de lógica. Los paréntesis agrupan como siempre.

| Elemento | Sintaxis |
|---|---|
| Valores | `0`, `1`, `true`, `false` |
| Asignación | `nombre := expresión;` |
| Salida | `print expresión;` imprime `expresión: 0` o `expresión: 1` |
| Comentarios | `#` hasta el final de la línea |
| Nombres | letras, dígitos y `_`, sin empezar por dígito; `print`, `true` y `false` están reservados |

Los errores indican el lugar del programa y hacen que `pll` termine con código 1. Tres ejemplos, de tres programas distintos:

```console
pll: malo.pll:2:10: 'c' is used before it is assigned
pll: malo.pll:1:6: '2' is not a truth value: use 0, 1, true or false
pll: malo.pll:1:8: syntax error: Expected '&' or '^' or '|' or '->' or '<->' or ';'
```

La gramática completa está en [`src/pll/grammar.tx`](src/pll/grammar.tx), con una regla por nivel de precedencia.

## Cómo funciona

```mermaid
flowchart LR
    A[programa.pll] -->|textX + grammar.tx| B[modelo]
    B -->|Compiler| C[IR de ppci]
    C -->|backend de ppci| D[objeto x86-64]
    R[runtime: c3 + ensamblador] -->|ppci| E[objetos]
    D --> L[enlazador de ppci]
    E --> L
    L --> F[ejecutable ELF]
```

1. **Análisis.** textX lee el programa con la gramática y construye un modelo: un objeto por sentencia y por operador.
2. **Generación de código.** [`Compiler`](src/pll/compiler.py) recorre el modelo y emite la representación intermedia de ppci. Los valores de verdad son enteros de 32 bits con 0 o 1, así que cada operador se convierte en una o dos operaciones de máquina: `!a` es `a ^ 1`, `a -> b` es `(a ^ 1) | b`, `a <-> b` es `(a ^ b) ^ 1`. Cada variable ocupa un espacio en la pila.
3. **Runtime.** [`src/pll/runtime/`](src/pll/runtime) tiene el código con el que se enlaza cada programa: `print_value` y la salida de texto escritos en c3 (el lenguaje de sistemas de ppci), y un punto de entrada en ensamblador que llama al programa y termina con llamadas al sistema de Linux.
4. **Enlace.** ppci compila todo a x86-64, lo enlaza con una distribución de memoria fija y escribe un archivo ELF enlazado estáticamente.

## Pruebas

```bash
pytest -q      # 44 pruebas, unos 15 segundos
```

Las pruebas compilan programas y ejecutan los binarios. Comprueban la tabla de verdad de cada operador, la precedencia y la asociatividad, la posición de los errores de compilación, la línea de comandos, y 150 expresiones aleatorias frente a un evaluador independiente en Python, cada una con todas las combinaciones de valores. Las expresiones aleatorias se escriben con el mínimo de paréntesis que permite la precedencia, así que un error de precedencia cambia su resultado. El [CI](.github/workflows/ci.yml) ejecuta ruff, las pruebas y los ejemplos en Python 3.10, 3.11 y 3.12.

## Historia

pll empezó en junio de 2021 a partir del ejemplo `toydsl` de ppci, un lenguaje aritmético de juguete: el compilador, el código de arranque y la distribución de memoria salieron de ahí, y la gramática y los programas de ejemplo eran nuevos. Quedó sin terminar. En 2026 se reorganizó y se completó:

- El código de 2021 es ahora un paquete instalable con el comando `pll`. Se añadió el archivo `io.c3` del runtime, que faltaba; con él, el programa de 2021 compila a un ejecutable idéntico byte a byte al que se subió en 2021.
- **Corregido:** `!` era un operador binario que hacía fallar el compilador; `&` y `|` tenían la misma precedencia; se aceptaba cualquier entero (`2 | 1` daba 3); `true` y `false` hacían fallar el compilador; y las etiquetas se imprimían cortadas, porque la longitud del texto se guardaba en 8 bytes y un `int` de c3 ocupa 4 bytes en x86-64.
- **Nuevo:** disyunción exclusiva, implicación y equivalencia; `:=` para asignar (`->` es ahora la implicación); `print` de cualquier expresión; comentarios; posición de los errores; pruebas y CI.

## Licencia

[BSD-2-Clause](LICENSE). El compilador partió del ejemplo `toydsl` de ppci y los archivos del runtime vienen de ppci, ambos de Windel Bouwman con la misma licencia.
