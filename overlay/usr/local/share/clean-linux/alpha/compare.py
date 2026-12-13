#!/usr/bin/env python3
"""Compare MangoHud CSV runs of the same benchmark with the same logging interval."""
import argparse
import csv
import math
from pathlib import Path
from statistics import fmean

def read_run(path):
    samples = []
    with path.open(encoding="utf-8-sig", newline="") as file:
        lines = csv.reader(file)
        for row in lines:
            names = [x.strip().lower() for x in row]
            if "frametime" in names and "fps" in names:
                break
        else:
            raise ValueError(f"{path}: missing MangoHud fps/frametime columns")
        idx = names.index("frametime")
        for row in lines:
            if idx < len(row):
                try:
                    value = float(row[idx])
                except ValueError:
                    continue
                if math.isfinite(value) and value > 0:
                    samples.append(value)
    if len(samples) < 100:
        raise ValueError(f"{path}: at least 100 valid frame-time samples are required")
    samples.sort()
    return (len(samples), fmean(samples), samples[math.ceil(0.95*len(samples))-1],
            samples[math.ceil(0.99*len(samples))-1], 1000/fmean(samples[-math.ceil(len(samples)*.01):]))

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("baseline", type=Path)
    cli.add_argument("clean_linux", type=Path)
    args = cli.parse_args()
    try:
        a, b = read_run(args.baseline), read_run(args.clean_linux)
    except (OSError, ValueError) as error:
        cli.exit(2, str(error) + "\n")
    print(f"Recorded samples: baseline {a[0]}, Clean Linux {b[0]}")
    print("Sampled frame time (lower is better)    Baseline    Clean Linux    Change")
    for i, metric in enumerate(("Mean", "95th percentile", "99th percentile"), 1):
        print(f"{metric:<35} {a[i]:7.2f} ms {b[i]:8.2f} ms {(b[i]/a[i]-1)*100:+7.1f}%")

    print(f"Slowest 1% sample FPS (higher is better)  {a[4]:.2f}   {b[4]:.2f}   {(b[4]/a[4]-1)*100:+.1f}%")

if __name__ == "__main__":
    main()
