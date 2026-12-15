#!/bin/bash
# Build in an empty private directory on Debian 13 x86-64.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
[[ -z $(ls -A) ]] || { echo 'Use an empty build directory' >&2; exit 1; }
mkdir -p sudo/{libs,src} tls/{pkg,curl}
base=https://deb.debian.org/debian
while read -r digest file; do
    case $file in
        sudo/pam.deb) url=pool/main/p/pam/libpam0g-dev_1.7.0-5_amd64.deb ;;
        sudo/sudo_*) url=pool/main/s/sudo/${file##*/} ;;
        tls/curl_*) url=pool/main/c/curl/${file##*/} ;;
        tls/pkg/*.deb) url=$(awk -v h="$digest" '$2==h{print $1}' "$here/openssl-packages.txt") ;;
        *) exit 1 ;;
    esac
    curl --proto '=https' --proto-redir '=https' -fsSL "$base/$url" -o "$file"
done < "$here/inputs.txt"
sha256sum --strict -c "$here/inputs.txt"
dpkg-deb -x sudo/pam.deb sudo/pam
ln -s /usr/lib/x86_64-linux-gnu/libpam.so.0 sudo/libs/libpam.so
for pkg in tls/pkg/*.deb; do dpkg-deb -x "$pkg" tls/pkg/payload; done
(cd sudo/src; tar xf ../sudo_*.orig.tar.gz --strip-components=1; tar xf ../sudo_*.debian.tar.xz; bash "$here/build-sudo.sh")
(cd tls/curl; tar xf ../curl_*.orig.tar.gz --strip-components=1; tar xf ../curl_*.debian.tar.xz; bash "$here/build-curl.sh")
bash "$here/stage.sh"
diff -u "$here/payload.txt" su2.sha256
