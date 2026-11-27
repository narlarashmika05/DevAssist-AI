# Java Reference Notes

## JDK, JRE and JVM
The JVM (Java Virtual Machine) executes bytecode and provides garbage collection and JIT compilation. The JRE is the JVM plus the standard class libraries needed to run programs. The JDK is the JRE plus development tools such as the `javac` compiler, `jar` and `jdb`. Java source compiles to platform-independent `.class` bytecode: "write once, run anywhere".

## Primitive types and wrapper classes
Java has eight primitives: byte, short, int, long, float, double, char, boolean. Each has a wrapper class (Integer, Double, ...). Autoboxing converts between them automatically. Compare wrapper objects with `.equals()`, not `==`, because `==` compares references (Integer caches only -128..127).

## String, StringBuilder and StringBuffer
`String` is immutable; every concatenation in a loop creates a new object. `StringBuilder` is mutable and fast but not thread-safe; `StringBuffer` is synchronised (thread-safe) and slower. String literals are stored in the string pool; `new String("a")` creates a separate heap object.

## Object-oriented principles
Encapsulation: private fields with getters/setters. Inheritance: `class Dog extends Animal` (single inheritance of classes). Polymorphism: compile-time (method overloading) and runtime (method overriding, dynamic dispatch). Abstraction: abstract classes and interfaces. A class can implement multiple interfaces. Since Java 8 interfaces may have `default` and `static` methods.

## Abstract class vs interface
An abstract class can have state (fields), constructors and both abstract and concrete methods; a class extends only one. An interface defines a contract; fields are implicitly `public static final`; a class can implement many. Use an abstract class for a shared base with common state, an interface for a capability ("Comparable", "Runnable").

## equals() and hashCode()
If two objects are equal according to `equals()`, they must return the same `hashCode()`. Always override both together, otherwise HashMap and HashSet behave incorrectly (duplicates or failed lookups).

## Collections framework
`List` (ArrayList: dynamic array, O(1) random access; LinkedList: O(1) insert/remove at ends), `Set` (HashSet: O(1) average; LinkedHashSet: insertion order; TreeSet: sorted, O(log n)), `Map` (HashMap: O(1) average, allows one null key; LinkedHashMap; TreeMap: sorted keys, red-black tree), `Queue`/`Deque` (ArrayDeque, PriorityQueue as a binary heap). HashMap uses buckets; since Java 8 a bucket with many collisions turns into a balanced tree.

## Exceptions
Checked exceptions (IOException, SQLException) must be declared or caught; unchecked exceptions extend RuntimeException (NullPointerException, ArrayIndexOutOfBoundsException, IllegalArgumentException). Errors (OutOfMemoryError, StackOverflowError) should not normally be caught. try-with-resources closes `AutoCloseable` resources automatically.

## Multithreading
Create threads by extending `Thread` or implementing `Runnable`/`Callable`; prefer `ExecutorService` thread pools. `synchronized` provides mutual exclusion and visibility; `volatile` guarantees visibility but not atomicity. Use `java.util.concurrent` classes: ConcurrentHashMap, AtomicInteger, CountDownLatch, ReentrantLock, CompletableFuture. Deadlock happens when threads wait on each other's locks in a cycle; avoid it with a consistent lock order.

## Memory and garbage collection
Objects live on the heap, local variables and call frames on the stack. The garbage collector frees objects that are no longer reachable from GC roots. The heap is divided into young generation (Eden, survivor spaces) and old generation. `StackOverflowError` usually means unbounded recursion.

## Java 8+ features
Lambdas `(a, b) -> a + b`, functional interfaces, method references `String::length`, Streams (`list.stream().filter(...).map(...).collect(Collectors.toList())`), `Optional` to avoid null checks, and the `java.time` API. Later versions add `var` (10), records (16), sealed classes (17), pattern matching for switch (21) and virtual threads (21).

## Example: main method
```java
public class Main {
    public static void main(String[] args) {
        System.out.println("Hello, Java");
    }
}
```
