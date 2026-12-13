#!/usr/bin/env bash
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
kit=$(realpath "${3:?Supply the private Clean Linux 1.0 preview kit}")
base=$(realpath "${1:?Supply the original Clean Linux 0.2 ISO}")
target=$(realpath -m "${2:?Supply a new output ISO filename}")
[[ ! -e "$target" ]] || exit 1
case $(sha256sum "$base" | cut -d' ' -f1) in
    6a94b16453bf698caf1791c83114d6aef05761c659bbc1325c9216156f0c27d8) ;;
    *) echo "Unexpected source ISO digest" >&2; exit 1 ;;
esac
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
python3 "$src/tools/stage.py" "$kit" "$tmp/private"
xorriso -osirrox on -indev "stdio:$base" \
    -extract /EFI/BOOT/initrd.gz "$tmp/initrd.gz" \
    -extract /EFI/efiboot.img "$tmp/efiboot.img" \
    -extract /loader/entries "$tmp/entries" \
    -extract /isolinux/isolinux.cfg "$tmp/isolinux.cfg" -end
chmod u+w "$tmp/efiboot.img" "$tmp/isolinux.cfg" "$tmp/entries/"*.conf "$tmp/initrd.gz"
entry=Clear-linux-native-6.15.7-1591.conf
sed -i '0,/MENU LABEL .*/s//MENU LABEL Clean Linux 1.0 preview/' "$tmp/isolinux.cfg"
sed -i 's/^title .*/title Clean Linux 1.0 preview/' "$tmp/entries/$entry"
mkdir "$tmp/ramdisk"
cp -a "$src/overlay" "$tmp/ramdisk/clean-edition"
cp -a "$tmp/private/overlay/." "$tmp/ramdisk/clean-edition/"
cd "$tmp/ramdisk"
mkdir -p clean-edition/etc/xdg/autostart clean-edition/usr/local/share/clean-linux/repo/{extensions,refs/{mirrors,remotes},state,tmp}
find clean-edition -type d -exec chmod 755 {} +
find clean-edition -type f -exec chmod 644 {} +
chmod 755 clean-edition/usr/local/share/clean-linux/desktop-target clean-edition/usr/local/share/clean-linux/desktops/start clean-edition/usr/local/bin/* clean-edition/usr/local/share/clean-linux/install-overlay
cp "$tmp/private/init" init
chmod 755 init
find init clean-edition -print0 | cpio --null -o -H newc --owner=0:0 | gzip -n >> ../initrd.gz
mcopy -o -i ../efiboot.img "../entries/$entry" "::/loader/entries/$entry"
mcopy -o -i ../efiboot.img ../initrd.gz ::/EFI/BOOT/initrd.gz
xorriso -indev "stdio:$base" -outdev "stdio:$target" -boot_image any replay \
    -publisher "Clean Linux independent build" -application_id "Clean Linux 1.0 preview" \
    -map "$tmp/private/firefox.sfs" /images/firefox.sfs \
    -map ../initrd.gz /EFI/BOOT/initrd.gz -map ../efiboot.img /EFI/efiboot.img \
    -map "../entries/$entry" "/loader/entries/$entry" \
    -map ../isolinux.cfg /isolinux/isolinux.cfg -commit -end
implantisomd5 --force "$target"
checkisomd5 "$target"
