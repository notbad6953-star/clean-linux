<img src="overlay/usr/local/share/clean-linux/alpha/clean.svg" width="72" alt="Clean Linux logo">

# Clean Linux

An independent desktop experiment built around the archived Clear Linux 43800 base. This repository contains the installer front end, Clean Linux Hello, the `cpm` package tools and build recipes for the **1.0 preview**.

> **For development only.** The base has no maintained OS update feed. Keep system experiments in disposable, isolated VMs. The [security review](SECURITY.md) explains why installation and recovery images are withheld.

**Hyprland 0.57.2** is available as an optional Wayland profile in [the development branch](https://github.com/notbad6953-star/clean-linux/pull/1), with Waybar, Foot and Fuzzel. The first source preview predates this addition. A complete Hyprland boot test is still pending.

## Explore the project

| Area | Start here |
| --- | --- |
| Installer | [Profile selection](overlay/usr/local/bin/clean-install) and [installer configuration](overlay/var/lib/clr-installer/clr-installer.yaml) |
| Desktop | [Session manager](overlay/usr/local/share/clean-linux/desktops/manage.py) and [Nix recipes](repository/desktops.nix) |
| Hello | [Welcome app and optional tools](overlay/usr/local/share/clean-linux/hello.py) |
| Packages | [cpm](overlay/usr/local/share/clean-linux/cpm.py) and [signed native packages](overlay/usr/local/share/clean-linux/alpha/native.py) |
| Gaming | [Frame time utility](repository/frames.c) and [run comparison](overlay/usr/local/share/clean-linux/alpha/compare.py) |

Firefox is available through Clean Linux Hello or `cpm install firefox` via Flathub on installed desktops. This requires internet access.

The installer defaults to KDE Plasma. Xfce, Hyprland, niri and MangoWM are also available. Each desktop requires internet access. Minimal provides an offline text login. If the desktop download fails, sign in at the console and follow the retry instructions.

GNOME is excluded from the installed session list. The regular live environment uses GDM. On QEMU standard VGA the live image starts an X11 installer after local password login instead. The kernel option `clean.safegraphics` selects that path manually. The tests exercise profile selection. Booting each desktop, GPU compatibility and Windows game performance need separate hardware validation.

## Hyprland

Choose **Hyprland** in the installer or in Clean Linux Hello. On an installed graphical system, you can also run `cpm desktop install hyprland`. Reboot and select Hyprland at login. Allow about 534 MiB of downloads and 2.13 GiB of disk space for the desktop packages, plus space for the Nix bootstrap and temporary files.

**Super + Enter** opens Foot, **Super + Space** opens Fuzzel and **Super + Shift + E** exits. Use **Super + 1–9** to switch workspaces. To customize the [defaults](overlay/usr/local/share/clean-linux/desktops/hyprland.lua), copy them to `~/.config/hypr/hyprland.lua`. The launcher leaves existing user configuration in place.

## Run the tests

Use a regular user on x86-64-v2 or newer Linux with Bash, Python 3.11+, GCC, static glibc development files OpenSSL and GnuPG. On Ubuntu 24.04 the relevant packages are `build-essential`, `python3` `openssl` and `gnupg`.

```sh
bash test.sh
```

The suite uses temporary installer profiles and a disposable signing key. It compiles Frame Stats, tests rejection of a modified catalog, installs and rolls back packages, repairs an altered file and compares synthetic frame times. Expected failures include a bad signature and a damaged package. Look for `Native package tests passed` at the end.

## Build scope

The public checkout supports the tests above. Building revised private media also requires the original Clean Linux 0.2 image and the 1.0 preview kit. Neither is published. [Build notes](BUILD.md) describe the boundary and the additional inputs.

Clean Linux is independent of Intel. See [third-party and licensing notes](THIRD_PARTY.md) and [contribution guidelines](CONTRIBUTING.md).
