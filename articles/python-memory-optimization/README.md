# Python memory: generators, slots, arrays, shared text, views, caches, cycles and memory that stays

A small test for the article [Python memory optimization](https://jithendar.com/blog/python-memory-optimization).

It checks what the article says about Python, on 100,000 made-up weather readings:

- a loop over a file needs a fraction of what `readlines()` needs, and blocks of a fixed size cut lines in two
- a chain of generators needs less than a hundredth of the same steps with lists, and gives the same answer
- a generator inside `sorted()` saves nothing, `heapq.nsmallest()` does
- a dict is larger than an object, and an object is larger than one with slots; a subclass without `__slots__` loses the saving
- `vars()` makes a normal object larger, and an object with slots refuses a weak reference
- an array holds floats in less than a third of a list's memory, and `array("f")` rounds them
- interning helps text that repeats and costs memory for text that doesn't
- a `memoryview` copies nothing, and a small one keeps the whole original alive
- `lru_cache` on a method keeps its objects alive, `cached_property` doesn't
- a weak link to the parent stops dropped trees from piling up
- with one row in 500 kept, most of the memory stays with the process

The comparisons are what is tested, not the article's own numbers: those come from a million rows on another machine.

It doesn't test:

- time, pandas, `gc.freeze()` after a fork, worker processes, or `buffersize` of `Executor.map()`
- a container with a memory limit
- Windows, macOS, PyPy or the free-threaded build

Run it with `python3 test.py`. It needs Python 3.11 or newer and nothing else. The last two checks need Linux.
