# Inserted before switch_root in the private initramfs.
# Use the initramfs tools. Never execute binaries from the writable overlay here.
secure_live() {
    local root=$1 hash
    read -r hash < /live.hash || return 1
    [[ "$hash" =~ ^\$6\$[./a-zA-Z0-9]+\$[./a-zA-Z0-9]{86}$ ]] || return 1
    grep -q '^clrlinux::' "$root/etc/shadow" || return 1
    sed -i "s|^clrlinux::|clrlinux:$hash:|" "$root/etc/shadow" || return 1
    chmod 600 "$root/etc/shadow" || return 1
    sed -i 's/^wheelnopw:x:12:clrlinux$/wheelnopw:x:12:/' "$root/etc/group" || return 1
    grep -qx 'wheelnopw:x:12:' "$root/etc/group" || return 1
    printf '[daemon]\nAutomaticLoginEnable=False\n' > "$root/etc/gdm/custom.conf" || return 1
    rm -f "$root/etc/shadow-" "$root/etc/group-" "$root/etc/machine-id" \
        "$root/var/lib/dbus/machine-id" "$root/usr/bin/firefox" || return 1
    : > "$root/etc/machine-id" || return 1
    mkdir -p "$root/etc/systemd/system" || return 1
    for unit in sshd.socket sshd.service sshd@.service; do
        ln -sfn /dev/null "$root/etc/systemd/system/$unit" || return 1
    done
    chmod 0755 "$root/usr/bin/Xorg" "$root/usr/bin/sudo" || return 1
    rm -rf "$root/usr/share/firefox-stub" || return 1
}
secure_live "$root" || shell_trap "Failed to secure live login"
