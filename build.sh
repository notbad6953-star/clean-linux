#!/usr/bin/env bash
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
kit=$(realpath "${3:?Supply the private Clean Linux 1.0 preview kit}")
base=$(realpath "${1:?Supply the original Clean Linux 0.2 ISO}")
target=$(realpath -m "${2:?Supply a new output ISO filename}")
[[ ! -e "$target" && ! -L "$target" ]] || exit 1
case "$target" in "$src"/*) echo "Build outside the checkout" >&2; exit 1;; esac
umask 077
case $(sha256sum "$base" | cut -d' ' -f1) in
    6a94b16453bf698caf1791c83114d6aef05761c659bbc1325c9216156f0c27d8) ;;
    *) echo "Unexpected source ISO digest" >&2; exit 1 ;;
esac
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
python3 "$src/tools/stage.py" "$kit" "$tmp/private"
xorriso -osirrox on -indev "stdio:$base" -extract /EFI/BOOT/initrd.gz "$tmp/initrd.gz" -end
chmod u+w "$tmp/initrd.gz"
mkdir "$tmp/ramdisk"
cp -a "$src/overlay" "$tmp/ramdisk/clean-edition"
cp -a "$tmp/private/overlay/." "$tmp/ramdisk/clean-edition/"
cd "$tmp/ramdisk"
mkdir -p clean-edition/etc/xdg/autostart clean-edition/usr/local/share/clean-linux/repo/{extensions,refs/{mirrors,remotes},state,tmp}
find clean-edition -type d -exec chmod 755 {} +
find clean-edition -type f -exec chmod 644 {} +
chmod 755 clean-edition/usr/local/share/clean-linux/desktop-target clean-edition/usr/local/share/clean-linux/desktops/start clean-edition/usr/local/bin/* clean-edition/usr/local/share/clean-linux/install-overlay
if [[ -n "${CLEAN_SU2_DIR:-}" ]]; then
    python3 "$src/security/su2/attach.py" "$CLEAN_SU2_DIR" clean-edition
    find clean-edition -type d -exec chmod 755 {} +
fi
python3 "$src/tools/prepare-init.py" "$tmp/private/init" init
bash -n init
python3 "$src/tools/media-password.py" "$target.password" > live.hash
echo "Live user clrlinux. Private password saved to $target.password" >&2
chmod 755 init
find init live.hash clean-edition -print0 | cpio --null -o -H newc --owner=0:0 | gzip -n >> ../initrd.gz
if [[ "${4:-}" == --initrd-only ]]; then
    mv ../initrd.gz "$target"
    exit 0
fi
xorriso -osirrox on -indev "stdio:$base" \
    -extract /EFI/efiboot.img "$tmp/efiboot.img" \
    -extract /loader/entries "$tmp/entries" \
    -extract /isolinux/isolinux.cfg "$tmp/isolinux.cfg" -end
chmod u+w "$tmp/efiboot.img" "$tmp/isolinux.cfg" "$tmp/entries/"*.conf "$tmp/initrd.gz"
entry=Clear-linux-native-6.15.7-1591.conf
sed -i '0,/MENU LABEL .*/s//MENU LABEL Clean Linux 1.0 preview/' "$tmp/isolinux.cfg"
sed -i 's/^title .*/title Clean Linux 1.0 preview/' "$tmp/entries/$entry"
mcopy -o -i ../efiboot.img "../entries/$entry" "::/loader/entries/$entry"
mcopy -o -i ../efiboot.img ../initrd.gz ::/EFI/BOOT/initrd.gz
xorriso -indev "stdio:$base" -outdev "stdio:$target" -boot_image any replay \
    -publisher "Clean Linux independent build" -application_id "Clean Linux 1.0 preview" \
    -map ../initrd.gz /EFI/BOOT/initrd.gz -map ../efiboot.img /EFI/efiboot.img \
    -map "../entries/$entry" "/loader/entries/$entry" \
    -map ../isolinux.cfg /isolinux/isolinux.cfg -commit -end
implantisomd5 --force "$target"
checkisomd5 "$target"
