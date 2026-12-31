# Multi-arch images: the ELF, platform list and Dockerfile checks, without a container

**12 checks passed** in run 6.

| | |
| --- | --- |
| Article | [Test a multi-arch container image locally before you push](https://jithendar.com/blog/testing-a-multi-arch-container-image-locally-before-you-push-buildkit-qemu-and) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/4f6e3e15add3/multi-arch-binary-checks) |
| Finished | 2026-12-30 16:41:20 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 35.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
go version go1.27.5 linux/amd64, on x86_64

The ELF header
        od -An -tx1 -j18 -N2 probe-amd64: 3e 00
        od -An -tx1 -j18 -N2 probe-arm64: b7 00
ok      article  the two bytes at offset 18 differ between the builds: 3e 00 for amd64, b7 00 for arm64
ok      article  /bin/ls of this machine has the bytes of this machine
ok      article  a file named amd64 that holds an arm64 binary: the bytes tell the truth

Starting them
ok      article  the amd64 build starts here
ok      article  the arm64 build starts too: this machine's kernel has an emulator registered for it

The platforms of a base image, from a made-up index
ok      article  the jq filter lists linux/amd64 linux/arm64 and leaves the two attestations out
ok      article  an index of two entries with one real platform shows as linux/amd64 alone; a count would say 2
ok      open     an image without an index gives an empty line, not an error: empty means one platform, unknown which
ok      open     the filter drops the variant: arm/v6 and arm/v7 both show as linux/arm

The search for a fixed architecture
ok      article  the grep finds amd64 and x86_64, in any case
ok      open     it misses names like linux-x64, which Node.js uses, and 64bit: add x64|64bit
ok      open     with those two added it finds all four downloads, and still not TARGETARCH

Every check matches
Not tested: BuildKit, buildx, docker run --platform, QEMU, and any real image.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
