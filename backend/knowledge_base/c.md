# C Programming Reference Notes

## Compilation process
A C program goes through preprocessing (handles `#include`, `#define`, conditional compilation), compilation (C to assembly), assembly (to object code) and linking (combines object files and libraries into an executable). With GCC: `gcc -Wall -Wextra -g main.c -o main`.

## Data types and sizes
Basic types: char (1 byte), short, int (usually 4 bytes), long, long long, float, double. Sizes are platform-dependent; use `sizeof` and `<stdint.h>` types like `int32_t` for fixed widths. Signed integer overflow is undefined behaviour; unsigned overflow wraps around.

## Pointers
A pointer stores a memory address. `&x` gives the address of x, `*p` dereferences p. Pointer arithmetic moves by the size of the pointed-to type: `p + 1` on an `int *` advances 4 bytes on most systems. A NULL pointer points nowhere; dereferencing it is undefined behaviour (usually a segmentation fault). A dangling pointer points to memory that has been freed or gone out of scope. A void pointer `void *` can hold any object address but must be cast before dereferencing.

## Arrays and strings
An array name decays to a pointer to its first element when passed to a function, so the function cannot know the length; pass it separately. C strings are char arrays terminated by `'\0'`. `strlen` does not count the terminator. Use `strncpy`/`snprintf` instead of `strcpy`/`sprintf` to avoid buffer overflows.

## Dynamic memory allocation
`malloc(n)` allocates n bytes (uninitialised), `calloc(count, size)` allocates zero-initialised memory, `realloc(p, n)` resizes, and `free(p)` releases. Always check for NULL after allocation. Every malloc must be matched by exactly one free; forgetting causes memory leaks, freeing twice causes a double-free bug. Tools like Valgrind and AddressSanitizer (`-fsanitize=address`) detect these errors.

```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int n = 5;
    int *arr = malloc(n * sizeof *arr);
    if (arr == NULL) return 1;
    for (int i = 0; i < n; i++) arr[i] = i * i;
    for (int i = 0; i < n; i++) printf("%d ", arr[i]);
    free(arr);
    return 0;
}
```

## Storage classes and scope
`auto` (default for locals), `static` (local static keeps its value between calls; a file-level static is private to that file), `extern` (declares a variable defined in another file), `register` (hint, obsolete). Local variables live on the stack, dynamic allocations on the heap, globals and statics in the data/BSS segment.

## Structures, unions and enums
A `struct` groups members, each with its own storage; the compiler may add padding for alignment. A `union` shares one storage area among all members; its size is that of the largest member. `enum` defines named integer constants. `typedef` creates type aliases.

## Function pointers and call by value
C passes all arguments by value; to modify a caller's variable, pass its address. Function pointers allow callbacks: `int (*cmp)(const void *, const void *)` is used by `qsort`.

## Common errors
Segmentation fault: invalid memory access (NULL or dangling pointer, out-of-bounds index, stack overflow). Undefined behaviour: uninitialised variables, signed overflow, modifying a string literal, use-after-free. Off-by-one errors in loops and missing `'\0'` terminators are classic bugs.
