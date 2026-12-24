"""What is left in PostgreSQL when a migration file fails halfway, run with plain psql against a throwaway database.

"article": the article states it. "open": the article leaves it open, and this run answers it. No
migration tool is involved: this shows what PostgreSQL and psql do, not what a tool adds on top.
"""
import glob
import os
import subprocess
import sys
import tempfile
from pathlib import Path

BIN = Path(sorted(glob.glob("/usr/lib/postgresql/*/bin"))[-1])
WORK = Path(tempfile.mkdtemp())
ENV = {**os.environ, "PGHOST": str(WORK), "PGUSER": "owner", "PGDATABASE": "postgres"}
failed = 0

# The first and the third statement work. The second fails: there are orders without a customer.
FAILS = """ALTER TABLE orders ADD COLUMN note text;
ALTER TABLE orders ALTER COLUMN customer SET NOT NULL;
ALTER TABLE orders ADD COLUMN region text;
INSERT INTO schema_migrations VALUES ('002');
"""
UNIQUE = "CREATE UNIQUE INDEX CONCURRENTLY %sorders_email ON orders (email);\n"


def check(kind, words, ok, seen=""):
    global failed
    failed += not ok
    print(f"{'ok    ' if ok else 'NOT OK'}  {kind:<8} {words}" + ("" if ok else f"\n        seen: {str(seen)[-800:]!r}"))


def must(*command):
    r = subprocess.run([str(c) for c in command], env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120)
    if r.returncode:
        sys.exit(f"{command[0]} failed: {r.stdout}")


def ask(sql, db="shop"):
    r = subprocess.run([BIN / "psql", "-XqAt", "-v", "ON_ERROR_STOP=1", "-d", db, "-c", sql], env=ENV, capture_output=True, text=True, timeout=120)
    if r.returncode:
        sys.exit(f"{sql}: {r.stderr}")
    return r.stdout.strip()


def fresh():
    """A database with one applied migration and three orders. One has no customer, and two share an address."""
    ask("DROP DATABASE IF EXISTS shop", "postgres")
    ask("CREATE DATABASE shop", "postgres")
    ask("""CREATE TABLE schema_migrations (version text PRIMARY KEY);
           CREATE TABLE orders (id int PRIMARY KEY, customer text, email text);
           INSERT INTO orders VALUES (1, 'a', 'one@example.com'), (2, NULL, 'one@example.com'), (3, 'c', 'three@example.com');
           INSERT INTO schema_migrations VALUES ('001');""")


def migrate(sql, *options, user="owner"):
    """What a job would do: psql with a file. Returns the exit code and the errors."""
    file = WORK / "migration.sql"
    file.write_text(sql)
    r = subprocess.run([BIN / "psql", "-Xq", "-U", user, *options, "-d", "shop", "-f", file], env=ENV, capture_output=True, text=True, timeout=120)
    return r.returncode, r.stderr.replace(str(file), "migration.sql").strip()


def left():
    """The columns that the migration added, and the versions recorded as applied."""
    columns = ask("SELECT string_agg(column_name, ',' ORDER BY ordinal_position) FROM information_schema.columns WHERE table_name = 'orders' AND ordinal_position > 3")
    return columns, ask("SELECT string_agg(version, ',' ORDER BY version) FROM schema_migrations")


def index():
    return ask("SELECT CASE WHEN indisvalid THEN 'valid' ELSE 'invalid' END FROM pg_index WHERE indexrelid = to_regclass('orders_email')") or "none"


def main():
    print(ask("SELECT split_part(version(), ' on ', 1)", "postgres"))

    print("\nOne file: a statement that works, one that fails, two more")
    stop, one = ("-v", "ON_ERROR_STOP=1"), ("--single-transaction",)
    seen = {}
    for name, options in (("psql -f", ()), ("... -v ON_ERROR_STOP=1", stop), ("... --single-transaction", one), ("... both", (*stop, *one))):
        fresh()
        code, err = migrate(FAILS, *options)
        seen[name] = (code, *left())
        print(f"        {name:<27} exit {code}, new columns: {seen[name][1] or 'none'}, recorded: {seen[name][2]}")
    print(f"        {err.splitlines()[0]}")
    a, b, c, d = seen.values()
    check("open", "psql alone goes on after the error, records the version as applied and ends with 0: a green job", a == (0, "note,region", "001,002"), a)
    check("open", "with ON_ERROR_STOP it ends with 3, but the first statement stays: the schema is half changed", b == (3, "note", "001"), b)
    check("open", "with --single-transaction alone nothing stays, but the job still ends with 0", c == (0, "", "001"), c)
    check("open", "with both, nothing stays, nothing is recorded, and the job fails", d == (3, "", "001"), d)

    print("\nThe next run")
    fresh()
    migrate(FAILS, *stop)
    code, err = migrate(FAILS, *stop)
    check("open", "the same file fails earlier now, at the statement that worked before", code == 3 and 'column "note" of relation "orders" already exists' in err, err)
    fixed = "UPDATE orders SET customer = 'unknown' WHERE customer IS NULL;\n" + FAILS
    code, err = migrate(fixed.replace("ADD COLUMN", "ADD COLUMN IF NOT EXISTS"), *stop, *one)
    check("open", "forward fix after a half change: the file has to accept what is already there", (code, *left()) == (0, "note,region", "001,002"), (code, err, left()))
    fresh()
    migrate(FAILS, *stop, *one)
    code, err = migrate(fixed, *stop, *one)
    check("open", "after a full rollback the corrected file runs as if it were the first time", (code, *left()) == (0, "note,region", "001,002"), (code, err, left()))

    print("\nA batch of three files, the second one fails")
    files = ["ALTER TABLE orders ADD COLUMN first text;\n", FAILS, "ALTER TABLE orders ADD COLUMN third text;\n"]
    fresh()
    codes = []
    for sql in files:
        codes.append(migrate(sql, *stop, *one)[0])
        if codes[-1]:
            break
    check("open", "a transaction per file: the first file stays, the second leaves nothing, the third never runs", (codes, left()[0]) == ([0, 3], "first"), (codes, left()))
    fresh()
    code, _ = migrate("".join(files), *stop, *one)
    check("open", "one transaction for the batch: nothing stays, the first file included", (code, left()[0]) == (3, ""), (code, left()))

    print("\nA statement that can't be in a transaction")
    fresh()
    code, err = migrate(UNIQUE % "", *stop, *one)
    check("open", "CREATE INDEX CONCURRENTLY is refused inside a transaction block", code == 3 and "cannot run inside a transaction block" in err and index() == "none", (code, err, index()))
    code, err = migrate(UNIQUE % "", *stop)
    check("open", "on its own it fails on a duplicate value, and leaves an index marked invalid", code == 3 and "could not create unique index" in err and index() == "invalid", (code, err, index()))
    ask("DELETE FROM orders WHERE id = 2")
    code, err = migrate(UNIQUE % "IF NOT EXISTS ", *stop)
    check("open", "after the duplicate is gone, IF NOT EXISTS ends with 0 and skips it: the index stays invalid", code == 0 and "skipping" in err and index() == "invalid", (code, err, index()))
    code, err = migrate("DROP INDEX CONCURRENTLY orders_email;\n" + UNIQUE % "", *stop)
    check("open", "drop it and create it again, and it is valid", (code, index()) == (0, "valid"), (code, err, index()))

    print("\nWhat a fix can't bring back, and who may migrate")
    fresh()
    migrate("ALTER TABLE orders DROP COLUMN customer;\nSELECT 1/0;\n", *stop)
    code, err = migrate("ALTER TABLE orders ADD COLUMN customer text;\n", *stop)
    values = ask("SELECT count(customer) FROM orders")
    check("open", "a column that a half-failed file dropped comes back empty: only a backup has its values", (code, values) == (0, "0"), (code, err, values))
    fresh()
    ask("DROP ROLE IF EXISTS app; CREATE ROLE app LOGIN; GRANT SELECT, INSERT, UPDATE ON orders TO app")
    code, err = migrate("INSERT INTO orders VALUES (4, 'd', 'four@example.com');\nALTER TABLE orders ADD COLUMN note text;\n", *stop, user="app")
    check("article", "schema rights are a separate grant: a role that may write rows is refused: must be owner of table orders",
          code == 3 and "must be owner of table orders" in err and ask("SELECT count(*) FROM orders") == "4", (code, err))


must(BIN / "initdb", "-D", WORK / "data", "-U", "owner", "--auth-local=trust", "--auth-host=reject", "-E", "UTF8", "--locale=C")
must(BIN / "pg_ctl", "-D", WORK / "data", "-w", "-l", WORK / "log", "-o", f"-k {WORK} -c listen_addresses=''", "start")
try:
    main()
finally:
    subprocess.run([BIN / "pg_ctl", "-D", WORK / "data", "-w", "-m", "immediate", "stop"], stdout=subprocess.DEVNULL)
print(f"\n{failed} of the checks differ" if failed else "\nEvery check matches")
print("Not tested: a migration tool, GitHub Actions, the network path, OIDC, RDS or Aurora, and a restore.")
sys.exit(bool(failed))
