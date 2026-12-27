# TypeScript tutorial: runtime results of the article's JS and TS snippets

Compares the commands and code of one article with what it says about them:

- The untyped JavaScript readingTime with the wordz typo returns "NaN min read" instead of failing
- readingTime(1800) gives "9 min read" and readingTime(1800, 300) gives "6 min read", and the string "1800" still works at runtime through conversion
- The JSON.parse(...) as Post example prints undefined and then throws TypeError: Cannot read properties of undefined (reading 'toUpperCase')
- tagSlug turns "Argo CD" into "argo-cd" and tagSlug(42) throws a TypeError at runtime
- readonly is compile-time only: reassigning a readonly field at runtime works
- With any, data.tilte.toUpperCase() crashes at runtime while data.title works
- The answers' safeJsonTitle, lastOr, formatTags and firstOr behave as described
- optional chaining with ?? gives "no tags" for an empty array
- the str helper and the client-key regex behave as described

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
