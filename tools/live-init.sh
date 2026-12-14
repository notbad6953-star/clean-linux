# Inserted before switch_root in the private initramfs.
# Use the initramfs tools. Never execute binaries from the writable overlay here.
secure_live() {
    local root=$1 hash unit
    # systemd 255 accepts a boolean here. Only edit the volatile live overlay.
    unit="$root/usr/lib/systemd/system/pcscd.service"
    if [[ -f "$unit" && ! -L "$unit" ]] && grep -qx 'PrivateUsers=identity' "$unit"; then
        sed -i 's/^PrivateUsers=identity$/PrivateUsers=yes/' "$unit" || return 1
    fi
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

# QEMU standard VGA has no accelerated render node. Avoid the broken
# GNOME/Mesa greeter on that device alone, or on explicit boot request.
safe_graphics() {
    local root=$1 pci requested=0
    grep -qw clean.safegraphics /proc/cmdline && requested=1
    for pci in /sys/bus/pci/devices/*; do
        [[ -r "$pci/vendor" && -r "$pci/device" ]] || continue
        grep -qx 0x1234 "$pci/vendor" && grep -qx 0x1111 "$pci/device" && requested=1
    done
    [[ $requested == 1 ]] || return 0
    mkdir -p "$root/etc/profile.d" "$root/etc/X11/xorg.conf.d" || return 1
    ln -sfn /usr/lib/systemd/system/multi-user.target "$root/etc/systemd/system/default.target" || return 1
    ln -sfn /dev/null "$root/etc/systemd/system/gdm.service" || return 1
    # pkexec drops per-user GSettings overrides. Populate the live overlay
    # from trusted system schemas before the console login starts.
    mkdir -p "$root/etc/systemd/system/multi-user.target.wants" || return 1
    printf '%s\n' '[Unit]' 'Description=Prepare live installer settings' 'Before=getty@tty1.service' '[Service]' 'Type=oneshot' 'ExecStart=/usr/bin/glib-compile-schemas /usr/share/glib-2.0/schemas' > "$root/etc/systemd/system/clean-schemas.service" || return 1
    ln -sfn ../clean-schemas.service "$root/etc/systemd/system/multi-user.target.wants/clean-schemas.service" || return 1
    printf '%s\n' 'Section "Device"' ' Identifier "Virtual VGA"' ' Driver "modesetting"' ' Option "AccelMethod" "none"' 'EndSection' > "$root/etc/X11/xorg.conf.d/10-clean.conf" || return 1
    printf '%s\n' 'Clean Linux live installer · basic graphics' 'Sign in on tty1 as clrlinux with the private media password.' 'The installer will open after login. Run clean-live to reopen it.' > "$root/etc/issue" || return 1
    printf '%s\n' 'if [ "$USER" = clrlinux ] && [ "$(tty)" = /dev/tty1 ] && [ -z "$DISPLAY" ]; then /usr/local/bin/clean-live; fi' > "$root/etc/profile.d/clean-live.sh" || return 1
}
safe_graphics "$root" || shell_trap "Failed to configure live graphics"
