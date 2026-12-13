#!/bin/bash
# Run in a configured, isolated mixer workspace with local RPMs and bundle definitions.
set -euo pipefail
version=${1:?Supply the configured mix release number}
cert=${2:?Supply the trusted release certificate path}
[[ "$version" =~ ^[0-9]+$ && "$version" -gt 43800 ]]
test -f builder.conf
test -s "$cert"
mixer build bundles
mixer build update
release="update/www/$version"
openssl cms -verify -binary -inform DER -purpose any -CAfile "$cert" \
    -in "$release/Manifest.MoM.sig" -content "$release/Manifest.MoM" -out /dev/null
awk -v expected="$version" '$1 == "version:" && $2 == expected {ok=1} END {exit !ok}' "$release/Manifest.MoM"
echo "Verified release $version in $release"
