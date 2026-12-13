"""Restore only pinned build inputs to a fresh private staging directory."""
import hashlib
from pathlib import Path
import shutil
import sys
import tarfile

KIT = "f90298ec08bf8a70c111bc0ac19f98a944cf22de69ac7038c436b1504fa2b943"
ROOT = Path(__file__).resolve().parents[1]


def stage(kit, dest):
    if dest == ROOT or ROOT in dest.parents:
        raise SystemExit("Choose a staging directory outside the source tree")
    wanted = set((ROOT / "tools/private-inputs.txt").read_text().splitlines())
    if any(Path(name).is_absolute() or ".." in Path(name).parts for name in wanted):
        raise SystemExit("Unsafe input path")
    with kit.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != KIT:
            raise SystemExit("Unexpected preview kit digest")
        stream.seek(0)
        dest.mkdir(mode=0o700)
        with tarfile.open(fileobj=stream, mode="r:gz") as archive:
            for member in archive:
                prefix = "Clean-Linux-1.0-preview/"
                name = member.name.removeprefix(prefix)
                if not member.name.startswith(prefix) or name not in wanted:
                    continue
                if not member.isfile():
                    raise SystemExit(f"Expected a regular file at {name}")
                target = dest / name
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.extractfile(member) as src, target.open("xb") as out:
                    shutil.copyfileobj(src, out)
                wanted.remove(name)
    if wanted:
        raise SystemExit(f"Missing build inputs {sorted(wanted)}")


if __name__ == "__main__":
    stage(Path(sys.argv[1]), Path(sys.argv[2]).resolve())
