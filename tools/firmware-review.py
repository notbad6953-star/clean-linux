"""Cross-reference an inventory with WHENCE. Emit evidence, never legal approval."""
import argparse
import csv
from pathlib import Path
import re
from collections import Counter, defaultdict

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("inventory", type=Path)
parser.add_argument("whence", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
sections = defaultdict(list)
lines = args.whence.read_text(errors="replace").splitlines()
start = 0
for stop in [i for i, line in enumerate(lines) if line.startswith("----------")] + [len(lines)]:
    names, notices = [], []
    for i in range(start, stop):
        entry = re.match(r'^(?:Raw)?File:[ \t]+(\S+)', lines[i])
        if entry:
            names.append(entry[1])
        licence = re.match(r'^Licen[cs]e:[ \t]*(.*)', lines[i], re.I)
        if licence:
            notices.append((i+1, licence[1].strip() or "inline text"))
    for name in names:
        sections[name].extend(notices)
    start = stop+1

counts = Counter()
with args.inventory.open() as source, args.output.open("x") as output:
    reader = csv.reader(source)
    next(reader)
    writer = csv.writer(output)
    writer.writerow(["path", "triage", "WHENCE evidence or notice lead"])
    for name, _ in reader:
        matches = sections[name]
        evidence = " | ".join(f"line {line} {label}" for line, label in matches)
        if "unknown" in evidence.lower():
            status = "unknown licence"
        elif len(matches) > 1:
            status = "multiple notices"
        elif matches:
            status = "single section notice"
        elif name.startswith(("intel/sof/", "intel/sof-tplg/", "intel/sof-ipc4/")):
            status = "check SOF provenance"
            evidence = "compare with usr/share/package-licenses/sof-bin"
        elif name.startswith("intel-ucode/"):
            status = "check microcode provenance"
            evidence = "obtain matching Intel microcode release and terms"
        else:
            status = "unmatched"
        counts[status] += 1
        writer.writerow([name, status, evidence])
print(dict(counts))
