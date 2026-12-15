#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
a=overlay/usr/local/share/clean-linux
grep -q "password saved by the image builder" overlay/etc/issue
root=$d/live
mkdir -p "$root"/{etc/gdm,usr/bin,usr/share/firefox-stub,var/lib/dbus}
printf 'clrlinux::1:0:99999:7:::\nroot:!:::::::\n' > "$root/etc/shadow"
printf 'wheel:x:10:clrlinux\nwheelnopw:x:12:clrlinux\n' > "$root/etc/group"
touch "$root/usr/bin/"{sudo,Xorg}
chmod 4755 "$root/usr/bin/"{sudo,Xorg}
python3 tools/media-password.py "$d/secret" > "$d/live.hash"
[[ $(stat -c %a "$d/secret") == 600 ]]
sed 's|< /live.hash|< "$d/live.hash"|' tools/live-init.sh > "$d/run"
shell_trap() { exit 1; }
mkdir -p "$root/usr/lib/systemd/system"
unit=$root/usr/lib/systemd/system/pcscd.service
printf '%s\n' '[Service]' 'PrivateUsers=identity' 'ProtectHome=yes' > "$unit"
source "$d/run"
grep -qx 'PrivateUsers=yes' "$unit"
grep -qx 'ProtectHome=yes' "$unit"
cat > "$d/init.orig" <<'INIT'
    mkdir /mnt/media
    mkdir -p "$root/opt/firefox"
    mount firefox.sfs "$root/opt/firefox"
    rm -f "$root/usr/share/glib/test"
INIT
python3 tools/prepare-init.py "$d/init.orig" "$d/init"
grep -A1 '^    mount -t tmpfs .* tmpfs /mnt ' "$d/init" | grep -qx '    mkdir /mnt/media'
grep -Fxq '    rm -f "$root/usr/share/glib/test"' "$d/init"
if grep -q firefox.sfs "$d/init"; then exit 1; fi
bash -n "$d/init"
echo 'Live mount isolation and smart-card compatibility tests passed'
[[ ! -u "$root/usr/bin/Xorg" && ! -u "$root/usr/bin/sudo" ]]
[[ $(readlink "$root/etc/systemd/system/sshd.socket") == /dev/null ]]
grep -qx 'AutomaticLoginEnable=False' "$root/etc/gdm/custom.conf"
grep -Fq "clrlinux:$(cat "$d/live.hash"):" "$root/etc/shadow"
[[ ! -d "$root/usr/share/firefox-stub" ]]
printf 'invalid\n' > "$d/live.hash"
if secure_live "$root"; then exit 1; fi
mkdir -p "$root/usr/share/clear"
echo 43800 > "$root/usr/share/clear/version"
if bash "$a/secure-target" "$root" 2>/dev/null; then exit 1; fi
printf 'root:!:::::::\n' > "$root/etc/shadow"
printf 'wheel:x:10:owner\n' > "$root/etc/group"
printf 'AutomaticLoginEnable=True\n' > "$root/etc/gdm/custom.conf"
for n in 1 2; do
    target=$d/install$n
    cp -a "$root" "$target"
    echo shared > "$target/etc/machine-id"
    ln -s /etc/machine-id "$target/var/lib/dbus/machine-id"
    chmod 4755 "$target/usr/bin/Xorg"
    if [[ $n == 2 ]]; then
        mkdir -p "$target/etc/clean-linux"
        echo '{}' > "$target/etc/clean-linux/feed.json"
    fi
    bash "$a/secure-target" "$target"
    bash "$a/secure-target" "$target"
    for unit in swupd-overdue.service swupd-{update,cleanup}.{timer,service}; do
        mask=$target/etc/systemd/system/$unit
        if [[ $n == 1 ]]; then
            [[ $(readlink "$mask") == /dev/null ]]
        else
            [[ ! -L "$mask" && ! -e "$mask" ]]
        fi
    done
    for marker in "$target"/etc/clear/elf-replace-{avx512,avx2}; do
        if [[ $n == 1 ]]; then
            [[ -f "$marker" && ! -s "$marker" ]]
        else
            [[ ! -e "$marker" ]]
        fi
    done
    [[ ! -u "$target/usr/bin/Xorg" && ! -s "$target/etc/machine-id" && ! -L "$target/var/lib/dbus/machine-id" ]]
    [[ ! -s "$target/etc/gdm/custom.conf" ]]
done
ln -s "$d/outside" "$root/etc/clear"
if bash "$a/secure-target" "$root"; then exit 1; fi
[[ ! -e "$d/outside" ]]
unlink "$root/etc/clear"
mkdir -p "$d/bad/etc/systemd" "$d/bad/usr/share/clear" "$d/external"
echo 43800 > "$d/bad/usr/share/clear/version"
ln -s "$d/external" "$d/bad/etc/systemd/system"
if bash "$a/secure-target" "$d/bad"; then exit 1; fi
[[ -z $(ls -A "$d/external") ]]
echo 'Offline swupd service tests passed'
echo 'Offline CPU selection tests passed'
python3 tools/media-password.py "$d/recovery" --recovery > "$d/recovery.hash"
bash rescue/authenticate "$d/recovery.hash" < "$d/recovery"
if bash rescue/authenticate "$d/recovery.hash" <<< wrong; then exit 1; fi
if bash rescue/authenticate "$d/no-such-file" </dev/null 2>/dev/null; then exit 1; fi
python3 -B - "$d" <<'PY'
import hashlib, runpy, sys
from pathlib import Path
import json
kernel = runpy.run_path('overlay/usr/local/share/clean-linux/alpha/kernel.py')
record = json.loads((kernel['here'] / 'validity.json').read_text())
kernel['verify_snapshot'](record['start'])
for when in (record['start'] - 1, record['end']):
    try:
        kernel['verify_snapshot'](when)
    except ValueError:
        pass
    else:
        raise AssertionError('Expired or future snapshot accepted')
d = Path(sys.argv[1])
split = runpy.run_path('tools/split-media.py')['split']
for length in (1, 13, 26, 37, 1050000):
    image = d / 'sample.iso'
    image.write_bytes(b'x' * length)
    digest = hashlib.sha256(image.read_bytes()).hexdigest()
    parts = d / str(length)
    limit = 13 if length < 100 else 1048801
    split(image, parts, digest, limit)
    pieces = sorted(parts.glob('*.part*'))
    assert all(p.stat().st_size <= limit for p in pieces)
    assert b''.join(p.read_bytes() for p in pieces) == image.read_bytes()
try:
    split(image, d/'invalid', '0'*64)
except ValueError:
    assert not (d/'invalid').exists()
else:
    raise AssertionError('Accepted incorrect hash')
PY
echo 'Media hardening tests passed'
# Exercise the hardware selector without relying on the CI machine's actual GPU.
mkdir -p "$d/pci/slot"
: > "$d/cmdline"
sed -e 's|/sys/bus/pci/devices|"$d/pci"|g' -e 's|/proc/cmdline|"$d/cmdline"|g' -n -e '/^safe_graphics()/,/^}/p' tools/live-init.sh > "$d/graphics"
source "$d/graphics"
mkdir -p "$d/vm/etc/systemd/system"
echo 0x8086 > "$d/pci/slot/vendor"
echo 0x1111 > "$d/pci/slot/device"
safe_graphics "$d/vm"
[[ ! -e "$d/vm/etc/issue" ]]
[[ ! -e "$d/vm/etc/systemd/system/clean-schemas.service" ]]
echo 0x1234 > "$d/pci/slot/vendor"
safe_graphics "$d/vm"
[[ $(readlink "$d/vm/etc/systemd/system/gdm.service") == /dev/null ]]
grep -q 'tty1' "$d/vm/etc/profile.d/clean-live.sh"
grep -Fxq 'ExecStart=/usr/bin/glib-compile-schemas /usr/share/glib-2.0/schemas' "$d/vm/etc/systemd/system/clean-schemas.service"
[[ $(readlink "$d/vm/etc/systemd/system/multi-user.target.wants/clean-schemas.service") == ../clean-schemas.service ]]
bash -n "$d/vm/etc/profile.d/clean-live.sh"
for f in security/su2/*.sh "$a/apply-su2" overlay/usr/local/bin/clean-live; do bash -n "$f"; done
if python3 security/su2/attach.py "$d/vm" "$d/vm" 2>/dev/null; then exit 1; fi
echo 'Basic graphics selection and missing SU2 payload rejection passed'
