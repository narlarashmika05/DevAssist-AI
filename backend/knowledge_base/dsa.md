# Data Structures and Algorithms Reference Notes

## Big-O notation
Big-O describes how running time or memory grows with input size n, ignoring constants. Common classes from fastest to slowest: O(1) constant, O(log n) logarithmic (binary search), O(n) linear, O(n log n) (efficient sorting), O(n^2) quadratic (nested loops), O(2^n) exponential (naive subsets), O(n!) factorial (permutations). Big-Omega is a lower bound, Big-Theta a tight bound.

## Arrays and strings
Arrays give O(1) index access; insertion or deletion in the middle is O(n). Key techniques: two pointers (pair sum in a sorted array, reversing), sliding window (longest substring without repeating characters, maximum sum subarray of size k), prefix sums (range sum queries in O(1) after O(n) preprocessing) and Kadane's algorithm for maximum subarray sum in O(n).

## Linked lists
A singly linked list stores nodes with a value and a next pointer: O(1) insertion at the head, O(n) search. Classic problems: reverse a list (iteratively with prev/curr/next), detect a cycle with Floyd's tortoise and hare (slow moves 1, fast moves 2; they meet if there is a cycle), find the middle node, merge two sorted lists.

## Stacks and queues
A stack is LIFO (push/pop O(1)): used for function calls, undo, balanced parentheses, expression evaluation and monotonic-stack problems such as next greater element. A queue is FIFO: used in BFS, scheduling and buffering. A deque supports both ends; a monotonic deque solves sliding window maximum in O(n).

## Hashing
Hash tables map keys to buckets with a hash function for O(1) average insert/lookup/delete (O(n) worst case with many collisions). Collisions are resolved by chaining or open addressing. Typical uses: frequency counts, two-sum, detecting duplicates, grouping anagrams.

## Trees
A binary tree node has at most two children. Traversals: inorder (left, root, right; gives sorted order in a BST), preorder (root, left, right), postorder (left, right, root) and level order (BFS with a queue). A binary search tree keeps left < root < right, giving O(log n) operations when balanced and O(n) when skewed. Self-balancing trees (AVL, red-black) guarantee O(log n). Height of a balanced tree with n nodes is O(log n).

## Heaps and priority queues
A binary heap is a complete binary tree stored in an array where each parent is <= its children (min-heap). Insert and extract-min are O(log n), peek is O(1), building a heap is O(n). Uses: top-k elements, merging k sorted lists, Dijkstra's algorithm, scheduling.

## Graphs
Represent graphs with an adjacency list (O(V + E) space) or matrix (O(V^2)). BFS explores level by level with a queue and finds shortest paths in unweighted graphs. DFS goes deep using recursion or a stack; used for connected components, cycle detection and topological sort. Both run in O(V + E). Dijkstra finds shortest paths with non-negative weights in O((V + E) log V) with a heap; Bellman-Ford handles negative weights in O(VE). Kruskal (with union-find) and Prim build minimum spanning trees. Topological sort (Kahn's algorithm) orders a DAG.

## Sorting algorithms
Bubble, selection and insertion sort are O(n^2); insertion sort is fast on nearly sorted data. Merge sort is O(n log n) in all cases, stable, and needs O(n) extra space. Quick sort is O(n log n) on average, O(n^2) in the worst case (bad pivots), in place. Heap sort is O(n log n) and in place but not stable. Counting and radix sort run in linear time for bounded integer keys.

## Binary search
Binary search finds a target in a sorted array in O(log n) by halving the search range. Use `mid = low + (high - low) // 2` to avoid overflow. It also applies to "binary search on the answer" for monotonic conditions (minimum capacity, square root).

```python
def binary_search(arr, target):
    lo, hi = 0, len(arr) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if arr[mid] == target:
            return mid
        if arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
```

## Recursion and backtracking
A recursive function needs a base case and progress toward it. Recursion depth costs stack space. Backtracking builds candidates step by step and abandons a path as soon as it cannot lead to a valid solution: subsets, permutations, N-Queens, Sudoku.

## Dynamic programming
Dynamic programming solves problems with overlapping subproblems and optimal substructure by storing sub-results. Top-down memoisation caches recursive calls; bottom-up tabulation fills a table iteratively. Classic problems: Fibonacci, climbing stairs, 0/1 knapsack, longest common subsequence, longest increasing subsequence, coin change, edit distance.

## Greedy algorithms
A greedy algorithm takes the locally best choice at each step. It is correct only when the problem has the greedy-choice property: activity selection, Huffman coding, fractional knapsack, minimum spanning trees.
