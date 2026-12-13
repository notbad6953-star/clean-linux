"""Check Git's index for accidentally staged private inputs and opaque payloads."""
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
