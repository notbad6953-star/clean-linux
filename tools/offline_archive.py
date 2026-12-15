"""Check the Clear 43800 offline cache on a trusted ISO or mounted root.

Run with Python 3.10+ and OpenSSL 3. Pass the mounted root, a separately
trusted archive certificate and the required bundle names.
Use --iso with xorriso and unsquashfs to check an unmounted image.
Run untrusted media in an isolated disposable VM. The index can
contain more bundles than are present locally. This checks manifest integrity
and baseline file availability, not staged file contents or licensing.
"""
import argparse
import hashlib
import hmac
from pathlib import Path
import re
import struct
import subprocess
import tempfile


CACHE = "var/lib/clr-installer/offline-content/cache/file____home_update_www"


def digest(data):
    """swupd regular file, root-owned, 0644, no extended attributes."""
    meta = struct.pack("<5Q", 0o100644, 0, 0, 0, len(data))
    key = hmac.digest(meta, b"", "sha256").hex().encode()
    return hmac.digest(key, data, "sha256").hex()


def _requirements(root, certificate, required):
    if not required:
        raise ValueError("Specify at least one required bundle")
    if (root / "usr/share/clear/update-ca/Swupd_Root.pem").read_bytes() != certificate.read_bytes():
        raise ValueError("Unexpected live archive certificate")
    cache = root / CACHE
    manifests = cache / "manifest"
    mom = manifests / "43800/Manifest.MoM"
    signature = mom.with_name("Manifest.MoM.sig")
    signed = subprocess.check_output([
        "openssl", "cms", "-verify", "-binary", "-inform", "DER",
        "-in", signature, "-CAfile", certificate, "-no-CApath",
        "-no-CAstore", "-purpose", "any",
    ])
    if signed != mom.read_bytes():
        raise ValueError("Signed index differs from the installed index")
    rows = set(signed.splitlines())
    remaining = set(manifests.glob("*/Manifest.*")) - {mom, signature}
    cached = {}
    # Names such as vid.stab-lib contain dots. Match each companion by
    # its full digest instead of counting dots or splitting on the first one.
    for path in sorted(remaining):
        if path not in remaining:
            continue
        name = path.name.removeprefix("Manifest.")
        data = path.read_bytes()
        sha = digest(data)
        row = f"M...\t{sha}\t{path.parent.name}\t{name}".encode()
        companion = path.with_name(path.name + "." + sha)
        if row not in rows or name in cached:
            raise ValueError(f"Unrecognized or duplicate manifest {path}")
        if companion not in remaining or companion.read_bytes() != data:
            raise ValueError(f"Missing or changed companion for {name}")
        remaining.remove(path)
        remaining.remove(companion)
        header, body = data.decode().split("\n\n", 1)
        deps = {s.split()[1] for s in header.splitlines() if s.startswith("includes:")}
        objects = set()
        for entry in body.splitlines():
            if not entry.startswith(("F", "L")):
                continue
            flags, obj, _, _ = entry.split("\t", 3)
            if len(flags) != 4 or not re.fullmatch("[0-9a-f]{64}", obj):
                raise ValueError(f"Invalid file record in {name}")
            # swupd os-install with a destination prefix selects SSE.
            if flags[2] in ".acdijkl":
                objects.add(obj)
            elif flags[2] not in "efghmnopqrtu":
                raise ValueError(f"Unknown optimization flag in {name}")
        cached[name] = (deps, objects)
    queue = set(required)
    used = set()
    needed = set()
    while queue:
        name = queue.pop()
        if name not in cached:
            raise ValueError(f"Missing required bundle {name}")
        used.add(name)
        deps, objects = cached[name]
        needed.update(objects)
        queue.update(deps - used)
    return len(cached), len(used), needed


def check(root, certificate, required):
    count, used, needed = _requirements(root, certificate, required)
    staged = root / CACHE / "staged"
    for obj in sorted(needed):
        item = staged / obj
        if not item.is_symlink() and not item.is_file():
            raise ValueError(f"Missing baseline object {obj}")
    return count, used, len(needed)


def check_iso(iso, certificate, required):
    """Inspect trusted media without mounting it or unpacking the entire cache."""
    image = iso.resolve(strict=True)
    result = subprocess.check_output([
        "xorriso", "-indev", "stdio:" + str(image), "-find",
        "/images/rootfs.img", "-exec", "report_lba",
    ], text=True)
    rows = [row for row in result.splitlines() if row.startswith("File data lba:")]
    if len(rows) != 1 or rows[0].split(",")[0].split()[-1] != "0":
        raise ValueError("Expected one contiguous rootfs image")
    offset = int(rows[0].split(",")[1]) * 2048
    args = ["unsquashfs", "-processors", "2", "-o", str(offset)]
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp) / "root"
        subprocess.run(args + ["-no-progress", "-d", tree, image,
                               CACHE + "/manifest/*/Manifest.*",
                               "usr/share/clear/update-ca/Swupd_Root.pem"],
                       check=True, stdout=subprocess.DEVNULL)
        count, used, needed = _requirements(tree, certificate, required)
    total = len(needed)
    prefix = ("squashfs-root/" + CACHE + "/staged/").encode()
    with subprocess.Popen(args + ["-lln", image], stdout=subprocess.PIPE) as proc:
        for row in proc.stdout:
            if prefix not in row or row[:1] not in (b"-", b"l"):
                continue
            fields = row.split(maxsplit=5)
            if len(fields) == 6 and fields[5].startswith(prefix):
                name = fields[5][len(prefix):].split(b" -> ", 1)[0].rstrip()
                if re.fullmatch(b"[0-9a-f]{64}", name):
                    needed.discard(name.decode("ascii"))
        if proc.wait():
            raise ValueError("Could not read the complete SquashFS listing")
    if needed:
        raise ValueError(f"{len(needed)} missing baseline objects including {min(needed)}")
    return count, used, total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", action="store_true", help="Read an ISO instead of a mounted root")
    parser.add_argument("root", type=Path)
    parser.add_argument("certificate", type=Path)
    parser.add_argument("bundles", nargs="+")
    args = parser.parse_args()
    print("Cached manifests, required bundles, baseline objects",
          *(check_iso if args.iso else check)(args.root, args.certificate, args.bundles))
