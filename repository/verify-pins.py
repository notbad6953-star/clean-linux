"""Verify an external Debian snapshot and record its validity for the pinned downloads."""
import argparse
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import hashlib
import json
import lzma
from pathlib import Path
import shutil
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("snapshot", type=Path)
parser.add_argument("debian_keyring", type=Path)
parser.add_argument("--record", action="store_true")
args = parser.parse_args()
alpha = Path(__file__).resolve().parents[1] / "overlay/usr/local/share/clean-linux/alpha"
with tempfile.TemporaryDirectory() as home:
    verifier = ["gpgv"] if shutil.which("gpgv") else ["gpg", "--batch", "--no-default-keyring"]
    cmd = verifier + ["--homedir", home, "--keyring", str(args.debian_keyring.resolve(strict=True))]
    if verifier[0] == "gpg":
        cmd.append("--verify")
    signed = (args.snapshot / "InRelease").read_bytes()
    subprocess.run(cmd + ["-"], input=signed, check=True)
lines = signed.decode().splitlines()
if "Codename: trixie-backports" not in lines:
    raise SystemExit("Unexpected release")
dates = [parsedate_to_datetime(next(line.split(": ", 1)[1] for line in lines
         if line.startswith(key + ": "))) for key in ("Date", "Valid-Until")]
if not dates[0] <= datetime.now(timezone.utc) < dates[1]:
    raise SystemExit("Outside the signed validity interval")
raw = (alpha / "packages.json").read_bytes()
pins = json.loads(raw)
for section in ("main", "non-free-firmware"):
    data = (args.snapshot / (section + ".xz")).read_bytes()
    expected = [hashlib.sha256(data).hexdigest(), str(len(data)), section+"/binary-amd64/Packages.xz"]
    if not any(line.split() == expected for line in lines):
        raise SystemExit("Unsigned or mismatched index")
    for item in lzma.decompress(data).decode().split("\n\n"):
        row = dict(s.split(": ", 1) for s in item.splitlines() if ": " in s and not s.startswith(" "))
        name = row.get("Package")
        if name in pins and all(row.get(k) == v for k, v in pins[name].items()):
            del pins[name]
if pins:
    raise SystemExit(f"Unverified packages {list(pins)}")
record = dict(sha256=hashlib.sha256(raw).hexdigest(), start=int(dates[0].timestamp()), end=int(dates[1].timestamp()))
file = alpha / "validity.json"
if args.record:
    file.write_text(json.dumps(record, indent=2)+"\n")
elif json.loads(file.read_text()) != record:
    raise SystemExit("Validity record does not match snapshot")
print("Verified kernel and firmware pins until", dates[1])
