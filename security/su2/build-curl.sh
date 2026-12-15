#!/bin/bash
set -eo pipefail
grep -E '^CVE-|^openssl_fix_|^cookie-|^tool_|^curl_path_' debian/patches/series |while read f;do patch --batch -p1 <debian/patches/"$f";done
export CFLAGS="-O2 -fstack-protector-strong -fcf-protection=full -fstack-clash-protection -D_FORTIFY_SOURCE=3" LDFLAGS="-Wl,-z,relro,-z,now,-z,noexecstack"
./configure --prefix=/usr --libdir=/usr/lib64 --disable-static --enable-shared --with-openssl --with-zstd --with-nghttp2 --without-ca-bundle --with-ca-path=/var/cache/ca-certs/anchors --with-libpsl --without-brotli --without-libidn2 --without-librtmp --without-libssh2 --disable-ldap --disable-ldaps --without-nghttp3 --without-ngtcp2 --disable-manual --disable-docs
make -j3
