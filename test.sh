#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python3 - <<'PY'
from pathlib import Path
import subprocess
for root in ('tools','overlay','repository','rescue','security'):
    for p in Path(root).rglob('*'):
        if not p.is_file(): continue
        header=p.read_bytes()[:64].split(b'\n')[0]
        if p.suffix=='.py' or (header.startswith(b'#!') and b'python' in header):
            compile(p.read_bytes(),str(p),'exec')
        if header.startswith(b'#!') and b'/bin/' in header and header.endswith(b'sh'):
            subprocess.run(['bash','-n',p],check=True)
PY
for script in *.sh; do bash -n "$script"; done
python3 test-profile.py
bash check.sh
bash test-media.sh
