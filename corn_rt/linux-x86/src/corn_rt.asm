bits 64
; defaults:
NULL equ 0

; syscalls:
SYS_MMAP equ 9
SYS_MUNMAP equ 11

PROT_READ       equ 1
PROT_WRITE      equ 2

MAP_PRIVATE     equ 2
MAP_ANONYMOUS   equ 0x20

; alignment:
ALIGNMENT equ 16
ALIGN_MASK equ ALIGNMENT - 1

%macro ALIGN 1
    add %1, ALIGN_MASK
    and %1, ~ALIGN_MASK
%endmacro

; page:
PAGE_SIZE equ 4096
MIN_PAGE_SIZE equ (2 * PAGE_SIZE) ; 8192

; free list data:
HEADER_SIZE equ 8
FOOTER_SIZE equ 8

FLAGS_MASK equ 0xF
OCCUPIED_MASK equ 0x1
SIZE_MASK equ -16

struc Sentinel
    .avail: resq 1
    .head: resq 1
    .foot: resq 1
endstruc

struc FreeNode
    .prev: resq 1
    .next: resq 1
endstruc

default rel
section .bss

first_free: resq 1
first_page: resq 1
num_pages: resq 1


section .text

global CORN__RT_INIT
global CORN__RT_NEW
global CORN__RT_DELETE

; INIT | Initializes the Corn runtime.
CORN__RT_INIT:
    call __init__heap

__init__heap:
    mov qword [first_free], NULL
    mov qword [first_page], NULL
    mov qword [num_pages], 0
    call __init__alloc_page
    ret


; NEW(size : unsigned quad) = ptr | allocates 'size' bytes, returning a pointer.
CORN__RT_NEW:
    add rdi, 2 * HEADER_SIZE
    ALIGN rdi

    call __new__get_usable_block

    test rax, rax
    jnz .have_block

    call __new__alloc_page

.have_block:
    mov rsi, rdi        ; size
    mov rdi, rax        ; header
    call __new__alloc_block
    ret


; get_usable_block(size : unsigned quad) = ptr?
;
;   NOTE: rdi is not modified and retains its value
__new__get_usable_block:

    mov r10, [first_free]

.search:
    test r10, r10
    jz .not_found

    ; r10 = FreeNode *
    ; r11 = Header *
    lea r11, [r10 - HEADER_SIZE]

    mov rax, [r11]

    ; Remove the 4 flag bits.
    and rax, SIZE_MASK

    ; if (block_size >= requested_size)
    cmp rax, rdi
    jae .found

    mov r10, [r10 + FreeNode.next]

    jmp .search

.found:
    mov rax, r11
    ret

.not_found:
    xor eax, eax
    ret

; alloc_page(size : unsigned quad) = ptr?
;
;   NOTE: rdi is not modified and retains its value
__init__alloc_page:
__new__alloc_page:
    push rdi
    cmp qword [num_pages], 0
    jne .subsequent_page

.first_page:
    ; TODO: Possibly move first page logic out into its own function
    mov rax, rdi
    add rax, PAGE_SIZE - 1
    and rax, -PAGE_SIZE

    jmp .have_map_size

.subsequent_page:
    mov rax, rdi
    add rax, Sentinel_size
    add rax, FOOTER_SIZE

    imul rax, 42

    add rax, PAGE_SIZE - 1
    and rax, -PAGE_SIZE
    
    cmp rax, MIN_PAGE_SIZE
    jae .have_map_size

    mov rax, MIN_PAGE_SIZE

.have_map_size:
    push rax

    mov rsi, rax
    mov rax, SYS_MMAP
    xor edi, edi
    mov edx, PROT_READ | PROT_WRITE
    mov r10d, MAP_PRIVATE | MAP_ANONYMOUS
    mov r8, -1
    xor r9d, r9d

    syscall

    cmp rax, -1
    je .mmap_failed
    mov r11, rax
    mov r10, [rsp]

    mov rax, Sentinel_size
    or rax, OCCUPIED_MASK
    mov [r11 + Sentinel.head], rax

    mov rax, Sentinel_size
    or rax, OCCUPIED_MASK
    mov [r11 + Sentinel.foot], rax

    lea r9, [r11 + r10 - FOOTER_SIZE]
    lea r8, [r11 + Sentinel_size]
    lea rcx, [r9 - FOOTER_SIZE]

    mov rax, r10
    sub rax, Sentinel_size
    sub rax, FOOTER_SIZE

    mov [r8], rax
    mov [rcx], rax
    mov [r11 + Sentinel.avail], rax

    mov rdi, r8
    call __new__add_node

    cmp qword [first_page], 0
    jne .have_first_page
    mov [first_page], r11

.have_first_page:
    inc qword [num_pages]
    mov rax, r8
    pop rcx
    pop rdi
    ret

.mmap_failed:
    pop rcx
    pop rdi
    xor eax, eax
    ret

__new__alloc_block:
    ret

__new__add_node:
    ret

; DELETE(p : ptr) | frees a pointer.
CORN__RT_DELETE:
    ret