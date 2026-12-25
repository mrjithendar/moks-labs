"""Gets the tools that a test for a new article names in its lab.json, at the lab desktop's versions.

  sudo python3 -I checks/tools.py FOLDER

checks/tools.json has each tool's address, version and published checksum. A file that doesn't match is not unpacked. A tool
that isn't in the list is taken as the machine has it. The desktop's versions change there first, then here. Standard
library only.
"""
import hashlib
import json
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

LIST = json.loads(Path(__file__).with_name("tools.json").read_text())
PLACE = Path("/opt/lab-tools")
BIN = Path("/usr/local/bin")


def get(name, tool):
    folder = PLACE / f"{name}-{tool['version']}"
    if not folder.exists():
        new = folder.with_name(f"{folder.name}.new")
        shutil.rmtree(new, ignore_errors=True)
        new.mkdir(parents=True)
        file = new / tool["url"].rsplit("/", 1)[1]
        for attempt in range(3):
            try:
                with urllib.request.urlopen(tool["url"], timeout=120) as answer, file.open("wb") as out:
                    shutil.copyfileobj(answer, out)
                break
            except OSError as error:
                if attempt == 2:
                    sys.exit(f"{name}: could not be downloaded ({error})")
        if hashlib.sha256(file.read_bytes()).hexdigest() != tool["sha256"]:
            sys.exit(f"{name}: the file is not the published one")
        if ".tar." in file.name:
            with tarfile.open(file) as archive:
                archive.extractall(new, filter="tar")
        elif file.suffix == ".zip":
            with zipfile.ZipFile(file) as archive:
                archive.extractall(new)
        new.rename(folder)
    for program, path in tool["programs"].items():
        (folder / path).chmod(0o755)
        (BIN / program).unlink(missing_ok=True)
        (BIN / program).symlink_to(folder / path)
    print(f"{name} {tool['version']}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    for need in json.loads((Path(sys.argv[1]) / "lab.json").read_text())["needs"]:
        if need in LIST:
            get(need, LIST[need])
