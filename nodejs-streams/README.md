# Node.js streams

Measures the peak memory of four ways to compress a 100 MB file, each in a process of its own and three times: all in
memory, `data` handlers that ignore `write()`, `pipe()` and `pipeline()`. The destination is slower than the disk, and
the compression level is 0, so every variant writes the same amount. Then it checks backpressure and cancelling.

The numbers belong to the machine they were measured on. Run it with `node test.mjs`. It takes about half a minute.
