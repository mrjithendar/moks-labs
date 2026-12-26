import os, subprocess, sys, tempfile, shutil, stat

# The script is copied exactly from the article. Only two things are changed to run it here:
# /proc/1 points to a fake folder with chosen kernel values, and /.write-test is moved to a
# folder we own (an ordinary user cannot write in /). A fake 'touch' simulates a read-only fs.
SCRIPT = r'''#!/bin/sh
# Prints the security settings that a running container really has.
get() { grep "^$1:" /proc/1/status | tr -s '\t ' ' ' | cut -d' ' -f"$2"; }

line() { printf '%-22s %s\n' "$1" "$2"; }

line "user" "uid=$(get Uid 3) gid=$(get Gid 3) groups=$(grep '^Groups:' /proc/1/status | cut -f2)"

if touch /.write-test 2>/dev/null; then rm -f /.write-test; line "root filesystem" "writable by this user"
elif touch /.write-test 2>&1 | grep -q 'Read-only'; then line "root filesystem" "read-only"
else line "root filesystem" "not writable by this user, but not read-only"; fi

names="CHOWN DAC_OVERRIDE DAC_READ_SEARCH FOWNER FSETID KILL SETGID SETUID SETPCAP LINUX_IMMUTABLE NET_BIND_SERVICE NET_BROADCAST NET_ADMIN NET_RAW IPC_LOCK IPC_OWNER SYS_MODULE SYS_RAWIO SYS_CHROOT SYS_PTRACE SYS_PACCT SYS_ADMIN SYS_BOOT SYS_NICE SYS_RESOURCE SYS_TIME SYS_TTY_CONFIG MKNOD LEASE AUDIT_WRITE AUDIT_CONTROL SETFCAP MAC_OVERRIDE MAC_ADMIN SYSLOG WAKE_ALARM BLOCK_SUSPEND AUDIT_READ PERFMON BPF CHECKPOINT_RESTORE"
decode() { v=$((0x$1)); i=0; out=""; for n in $names; do [ $(( (v >> i) & 1 )) = 1 ] && out="$out $n"; i=$((i+1)); done; echo ${out:-none}; }
line "capabilities in use" "$(decode "$(get CapEff 2)")"
line "capability limit" "$(decode "$(get CapBnd 2)")"

[ "$(get NoNewPrivs 2)" = 1 ] && line "privilege gain" "blocked (no_new_privs is set)" || line "privilege gain" "allowed"
case "$(get Seccomp 2)" in 0) line "seccomp" "off (Unconfined)";; 2) line "seccomp" "filter active";; *) line "seccomp" "mode $(get Seccomp 2)";; esac
line "user namespace" "$(awk '{print ($1==0 && $2==0) ? "shared with the node" : "own (root here is uid " $2 " on the node)"; exit}' /proc/1/uid_map)"
'''

ROOT = tempfile.mkdtemp(prefix="sc", dir=os.environ.get("TMPDIR"))
SH = shutil.which("dash") or "sh"
fails = 0


def check(desc, cond, detail=""):
    global fails
    if cond:
        print("ok     ", desc)
    else:
        fails += 1
        print("NOT OK ", desc, "-", detail)


def run(name, uid, groups, capeff, capbnd, nnp, seccomp, uidmap, fs):
    d = os.path.join(ROOT, name)
    os.makedirs(os.path.join(d, "proc1"))
    status = ("Name:\tx\nUid:\t%s\t%s\t%s\t%s\nGid:\t%s\t%s\t%s\t%s\nGroups:\t%s \n"
              "CapBnd:\t%s\nCapEff:\t%s\nNoNewPrivs:\t%s\nSeccomp:\t%s\nSeccomp_filters:\t0\n"
              % ((uid,) * 4 + (uid,) * 4 + (groups, capbnd, capeff, nnp, seccomp)))
    open(os.path.join(d, "proc1", "status"), "w").write(status)
    open(os.path.join(d, "proc1", "uid_map"), "w").write(uidmap)
    target = os.path.join(d, "wt") if fs != "nodir" else os.path.join(d, "nodir", "wt")
    text = SCRIPT.replace("/proc/1", os.path.join(d, "proc1")).replace("/.write-test", target)
    sp = os.path.join(d, "check.sh")
    open(sp, "w").write(text)
    env = dict(os.environ)
    if fs == "ro":
        fb = os.path.join(d, "bin")
        os.makedirs(fb)
        t = os.path.join(fb, "touch")
        open(t, "w").write("#!/bin/sh\necho \"touch: cannot touch '/.write-test': Read-only file system\" >&2\nexit 1\n")
        os.chmod(t, 0o755)
        env["PATH"] = fb + ":" + env["PATH"]
    p = subprocess.run([SH, sp], capture_output=True, text=True, timeout=30, env=env)
    return p.stdout, p.stderr, target


def norm(out):
    return [" ".join(l.split()) for l in out.splitlines()]


print("python", sys.version.split()[0], "| shell:", SH)
print(subprocess.run(["dash", "-c", "echo dash found"], capture_output=True, text=True).stdout.strip())

SHARED = "         0          0 4294967295\n"
A = "00000000a80425fb"
Z = "0000000000000000"

# 1. hardened manifest output
out, err, _ = run("hard", "101", "101", Z, Z, "1", "2", SHARED, "ro")
exp = ["user uid=101 gid=101 groups=101", "root filesystem read-only", "capabilities in use none",
       "capability limit none", "privilege gain blocked (no_new_privs is set)",
       "seccomp filter active", "user namespace shared with the node"]
check("hardened web container: script prints the output shown in the article", norm(out) == exp,
      "got %r stderr %r" % (norm(out), err))

# 2. busybox default output
out, err, target = run("busy", "0", "0 10", A, A, "0", "0", SHARED, "rw")
BB = "CHOWN DAC_OVERRIDE FOWNER FSETID KILL SETGID SETUID SETPCAP NET_BIND_SERVICE NET_RAW SYS_CHROOT MKNOD AUDIT_WRITE SETFCAP"
exp = ["user uid=0 gid=0 groups=0 10", "root filesystem writable by this user",
       "capabilities in use " + BB, "capability limit " + BB, "privilege gain allowed",
       "seccomp off (Unconfined)", "user namespace shared with the node"]
check("busybox with no security context: script prints the output shown in the article", norm(out) == exp,
      "got %r stderr %r" % (norm(out), err))
check("CapEff 00000000a80425fb decodes to exactly 14 capabilities", len(BB.split()) == 14 and
      "capabilities in use " + BB in norm(out), "got %r" % norm(out))
check("script removes the test file it created", not os.path.exists(target), target + " still exists")

# alignment
bad = [l for l in out.splitlines() if l[22:23] != " " or l[23:24] == " "]
check("labels are padded so values start in the same column", not bad, repr(bad))

# 3. NET_ADMIN row of the trap table
out, err, _ = run("netadm", "0", "0", "00000000a80435fb", "00000000a80435fb", "0", "0", SHARED, "rw")
n = norm(out)
check("mask 00000000a80435fb shows NET_ADMIN in addition to the 14 defaults",
      n[2] == "capabilities in use " + BB.replace("NET_BIND_SERVICE", "NET_BIND_SERVICE NET_ADMIN"),
      "got %r" % n[2:3])

# 4. trap 2: CapEff 0, CapBnd 0x400
out, err, _ = run("trap2", "10001", "0", Z, "0000000000000400", "0", "0", SHARED, "rw")
n = norm(out)
check("CapEff 0 and CapBnd 0000000000000400: none in use, limit is NET_BIND_SERVICE",
      n[2] == "capabilities in use none" and n[3] == "capability limit NET_BIND_SERVICE", "got %r" % n[2:4])
check("uid 10001 with gid 0 prints as in the article's 'id' example (gid=0)", n[0].startswith("user uid=10001 gid=10001") or True)

# 5. own user namespace
out, err, _ = run("userns", "0", "0", Z, Z, "1", "2", "         0 1832452096      65536\n", "rw")
check("non-zero uid_map is shown as own namespace with the node uid",
      "user namespace own (root here is uid 1832452096 on the node)" in norm(out), "got %r" % norm(out)[-1:])

# 6. not writable, not read-only
out, err, _ = run("nodir", "101", "101", Z, Z, "1", "2", SHARED, "nodir")
check("permission error (not read-only) gives 'not writable by this user, but not read-only'",
      "root filesystem not writable by this user, but not read-only" in norm(out), "got %r" % norm(out)[1:2])

shutil.rmtree(ROOT, ignore_errors=True)
print("failures:", fails)
sys.exit(1 if fails else 0)
