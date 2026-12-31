# Python decorators: the article's examples, and what order, caching and async functions do to them

**19 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Python decorators explained, with the ones I use every day](https://jithendar.com/blog/python-decorators-explained) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/97d317d55f55/articles/python-decorators-explained) |
| Finished | 2026-12-30 07:13:55 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 2.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
ok examples.md has the seven examples 
ok first_decorator.py prints the output in the article 
ok keep_the_name.py prints the output in the article 
ok count_every_call.py prints the output in the article 
ok order_matters.py prints the output in the article 
ok one_decorator.py prints the output in the article 
ok cached_settings.py prints the output in the article 
ok timed_async.py prints the output in the article 
ok the decorator runs at the def, before any call 
ok after two calls the decorator ran once and the wrapper twice 
ok guard on top: the client's list holds the function without the check 
ok guard on top: the function's own name is refused, so a direct call hides the mistake 
ok a decorator with arguments, used without brackets, takes the function as its argument 
ok every caller gets the same cached object 
ok lru_cache keeps 128 results by default, cache has no limit 
ok a list as an argument raises a TypeError 
ok a cached async function works once and then fails 
ok a with block inside an async function measures the wait 
ok before Python 3.15: the timer as a decorator on an async function measures nothing 
all checks passed
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
