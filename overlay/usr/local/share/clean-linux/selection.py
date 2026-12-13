"""Select optional offline bundles in the live installer profile."""
import fcntl
import gzip
import json
import os
from pathlib import Path
import re
import sys
import tempfile

PROFILE = Path("/var/lib/clr-installer/clr-installer.yaml")
BASE = set(Path(__file__).with_name("desktop.list").read_text().split())

def catalog():
    with gzip.open(Path(__file__).with_name("catalog.json.gz"), "rt") as f:
        return json.load(f)

def selected(text):
    match = re.search(r"^bundles: \[([^\]]*)\]$", text, re.M)
    if not match:
        raise ValueError("Unrecognized installer profile")
    return {name.strip() for name in match[1].split(",") if name.strip()}

def change(profile, action, names):
    if action not in {"bundle-add","bundle-remove"} or not names:
        raise ValueError("Choose bundle-add or bundle-remove and at least one bundle.")
    known = catalog()
    for name in names:
        if name not in known or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+-]*", name):
            raise ValueError(f"{name} is unavailable in the 43800 offline cache")
        if name in BASE and action == "bundle-remove":
            raise ValueError("The core desktop bundles are required.")
    with profile.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        text = profile.read_text()
        items = selected(text)
        if action == "bundle-add":
            items.update(names)
        else:
            items.difference_update(names)
        line = "bundles: [" + ", ".join(sorted(items)) + "]"
        updated = re.sub(r"^bundles: \[[^\]]*\]$",line,text, count=1,flags=re.M)
        with tempfile.NamedTemporaryFile(mode="w", dir=profile.parent, delete=False) as tmp:
            tmp.write(updated)
            os.fchmod(tmp.fileno(),0o644)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name,profile)
        print("Next installation:", ", ".join(sorted(items)))

if __name__=="__main__":
    if not Path("/var/lib/clr-installer/offline-content").is_dir():
        sys.exit("Installer selections require the live session.")
    try:
        change(PROFILE,sys.argv[1],sys.argv[2:])
    except (ValueError, OSError, IndexError) as exc:
        sys.exit(str(exc))
