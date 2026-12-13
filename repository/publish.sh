#!/bin/bash
set -euo pipefail
repo=$(realpath -m "${1:?repository path}")
key=${2:?GPG signing fingerprint}
version=${3:?version}
[[ "$version" =~ ^[0-9]+([.][0-9]+)*$ ]]
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/files/bin" "$stage/usr/share" "$stage/export"
printf '[Runtime]\nname=org.cleanlinux.Base\nruntime=org.cleanlinux.Base/x86_64/stable\nsdk=org.cleanlinux.Base/x86_64/stable\n' > "$stage/metadata"
echo "Minimal runtime for static Clean Linux utilities" > "$stage/usr/share/clean-linux"
sign=("--gpg-sign=$key" "--gpg-homedir=$GNUPGHOME")
flatpak build-export --runtime "${sign[@]}" "$repo" "$stage" stable
printf '[Application]\nname=org.cleanlinux.Frames\nruntime=org.cleanlinux.Base/x86_64/stable\nsdk=org.cleanlinux.Base/x86_64/stable\ncommand=clean-frames\n' > "$stage/metadata"
gcc -static -O3 -march=x86-64-v2 -s -DVERSION="\"$version\"" "$(dirname "$0")/frames.c" -o "$stage/files/bin/clean-frames"
"$stage/files/bin/clean-frames" --version
flatpak build-export "${sign[@]}" --subject="Frame Stats $version" "$repo" "$stage" stable
flatpak build-update-repo "${sign[@]}" "$repo"
gpg --export "$key" > "$repo/clean.gpg"
