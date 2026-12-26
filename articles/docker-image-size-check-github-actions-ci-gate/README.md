# Docker image size gate: +15% comparison logic, exit codes and quoted numbers

Compares the commands and code of one article with what it says about them:

- The measurement lines give the uncompressed size from docker image inspect .Size and the compressed size as the byte count of docker save piped through gzip
- 15% on top of the seo-agent baseline gives 2,278,774,724 bytes unpacked and 553,078,685 bytes compressed
- The baseline converts to 1,889.7 MiB and 458.7 MiB, and the LanceDB, runner-change and factor-of-four figures are consistent
- The gate fails above the limit, passes at the limit, and passes a smaller image with a negative change
- Either the uncompressed or the compressed size alone can fail the gate
- A baseline of 1 byte gives a huge positive change and exit 1, and a baseline equal to the sizes gives exit 0
- A null baseline skips the gate and prints none recorded
- MAX_GROWTH overrides the default 0.15
- The table goes to GITHUB_STEP_SUMMARY when set, otherwise to stdout
- The script needs Bash and does not work under dash

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
