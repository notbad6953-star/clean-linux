"""Check the Clear 43800 offline cache on a trusted ISO or mounted root.

Run with Python 3.10+ and OpenSSL 3. Pass the mounted root, a separately
trusted archive certificate and the required bundle names.
Use --iso with xorriso and unsquashfs to check an unmounted image.
Run untrusted media in an isolated disposable VM. The index can
contain more bundles than are present locally. By default only manifests and baseline object availability are checked.
Add --verify-objects to check contents. Licensing requires separate review.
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
            if not entry.startswith(("F", "L", "D")):
                continue
            flags, obj, _, _ = entry.split("\t", 3)
            if len(flags) != 4 or not re.fullmatch("[0-9a-f]{64}", obj):
                raise ValueError(f"Invalid file record in {name}")
            # swupd os-install with a destination prefix selects SSE.
            if flags[2] in ".acdijkl":
                objects.add((obj, {"F": "-", "L": "l", "D": "d"}[flags[0]]))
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
    for obj, kind in sorted(needed):
        item = staged / obj
        actual = "l" if item.is_symlink() else "d" if item.is_dir() else "-" if item.is_file() else None
        if kind != actual:
            raise ValueError(f"Missing baseline object {obj}")
    return count, used, len(needed)


def check_iso(iso, certificate, required, *, verify_objects=False):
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
            if prefix not in row or row[:1] not in (b"-", b"l", b"d"):
                continue
            fields = row.split(maxsplit=5)
            if len(fields) == 6 and fields[5].startswith(prefix):
                name = fields[5][len(prefix):].split(b" -> ", 1)[0].rstrip()
                if re.fullmatch(b"[0-9a-f]{64}", name):
                    needed.discard((name.decode("ascii"), chr(row[0])))
        if proc.wait():
            raise ValueError("Could not read the complete SquashFS listing")
    if needed:
        raise ValueError(f"{len(needed)} missing baseline objects including {min(needed)}")
    if verify_objects:
        with subprocess.Popen(args + ["-pf", "-", image, CACHE + "/staged"],
                              stdout=subprocess.PIPE) as proc:
            verify_payload(proc.stdout)
            if proc.wait():
                raise ValueError("Could not stream the complete payload")
    return count, used, total


def verify_payload(stream):
    """Verify a staged-only unsquashfs -pf stream, including metadata in swupd hashes."""
    prefix = (CACHE + "/staged/").encode()
    work = []
    seen = set()

    def hasher(mode, uid, gid, size):
        meta = struct.pack("<5Q", mode, uid, gid, 0, size)
        key = hmac.digest(meta, b"", "sha256").hex().encode()
        return hmac.new(key, digestmod="sha256")

    for line in stream:
        if line == b"# START OF DATA - DO NOT MODIFY\n":
            if stream.readline() != b"#\n":
                raise ValueError("Bad SquashFS data separator")
            break
        if not line.startswith(prefix):
            continue
        path, kind, _, perm, uid, gid, *tail = line.rstrip(b"\n").split(b" ", 6)
        name = path[len(prefix):].decode("ascii")
        if name in seen or not re.fullmatch("[0-9a-f]{64}", name):
            raise ValueError("Invalid or duplicate staged path")
        seen.add(name)
        if kind == b"R":
            size, offset, _ = map(int, tail[0].split())
            if size < 0 or offset < 0:
                raise ValueError("Negative object size or offset")
            work.append((offset, name, int(perm, 8) | 0o100000, int(uid), int(gid), size))
        elif kind in (b"S", b"D"):
            data = tail[0] if kind == b"S" else b"DIRECTORY"
            mode = 0 if kind == b"S" else int(perm, 8) | 0o40000
            check = hasher(mode, int(uid), int(gid), len(data) if kind == b"S" else 0)
            check.update(data)
            if check.hexdigest() != name:
                raise ValueError(f"Staged metadata mismatch for {name}")
        else:
            raise ValueError(f"Unsupported object type {kind!r}")
    else:
        raise ValueError("Missing SquashFS data")
    pos = 0
    for offset, name, mode, uid, gid, size in work:
        if offset != pos:
            raise ValueError(f"Unexpected object offset for {name}")
        check = hasher(mode, uid, gid, size)
        while size:
            block = stream.read(min(size, 1024 * 1024))
            if not block:
                raise ValueError(f"Truncated object {name}")
            check.update(block)
            size -= len(block)
            pos += len(block)
        if check.hexdigest() != name:
            raise ValueError(f"Staged content mismatch for {name}")
    if not work or stream.read(1):
        raise ValueError("Unexpected stream length")
    return len(seen), pos


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", action="store_true", help="Read an ISO instead of a mounted root")
    parser.add_argument("--verify-objects", action="store_true",
                        help="Also stream and hash every staged object in an ISO")
    parser.add_argument("root", type=Path)
    parser.add_argument("certificate", type=Path)
    parser.add_argument("bundles", nargs="+")
    args = parser.parse_args()
    if args.iso:
        result = check_iso(args.root, args.certificate, args.bundles,
                           verify_objects=args.verify_objects)
    elif args.verify_objects:
        parser.error("--verify-objects requires --iso")
    else:
        result = check(args.root, args.certificate, args.bundles)
    print("Cached manifests, required bundles, baseline objects", *result)
