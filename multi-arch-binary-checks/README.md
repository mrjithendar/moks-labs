# Multi-arch checks without a container

Three checks from the article that work on files: the machine type in the ELF header, the `jq` filter that lists an image's
platforms, and the search for a fixed architecture in a Dockerfile. The binaries are an amd64 and an arm64 build of one
small Go program; the image index and the Dockerfile are made up.

**Not** tested: BuildKit, buildx, `docker run --platform`, QEMU and any real image, because the lab runs no containers. A
passed run doesn't show that an arm64 image works.

Run it with `python3 test.py`. It needs Go, `jq`, `od`, `grep` and `bash`, and takes under a minute.
