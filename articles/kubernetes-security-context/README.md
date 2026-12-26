# check-settings.sh output and capability decoding match the article

Compares the commands and code of one article with what it says about them:

- For the hardened manifest's kernel values the script prints the output shown in the article
- For a default busybox container's kernel values the script prints the output shown in the article
- CapEff 00000000a80425fb decodes to the 14 default capabilities named in the article
- Adding NET_ADMIN changes the mask to 00000000a80435fb and the script shows NET_ADMIN
- In the trap-2 case, CapEff 0 with CapBnd 0x400 shows none in use and NET_BIND_SERVICE as the limit
- A user namespace with a non-zero uid_map is reported as own, with the node uid
- The script reports not writable but not read-only when touch fails with a permission error
- The script removes the test file it creates when the root filesystem is writable
- The output columns are aligned as in the article

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
