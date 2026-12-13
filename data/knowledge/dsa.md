# Data Structures and Algorithms (DSA) interview notes

## How DSA interviews are judged
Interviewers look for four things: understanding the problem (restate it, ask about input size and edge cases), choosing a suitable approach, analysing time and space complexity, and writing correct code. Always start with a brute-force idea, state its complexity, then improve it. Think aloud. Test your solution on a small example and on edge cases: empty input, one element, duplicates, negative numbers, very large input.

## Big-O complexity
Big-O describes how running time or memory grows as input size n grows, ignoring constants. Common classes from fastest to slowest: O(1) constant, O(log n) logarithmic (binary search), O(n) linear (one pass), O(n log n) (efficient sorting such as merge sort), O(n^2) quadratic (nested loops over the same array), O(2^n) exponential (all subsets), O(n!) factorial (all permutations). Space complexity counts extra memory, including the recursion stack. Amortised complexity averages the cost over many operations: appending to a dynamic array is O(1) amortised even though an occasional resize costs O(n).

## Arrays and strings
Arrays give O(1) index access but O(n) insertion or deletion in the middle. Key patterns:
- Two pointers: one pointer at each end moving inward (pair sum in a sorted array, valid palindrome, container with most water), or a slow and fast pointer moving the same way (remove duplicates in place).
- Sliding window: keep a window [left, right] and move right to grow and left to shrink while a condition holds. Used for longest substring without repeating characters and maximum sum subarray of size k. Usually O(n).
- Prefix sums: prefix[i] = sum of the first i elements, so any range sum is prefix[r+1] - prefix[l] in O(1).
- Kadane's algorithm finds the maximum subarray sum in O(n): keep the best sum ending at the current index, current = max(x, current + x).

## Hashing
A hash map stores key-value pairs with average O(1) insert, lookup and delete; worst case O(n) when many keys collide. Use it to count frequencies, detect duplicates, group anagrams (key = sorted word or letter counts) and solve two-sum in O(n): for each number x, check whether target - x was already seen. A hash set stores keys only.

## Linked lists
A singly linked list node holds a value and a pointer to the next node. Insertion and deletion at a known node are O(1); access by index is O(n). Patterns: a dummy head node simplifies edge cases; reverse a list iteratively with three pointers (prev, curr, next); detect a cycle with Floyd's slow and fast pointers (fast moves two steps, slow one; they meet if a cycle exists); find the middle with slow and fast pointers; remove the nth node from the end with two pointers spaced n apart.

## Stacks and queues
A stack is last-in-first-out (push, pop, peek in O(1)). Uses: matching brackets (valid parentheses), undo, evaluating expressions, depth-first search, and monotonic stacks for "next greater element" or daily temperatures in O(n). A queue is first-in-first-out; uses include breadth-first search and scheduling. A deque supports both ends and powers sliding-window maximum. A priority queue (binary heap) returns the smallest or largest element in O(log n) per operation; use it for top-k problems, merging k sorted lists and Dijkstra's algorithm.

## Trees
A binary tree node has up to two children. Traversals: preorder (node, left, right), inorder (left, node, right), postorder (left, right, node), and level order (breadth-first with a queue). A binary search tree (BST) keeps left subtree values smaller and right subtree values larger, so an inorder traversal is sorted; search, insert and delete are O(h) where h is the height, O(log n) when balanced and O(n) when skewed. Balanced trees (AVL, red-black) keep h = O(log n). To validate a BST, pass down a valid (low, high) range rather than only comparing a node with its children. Most tree problems are solved recursively: define what the function returns for a subtree and combine the left and right results (maximum depth = 1 + max(depth(left), depth(right))).

## Graphs
A graph has vertices and edges, directed or undirected, weighted or unweighted. Represent it with an adjacency list (memory O(V + E), best for sparse graphs) or an adjacency matrix (O(V^2)). Breadth-first search (BFS) explores level by level with a queue and finds shortest paths in unweighted graphs. Depth-first search (DFS) goes deep using recursion or a stack; use it for connected components, number of islands and cycle detection. Both run in O(V + E). Topological sort orders a directed acyclic graph so every edge goes from earlier to later (course schedule); use Kahn's algorithm with in-degrees or DFS. Dijkstra's algorithm finds shortest paths with non-negative weights using a priority queue in O((V + E) log V). Union-Find (disjoint set) with path compression and union by rank answers "are these connected?" almost in O(1).

## Sorting and searching
Merge sort is O(n log n) in all cases, stable, and needs O(n) extra space. Quick sort is O(n log n) on average and O(n^2) in the worst case, in place, and not stable. Heap sort is O(n log n) and in place. Counting sort is O(n + k) for small integer ranges. Binary search finds a target in a sorted array in O(log n): keep low and high, check mid = low + (high - low) / 2, and discard half each step. It also works on "answer spaces", for example the minimum capacity that satisfies a condition, and on rotated sorted arrays by checking which half is sorted.

## Recursion and backtracking
A recursive function needs a base case and a step that moves toward it. Backtracking builds a solution step by step and undoes a choice when it cannot lead to a valid answer. It generates subsets (2^n), permutations (n!) and combinations (combination sum, N-Queens). Prune early to avoid useless branches.

## Recursion trees and analysing recursive algorithms
A recursion tree is a picture of every call a recursive function makes. The root is the original call, its children are the recursive calls it makes, and each node is labelled with the work done in that call outside the recursive calls. To find the time complexity: add the work on each level, then add up all levels. The depth of the tree is how many steps it takes to reach the base case, and the space complexity is the maximum depth, because that is how deep the call stack grows.
Examples:
- Factorial, T(n) = T(n-1) + O(1): a chain of n nodes, so O(n) time and O(n) stack space.
- Binary search, T(n) = T(n/2) + O(1): one child per node and log2(n) levels, so O(log n).
- Merge sort, T(n) = 2T(n/2) + O(n): every level does O(n) total merge work and there are log2(n) levels, so O(n log n).
- Naive Fibonacci, T(n) = T(n-1) + T(n-2) + O(1): two children per node and depth about n, so about 2^n calls, O(2^n) (more precisely about 1.6^n). The same subproblems repeat, for example fib(n-2) is computed in two branches.
- Subsets by include/exclude: a binary tree of depth n with 2^n leaves. Permutations: n branches at the first level, n-1 at the next, so n! leaves.
Memoization caches the result of each distinct subproblem, so repeated nodes disappear: naive Fibonacci becomes n distinct calls, O(n). This is how recursion trees lead to dynamic programming.
The master theorem gives the answer for T(n) = aT(n/b) + O(n^d) directly: if d > log_b(a) the cost is O(n^d); if d = log_b(a) it is O(n^d log n); if d < log_b(a) it is O(n^(log_b a)). Merge sort has a = 2, b = 2, d = 1, so O(n log n).
Common mistakes: forgetting the base case (infinite recursion and stack overflow), counting only one branch of a branching recursion, and ignoring the call-stack space. Python has a default recursion limit of about 1000 calls and does not optimise tail recursion, so very deep recursion should be rewritten with a loop or an explicit stack.

## Dynamic programming (DP)
Use DP when a problem has overlapping subproblems and optimal substructure. Steps: define the state (what dp[i] means), write the recurrence, set base cases, choose the order of computation, and return the answer. Top-down memoisation adds a cache to recursion; bottom-up tabulation fills a table iteratively and often allows space optimisation. Classic problems: climbing stairs (dp[i] = dp[i-1] + dp[i-2]), house robber (dp[i] = max(dp[i-1], dp[i-2] + nums[i])), coin change (minimum coins, dp[a] = min(dp[a - c] + 1)), longest increasing subsequence (O(n^2) DP or O(n log n) with binary search), longest common subsequence (2D table over two strings), and 0/1 knapsack.

## Greedy algorithms
A greedy algorithm picks the locally best choice at each step. It works only when that choice is provably safe, for example interval scheduling by earliest end time, merging intervals after sorting by start, or jump game. If you cannot argue why the greedy choice is safe, consider DP.

## Communicating your solution
Explain the idea in one sentence before coding, name the data structures you will use, give the complexity, and mention trade-offs (for example, a hash map uses extra memory to save time). If stuck, solve a smaller example by hand and look for a pattern.
