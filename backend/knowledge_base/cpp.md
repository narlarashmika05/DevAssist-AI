# C++ Reference Notes

## C++ vs C
C++ adds classes, references, function and operator overloading, templates, exceptions, namespaces, the Standard Template Library (STL) and RAII. Most C code compiles as C++, but C++ is stricter about types (for example `void *` does not implicitly convert).

## References vs pointers
A reference is an alias for an existing object: it must be initialised, cannot be null and cannot be reseated. A pointer can be null, can be reassigned and supports arithmetic. Pass large objects by `const T&` to avoid copying.

## Classes, constructors and destructors
Constructors initialise objects; prefer member initialiser lists. The destructor runs automatically when an object goes out of scope. The Rule of Three: if a class needs a custom destructor, copy constructor or copy assignment operator, it probably needs all three. The Rule of Five adds the move constructor and move assignment. The Rule of Zero: prefer members that manage themselves (std::string, std::vector, smart pointers) so no custom special members are needed.

## RAII and smart pointers
RAII (Resource Acquisition Is Initialisation) ties a resource's lifetime to an object's lifetime, so the destructor releases it even when exceptions are thrown. Smart pointers: `std::unique_ptr` (sole ownership, movable not copyable), `std::shared_ptr` (reference-counted shared ownership), `std::weak_ptr` (non-owning, breaks shared_ptr cycles). Create them with `std::make_unique` and `std::make_shared` instead of raw `new`.

## Inheritance and virtual functions
Runtime polymorphism uses `virtual` functions and a vtable. A base class with virtual functions must have a virtual destructor, otherwise deleting a derived object through a base pointer is undefined behaviour. A pure virtual function (`virtual void draw() = 0;`) makes a class abstract. Use `override` to let the compiler check overriding.

## Templates
Templates enable generic programming: `template <typename T> T maxOf(T a, T b)`. They are instantiated at compile time for each type used. The STL is built from templates.

## STL containers and complexity
`vector` (dynamic array, O(1) random access, amortised O(1) push_back), `deque`, `list` (doubly linked list), `set`/`map` (balanced red-black trees, O(log n), sorted), `unordered_set`/`unordered_map` (hash tables, O(1) average), `stack`, `queue`, `priority_queue` (max-heap by default; use `greater<int>` for a min-heap). Algorithms in `<algorithm>`: sort (O(n log n)), binary_search, lower_bound, upper_bound, reverse, unique, next_permutation.

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    vector<int> v = {5, 1, 4, 2};
    sort(v.begin(), v.end());
    unordered_map<string, int> freq;
    freq["apple"]++;
    priority_queue<int, vector<int>, greater<int>> minHeap(v.begin(), v.end());
    cout << minHeap.top() << "\n";   // 1
}
```

## Move semantics
An rvalue reference `T&&` binds to temporaries. Move constructors steal resources from objects about to be destroyed instead of copying them, which makes returning large containers cheap. `std::move` casts to an rvalue to request a move.

## Iterator invalidation
Inserting into a vector may reallocate and invalidate all iterators and references. Erasing from a vector invalidates iterators from the erased position onward. Use the iterator returned by `erase` while erasing inside a loop.

## Common errors
Undefined behaviour from out-of-range `operator[]` (use `.at()` for checked access), dangling references to locals, memory leaks with raw `new`, slicing when copying a derived object into a base object by value, and integer overflow in `int` (use `long long`).
