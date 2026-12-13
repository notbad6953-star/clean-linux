# Clean Linux release check · 13 December 2026

**Hold the ISO.** The only complete preview image is older than the code reviewed. The updated boot archive cannot be used alone as installation media.

## Existing Clean-Linux-1.0-preview.iso

4,644,929,536 bytes. SHA-256 `fba17f05cf310b4f5df4273380cb898993724c769f625263d9e9bd5a0c7ff745`. Recorded checksum, signature with the supplied project key and embedded media integrity check passed. These checks establish consistency with the preview. The installer extracted from the ISO offers GNOME and lacks Hyprland. The image includes firefox.sfs.

## Development branch

[PR #1](https://github.com/notbad6953-star/clean-linux/pull/1) at `ed22ca7985b693bebe1b4d313de5bfa63996650b` remains unmerged. Both GitHub checks passed. Fresh clone checks passed for Git integrity, whitespace, source boundaries, secret scanning, desktop selection, mocked Hyprland startup, native package signature enforcement, rollback, repair, media hardening and splitting. The GTK chooser was exercised under Xvfb with Minimal, Plasma, Xfce, Hyprland, Niri and MangoWM. Nix resolved Hyprland 0.57.2 in a dry run. Signed Debian metadata for optional packages was checked and expires on 19 December 2026.

The rebuilt initramfs passed shell syntax and overlay comparisons for the installer and Hyprland files. Verified the live password hash, automatic login setting, SSH socket handling and absence of the Firefox overlay. SU1.py and native.json signatures verified against project key `92739A6ABCB3C1BCAF61EE46AC368941E0F47038`. Available storage was insufficient for a replacement ISO and full desktop installation.

## Required before publication

1. Establish maintained security fixes for the archived Clear Linux 43800 base. Verify patch status for sudo 1.9.15p5, OpenSSL 3.4.1 and curl 8.14.1. Version matches alone do not establish vulnerability.
2. Resolve ten firmware licensing entries, copyright notices, corresponding source availability and Firefox 141 in the base. Removing the separate Firefox overlay does not clear the base.
3. Investigate the earlier low-memory QEMU GNOME Shell crash in Mesa. The live session still uses GNOME. Retest with recommended memory and confirm graphical login.
4. Build a complete image from the reviewed commit. Boot that exact image, install to a disposable disk, reboot and verify each advertised desktop, including Hyprland on Wayland. Check GPU acceleration and X11 sessions on supported hardware.
5. Repeat integrity and redistribution checks on final bytes, sign checksums, split into GitHub-compatible assets below 2 GiB each and verify reassembly before publishing.
