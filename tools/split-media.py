"""Prepare private ISO parts below GitHub's file limit. Never uploads files."""
import argparse
import hashlib
from pathlib import Path
import re

LIMIT = 1900 * 1024 * 1024


def split(image, dest, expected, limit=LIMIT):
    if not re.fullmatch(r'[A-Za-z0-9_.-]+\.iso', image.name):
        raise ValueError('Expected a simple ISO filename')
    if not image.stat().st_size or not 0 < limit <= LIMIT:
        raise ValueError('Invalid size')
    with image.open("rb") as source:
        reviewed = hashlib.file_digest(source, "sha256").hexdigest()
    if reviewed != expected:
        raise ValueError('Input does not match the reviewed digest')
    dest.mkdir(mode=0o700)
    checks = []
    total = hashlib.sha256()
    with image.open('rb') as src:
        while data := src.read(min(1024**2, limit)):
            part = dest / f'{image.name}.part{len(checks)+1:03}'
            with part.open('xb') as out:
                while data:
                    out.write(data)
                    remaining = limit - out.tell()
                    if not remaining:
                        break
                    data = src.read(min(1024**2, remaining))
            digest = hashlib.sha256()
            with part.open('rb') as stored:
                while block := stored.read(1024**2):
                    digest.update(block)
                    total.update(block)
            checks.append(f'{digest.hexdigest()}  {part.name}\n')
    if total.hexdigest() != expected:
        raise ValueError('Reassembled digest mismatch. Discard the output.')
    (dest / 'PARTS.sha256').write_text(''.join(checks))
    (dest / 'ISO.sha256').write_text(f'{expected}  {image.name}\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('new_directory', type=Path)
    parser.add_argument('sha256')
    args = parser.parse_args()
    split(args.image, args.new_directory, args.sha256)
