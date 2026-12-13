"""Check Git's index for accidentally staged private inputs and opaque payloads."""
import hashlib
import re
import subprocess
from pathlib import Path

blocked = set(Path('tools/private-inputs.txt').read_text().splitlines())
suffixes = {'.py', '.in', '.sh', '.lua', '.kdl', '.conf', '.c', '.nix', '.json',
            '.desktop', '.list', '.yml', '.yaml', '.md', '.txt', '.svg'}
entries = subprocess.check_output(['git', 'ls-files', '--stage', '-z']).split(b'\0')
for row in filter(None, entries):
    meta, name = row.decode().split('\t', 1)
    mode, oid, stage = meta.split()
    path = Path(name)
    # Only the reviewed installer screenshot is allowed as a binary asset.
    if (name == 'docs/preview-2/Installer-Hyprland.png'
            and mode == '100644' and stage == '0' and name not in blocked):
        image = subprocess.check_output(['git', 'cat-file', 'blob', oid])
        if hashlib.sha256(image).hexdigest() != '30ab34f30d1860eacb262f39596c83b2dd76f5abe909e751cdf8b19dde6f82b1':
            raise SystemExit(f'Unreviewed screenshot content for {name}')
        continue
    if (mode not in {'100644', '100755'} or stage != '0' or name in blocked
            or path.suffix and path.suffix not in suffixes
            or name.endswith((".password", ".hash")) or path.name.startswith('.env') or '/repo/' in name):
        raise SystemExit(f'Unexpected source path or mode for {name}')
    data = subprocess.check_output(['git', 'cat-file', 'blob', oid])
    if (len(data) > 256 * 1024 or b'\0' in data
            or re.search(rb'[A-Za-z0-9+/]{512,}|-----BEGIN [A-Z ]*PRIVATE KEY', data)):
        raise SystemExit(f'Inspect possible private or embedded payload in {name}')
    data.decode('utf-8')
print('Source boundary checks passed')
