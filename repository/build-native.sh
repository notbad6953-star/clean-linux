#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
dest=${1:?Supply a new output directory}
key=${2:?Supply your signing fingerprint}
mkdir "$dest"
gcc -O3 -march=x86-64-v2 -fstack-protector-strong -D_FORTIFY_SOURCE=3 -DVERSION='"0.3"' -static -s -o "$dest/frame-stats" frames.c
cp ../overlay/usr/local/share/clean-linux/alpha/compare.py "$dest/frame-compare"
cp example/index.json "$dest/"
python3 publish-native.py "$dest" "$dest/native.json" "$key"
