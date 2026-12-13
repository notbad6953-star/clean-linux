#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
export HOME="$d"
export GNUPGHOME="$d/gnupg"
mkdir -m 700 "$GNUPGHOME"
alpha=overlay/usr/local/share/clean-linux/alpha
python3 -IB "$alpha/kernel.py" list
gpg --batch --pinentry-mode loopback --passphrase '' --quick-generate-key 'Clean Linux test <test@localhost>' ed25519 sign 0
key=$(gpg --batch --with-colons --list-secret-keys | awk -F: '$1=="fpr" && !found { print $10; found=1 }')
mkdir "$d/repo"
gpg --batch --export "$key" > "$d/repo/clean.gpg"
bash repository/build-native.sh "$d/catalog" "$key"
cp "$alpha/native.py" "$d/catalog/"
native() { python3 -IB "$d/catalog/native.py" "$@"; }
cp "$d/catalog/native.json" "$d/original"
printf ' ' >> "$d/catalog/native.json"
if native install frame-compare; then echo "Accepted modified catalog" >&2; exit 1; fi
mv "$d/original" "$d/catalog/native.json"
native install frame-compare
native run frame-stats --version
native verify
native remove frame-compare
native rollback
echo damage >"$HOME/.local/share/cpm/native/current/bin/frame-stats"
if native verify; then exit 1; fi
native repair
native verify
python3 - <<'PY'
from pathlib import Path
import os
for n,val in (("a",20),("b",16)):
    (Path(os.environ["HOME"])/n).write_text("fps,frametime\n"+f"{1000/val},{val}\n"*150)
PY
native run frame-compare "$d/a" "$d/b" | grep -F -- '-20.0%'
echo 'Native package tests passed'
