# Python vs TypeScript side-by-side examples: stated outputs and runtime-behaviour claims

**56 checks passed** in run 2.

| | |
| --- | --- |
| Article | [Python and TypeScript Side by Side: Type Systems, Runtime Traps and Real Code From My Projects](https://jithendar.com/blog/python-vs-typescript) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/b57e0905642e/articles/python-vs-typescript) |
| Finished | 2026-12-26 05:13:33 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 5.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
node v26.15.0
ok     [python] orders: paid orders and total: output matches the article
ok     [typescript via node] orders: paid orders and total: output matches the article
ok     [python] lists and arrays: output matches the article
ok     [typescript via node] lists and arrays: output matches the article
ok     [python] tuples: immutable in Python, readonly erased in TypeScript: output matches the article
ok     [typescript via node] tuples: immutable in Python, readonly erased in TypeScript: output matches the article
ok     [python] dicts, objects and Map: output matches the article
ok     [typescript via node] dicts, objects and Map: output matches the article
ok     [python] collection transformations: output matches the article
ok     [typescript via node] collection transformations: output matches the article
ok     [python] functions and return values (no return gives None / undefined): output matches the article
ok     [typescript via node] functions and return values (no return gives None / undefined): output matches the article
ok     [python] keyword arguments vs options object: output matches the article
ok     [typescript via node] keyword arguments vs options object: output matches the article
ok     [python] destructuring and unpacking: output matches the article
ok     [typescript via node] destructuring and unpacking: output matches the article
ok     [python] classes: output matches the article
ok     [typescript via node] classes: output matches the article
ok     [python] error handling: output matches the article
ok     [typescript via node] error handling: output matches the article
ok     [python] async and await (time shortened not needed): output matches the article
ok     [typescript via node] async and await (time shortened not needed): output matches the article
ok     [python] annotations are not enforced: add('2','3'): output matches the article
ok     [typescript via node] annotations are not enforced: add('2','3'): output matches the article
ok     [python] Any versus any: output matches the article
ok     [typescript via node] Any versus any: output matches the article
ok     [python] dataclass vs class: output matches the article
ok     [typescript via node] dataclass vs class: output matches the article
ok     [python] truthiness: output matches the article
ok     [typescript via node] truthiness: output matches the article
ok     [python] equality and identity: output matches the article
ok     [typescript via node] equality and identity: output matches the article
ok     [python] shallow copies: output matches the article
ok     [typescript via node] shallow copies: output matches the article
ok     [python] mutable default arguments: output matches the article
ok     [typescript via node] mutable default arguments: output matches the article
ok     [python] missing keys and properties: output matches the article
ok     [typescript via node] missing keys and properties: output matches the article
ok     [python] integer division and precision: output matches the article
ok     [typescript via node] integer division and precision: output matches the article
ok     [python] int vs number and BigInt: output matches the article
ok     [typescript via node] int vs number and BigInt: output matches the article
ok     [python] exceptions and rejected promises: output matches the article
ok     [typescript via node] exceptions and rejected promises: output matches the article
ok     [python] JSON limitations: output matches the article
ok     [typescript via node] JSON limitations: output matches the article
ok     [js] prose claims (sort as text, 'in' inherited, UTF-16 length 2, 5>3>1 false, [-1] undefined, Set identity, Number('') 0, NaN, ==, Math.max() -Infinity, 5n/2n, hasOwn)
ok     [py] len of an emoji is 1
ok     [py] list in a set raises TypeError: unhashable type: 'list'
ok     [py] max([]) raises ValueError
ok     [py] printing map shows <map object at 0x...>
ok     [py] a map read twice gives nothing the second time
ok     [py] tuples are hashable and compare by value
ok     [py] unpacking wrong count raises ValueError
ok     [py] misspelled keyword raises TypeError 'unexpected keyword argument'
ok     [py] numbers sort numerically
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
