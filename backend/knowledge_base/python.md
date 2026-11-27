# Python Reference Notes

## Data types and mutability
Python's built-in types are either mutable or immutable. Immutable: int, float, bool, str, tuple, frozenset, bytes. Mutable: list, dict, set, bytearray. Immutable objects cannot be changed after creation; "modifying" a string creates a new object. Only hashable (normally immutable) objects can be dictionary keys or set members. A tuple containing a list is not hashable.

## Lists, tuples, sets and dictionaries
A list is an ordered, mutable, dynamic array: indexing is O(1), append is amortised O(1), insert/delete at the front is O(n), and `x in list` is O(n). A tuple is an ordered immutable sequence, slightly faster and usable as a dict key. A set is an unordered collection of unique hashable items backed by a hash table: add, remove and membership tests are O(1) on average. A dict maps keys to values with O(1) average lookup; since Python 3.7 dicts preserve insertion order.

## List comprehensions and generators
A list comprehension builds a list in one expression: `squares = [x * x for x in range(10) if x % 2 == 0]`. Dict and set comprehensions use `{k: v for ...}` and `{x for ...}`. A generator expression `(x * x for x in data)` is lazy: it yields one item at a time and uses O(1) memory. A generator function uses `yield`; calling it returns an iterator that resumes after each `yield`. Generators are ideal for large files and streams.

## Functions, *args and **kwargs
Functions are first-class objects. `*args` collects extra positional arguments into a tuple, `**kwargs` collects extra keyword arguments into a dict. Default argument values are evaluated once, at definition time, so never use a mutable default like `def f(items=[])`; use `items=None` and create the list inside. Lambda creates a small anonymous function: `sorted(users, key=lambda u: u.age)`.

## Decorators
A decorator is a function that takes a function and returns a new function, used to add behaviour such as logging, timing, caching or access checks without changing the original code. `@functools.wraps(func)` preserves the wrapped function's name and docstring. `functools.lru_cache` is a built-in memoisation decorator.

```python
import functools, time

def timed(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        print(f"{func.__name__} took {time.perf_counter() - start:.4f}s")
        return result
    return wrapper
```

## Object-oriented programming in Python
Classes are defined with `class`. `__init__` initialises a new instance; `self` is the instance. Python supports multiple inheritance and resolves methods using the MRO (method resolution order, C3 linearisation); `super()` follows the MRO. Dunder methods customise behaviour: `__str__`, `__repr__`, `__eq__`, `__len__`, `__iter__`. `@property` exposes a method as an attribute. `@classmethod` receives the class (`cls`), `@staticmethod` receives neither. Dataclasses (`@dataclass`) generate `__init__`, `__repr__` and `__eq__` automatically.

## Exceptions
Use `try / except / else / finally`. Catch specific exceptions (`except ValueError`) rather than a bare `except`. `else` runs when no exception occurred; `finally` always runs. Raise with `raise ValueError("message")` and chain with `raise NewError() from exc`. Custom exceptions subclass `Exception`. Context managers (`with open(path) as f:`) guarantee cleanup via `__enter__` / `__exit__`.

## The GIL, threading and multiprocessing
CPython's Global Interpreter Lock (GIL) lets only one thread execute Python bytecode at a time. Threads therefore help for I/O-bound work (network, disk) but not CPU-bound work. For CPU-bound parallelism use `multiprocessing` or `concurrent.futures.ProcessPoolExecutor`. `asyncio` provides single-threaded cooperative concurrency with `async def` and `await`, efficient for many simultaneous I/O operations.

## Shallow vs deep copy
Assignment never copies; both names refer to the same object. `copy.copy()` or `list(x)` makes a shallow copy: a new outer container that still references the same inner objects. `copy.deepcopy()` recursively copies nested objects.

## Common pitfalls
- Using `is` to compare values: `is` checks identity, `==` checks equality.
- Modifying a list while iterating over it.
- Late binding in closures: lambdas created in a loop capture the variable, not its value.
- Integer division: `/` always returns float, `//` floors.
- `KeyError` on missing dict keys: use `dict.get(key, default)` or `collections.defaultdict`.

## Useful standard library modules
`collections` (Counter, defaultdict, deque, namedtuple), `itertools` (chain, combinations, permutations, groupby), `functools` (lru_cache, partial, reduce), `heapq` (min-heap priority queue), `bisect` (binary search on sorted lists), `pathlib` (file paths), `json`, `re` (regular expressions), `datetime`, `logging`, `unittest` and `pytest` for testing.
