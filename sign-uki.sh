#!/bin/bash
# Local signing only. Neither generates keys nor modifies firmware.
set -euo pipefail
if [ "$#" != 7 ]; then echo 'Usage: sign-uki.sh kernel initrd cmdline-file os-release key.pem cert.pem new.efi'; exit 2; fi
test ! -e "$7"
test -s "$1" && test -s "$2" && test -s "$3" && test -s "$4"
ukify build --stub="${STUB:-/usr/lib/systemd/boot/efi/linuxx64.efi.stub}" --linux="$1" --initrd="$2" --cmdline="@$3" --os-release="@$4" --secureboot-private-key="$5" --secureboot-certificate="$6" --output="$7"
sbverify --cert "$6" "$7"
