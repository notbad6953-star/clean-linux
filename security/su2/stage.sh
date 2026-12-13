#!/bin/bash
set -euo pipefail
p=$PWD/update/usr
t=tls/pkg/payload/usr
d=$t/lib/x86_64-linux-gnu
install -dm755 "$p"/{bin,lib64/ossl-modules,lib/x86_64-linux-gnu/ossl-modules,libexec/clean-security/sudo,lib/ssl,share/doc/clean-su2}
install -m755 sudo/src/src/sudo "$p/bin/"
install -m755 sudo/src/src/.libs/{sudo_noexec,sudo_intercept}.so "$p/libexec/clean-security/sudo/"
install -m755 "$t/bin/openssl" "$p/bin"
install -m755 "$d"/lib{ssl,crypto}.so.3 "$p/lib64"
for dir in lib64 lib/x86_64-linux-gnu; do install -m755 "$d/ossl-modules/legacy.so" "$p/$dir/ossl-modules"; done
for n in openssl libssl3t64 openssl-provider-legacy; do install -m644 "$t/share/doc/$n/copyright" "$p/share/doc/clean-su2/$n.txt"; done
install -m644 sudo/src/LICENSE.md "$p/share/doc/clean-su2/sudo.txt"
install -m644 tls/curl/COPYING "$p/share/doc/clean-su2/curl.txt"
install -m755 tls/curl/src/.libs/curl "$p/bin/"
install -m755 tls/curl/lib/.libs/libcurl.so.4.8.0 "$p/lib64"
strip --strip-unneeded "$p"/bin/{sudo,curl} "$p"/libexec/clean-security/sudo/*.so "$p"/lib64/libcurl.so.4.8.0
ln -sf libcurl.so.4.8.0 "$p/lib64/libcurl.so.4"
ln -sf /var/cache/ca-certs/anchors "$p/lib/ssl/certs"
ln -sf /var/cache/ca-certs/anchors/ca-certificates.crt "$p/lib/ssl/cert.pem"
ln -sf /usr/share/defaults/ssl/openssl.cnf "$p/lib/ssl/openssl.cnf"
chmod 755 update "$p"
find update -type d -exec chmod 755 {} +
(cd update; find usr -type f|sort|xargs sha256sum >../su2.sha256)
