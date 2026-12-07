; Program entry for Linux x86-64: run the program, then exit.
; From the ppci toydsl example (BSD-2-Clause, see LICENSE).

section reset
global start
global pll_main
global bsp_exit
start:
    call pll_main
    call bsp_exit

global bsp_syscall
bsp_syscall:
    mov rax, rdi ; abi param 1
    mov rdi, rsi ; abi param 2
    mov rsi, rdx ; abi param 3
    mov rdx, rcx ; abi param 4
    syscall
    ret
