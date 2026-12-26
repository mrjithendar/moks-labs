# Python vs TypeScript side-by-side examples: stated outputs and runtime-behaviour claims

Compares the commands and code of one article with what it says about them:

- The paired Python and TypeScript examples print the output given in their Output comments
- add("2","3") runs and returns 23 in both languages despite the annotations
- A readonly TypeScript tuple can be changed at runtime, while a Python tuple raises TypeError
- Empty lists and objects are false in Python but true in JavaScript
- Python mutable default arguments are shared between calls, JavaScript defaults are not
- Python int is unlimited, while the JavaScript number loses precision after 2**53
- JSON handling differs for NaN, big integers, Map and dates
- Small claims: unsorted [10,9,1].sort() gives [1,10,9], "toString" in {} is true, 5 > 3 > 1 is false, "😀".length is 2 and len is 1, unhashable list in a set, max([]) raises

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
