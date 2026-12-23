# A full Linux disk

Makes files of known size and number, and checks what `df`, `df -i`, `du`, `du --inodes` and `lsof +L1` show about them,
with a deleted file that a process still holds open. It uses about 270 MB and never fills the disk: a filesystem that
really runs out of blocks or inodes needs root, so that is **not** tested.

Run it with `python3 test.py`. It takes a few seconds.
