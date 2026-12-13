#!/bin/bash
set -euo pipefail
echo 'b3e3fcbb629e4d357a9cc0af5b146b85959bcf1cefe87e529d2c0a9234be737f  expat.tar.gz
2540302a1844ad2b2b501977abecfa850f265f97b78f065a712ab4074a89f5b5  png.tar.gz' | sha256sum -c -
export CFLAGS="-O2 -march=x86-64-v2 -mtune=generic -fstack-protector-strong -fstack-clash-protection -fcf-protection=full -D_FORTIFY_SOURCE=3"
export LDFLAGS="-Wl,-z,relro,-z,now,-z,noexecstack"
tar xf expat.tar.gz
tar xf png.tar.gz
(cd expat-2.11.0; ./configure --disable-static --without-docbook --without-xmlwf; make -j3; make -j3 check)
(cd libpng-1.6.59; ./configure --disable-static; make -j3; make -j3 check)
mkdir -p built
cp -L expat-*/lib/.libs/libexpat.so.1 libpng-*/.libs/libpng16.so.16 built/
strip --strip-unneeded built/*
