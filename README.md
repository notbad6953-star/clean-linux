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

The installer offers GNOME, KDE Plasma, Xfce, niri, MangoWM and a minimal profile. The tests exercise profile selection. Booting each desktop, GPU compatibility and Windows game performance need separate hardware validation.

## Run the tests

Use a regular user on x86-64-v2 or newer Linux with Bash, Python 3.11+, GCC, static glibc development files and GnuPG. On Ubuntu 24.04 the relevant packages are `build-essential`, `python3` and `gnupg`.

```sh
bash test.sh
```

The suite uses temporary installer profiles and a disposable signing key. It compiles Frame Stats, tests rejection of a modified catalog, installs and rolls back packages, repairs an altered file and compares synthetic frame times. Expected failures include a bad signature and a damaged package. Look for `Native package tests passed` at the end.

## Build scope

The public checkout supports the tests above. Recreating the private ISO also requires the original Clean Linux 0.2 image and the 1.0 preview kit. Neither is published. [Build notes](BUILD.md) describe the boundary and the additional inputs.

Clean Linux is independent of Intel. See [third-party and licensing notes](THIRD_PARTY.md) and [contribution guidelines](CONTRIBUTING.md).
