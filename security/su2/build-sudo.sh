#!/bin/bash
set -eo pipefail
grep "^00" debian/patches/series |while read -r f;do patch --batch -p1 <"debian/patches/$f";done
export CPPFLAGS="-I$PWD/../pam/usr/include -D_FORTIFY_SOURCE=3" CFLAGS="-O2 -fstack-protector-strong -fcf-protection=full -fstack-clash-protection" LDFLAGS="-L$PWD/../libs -Wl,-z,relro,-z,now,-z,noexecstack"
./configure --prefix=/usr --libexecdir=/usr/libexec/clean-security --disable-shared-libutil --enable-static-sudoers --with-pam --with-env-editor --with-ignore-dot --with-editor=/usr/bin/vim:/usr/bin/vi:/usr/bin/nano --enable-adminconf=/etc --sysconfdir=/usr/share/defaults/sudo --disable-log-client
make -j4
make check
