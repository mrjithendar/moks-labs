# Python memory: generators, slots, arrays, shared text, views, caches, cycles and memory that stays

**22 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Python memory optimization: 12 patterns, measured before and after](https://jithendar.com/blog/python-memory-optimization) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/4f6e3e15add3/articles/python-memory-optimization) |
| Finished | 2026-12-30 14:27:23 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 6.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3 | 100,000 rows, MB = 1,000,000 bytes
ok readlines() and a loop over the file give the same sum | 901650.3
ok the loop needs less than a tenth of the memory | 6.97 MB, 0.02 MB
ok blocks of a fixed size cut lines in two | 20 of 21 blocks
ok lists and generators count the same frosty readings | 9724
ok the generators need less than a hundredth of the memory | 45.00 MB, 0.02 MB
ok sorted() and heapq.nsmallest() find the same ten 
ok a generator inside sorted() saves nothing, a heap does | 15.21 MB, 0.03 MB
bytes for one record: {'dict': 184, 'Open': 88, 'Fixed': 56, 'Forgot': 88, 'Remembered': 56, 'after vars()': 152}
ok a dict is larger than an object, and an object is larger than one with slots 
ok a subclass without __slots__ loses the saving, one with an empty __slots__ keeps it 
ok asking an object for vars() makes it larger 
ok an object with slots refuses a weak reference 
ok an array of floats needs less than a third of a list | 3.20 MB, 0.82 MB
ok array("f") rounds: 21.37 does not come back | 21.3700008392334
ok interning repeated text saves most of it | 5.60 MB, 0.81 MB
ok interning unique text costs memory | 6.19 MB, 10.03 MB
ok slices of a memoryview copy nothing | 20.04 MB, 0.19 MB
ok a small view keeps the whole original alive, a copy does not | 20.00 MB, 0.02 MB
ok lru_cache on a method keeps the object alive 
ok cached_property does not 
ok dropped trees with a weak link to the parent never pile up | 39.87 MB, 0.50 MB
ok with 1 row in 500 kept, most of the memory stays with the process | 89.62 MB, 87.22 MB
ok with no row kept, it goes back | 3.31 MB
everything as the article says
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
