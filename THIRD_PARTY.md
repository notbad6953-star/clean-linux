# Licensing and third-party materials

No project-wide license has been selected. Public visibility alone does not grant general permission to redistribute or modify this code. Existing third-party rights and terms continue to apply. Names of upstream projects identify compatibility or dependencies.

## Private build inputs

- The private kit adapts the [Clear Linux installer boot template](https://github.com/clearlinux/clr-installer/blob/master/iso_templates/initrd_init_template). Preserve the upstream GPLv3 terms, notices, modification history and corresponding source when preparing any future release. The adapted template is excluded here.
- The optional Firefox pack requests org.mozilla.firefox from Flathub. The original compressed base still contains a Firefox archive. Review [Mozilla's distribution policy](https://www.mozilla.org/en-US/foundation/trademarks/distribution-policy/) and the [MPL](https://www.mozilla.org/MPL/2.0/) before shipping a repackaged browser or its artwork.
- Resolve license and notice requirements for each firmware file, driver, runtime, desktop and base package. Retain matching sources, build instructions and any required relinking materials for static executables. Preserve the Expat and libpng notices with SU1.

This source snapshot excludes OS images, browser artwork, third-party archives, compiled package repositories, signing material and private Git history. Keep these exclusions in place for public branches, tags and release assets.

## Historical build references

These archived Clear Linux package recipes are starting points for collecting sources. They do not prove that the ISO binaries were built from these exact commits. Preserve matching upstream tarballs, patches, configuration, notices and build scripts before shipping binaries.

| Component | Recipe version | Pinned recipe |
| --- | --- | --- |
| sudo | 1.9.15p5-100 | [sudo.spec](https://github.com/clearlinux-pkgs/sudo/blob/60ef8d2a648618342a699654f49367d80fe558af/sudo.spec) |
| openssl | 3.4.1-134 | [openssl.spec](https://github.com/clearlinux-pkgs/openssl/blob/d22b6fa57de31131486250ee30429725d2efa656/openssl.spec) |
| curl | 8.14.1-175 | [curl.spec](https://github.com/clearlinux-pkgs/curl/blob/069c50c7d720d376c311dfd9801e207c861fb4c8/curl.spec) |
| linux | 6.15.7-1591 | [linux.spec](https://github.com/clearlinux-pkgs/linux/blob/28a3ee463a4fa45204c5246066ad50dc3d8e66de/linux.spec) |
| clr-installer | 2.7.16-119 | [clr-installer.spec](https://github.com/clearlinux-pkgs/clr-installer/blob/1d1759463784625042d24ca6ee0522b55b00d0dc/clr-installer.spec) |
| linux-firmware | 20250509-240 | [linux-firmware.spec](https://github.com/clearlinux-pkgs/linux-firmware/blob/2f71d6c8371d33cdbfc58062257284f99eddc425/linux-firmware.spec) |
| sof-bin | 2025.05-24 | [sof-bin.spec](https://github.com/clearlinux-pkgs/sof-bin/blob/0318ef0687e8ee9334d98a26830364f199dc4109/sof-bin.spec) |

The [installer template at 2.7.16](https://github.com/clearlinux/clr-installer/blob/2.7.16/iso_templates/initrd_init_template) has Git blob ID `68674217d2229cec3dc0b58508ec611a9f05a660`. It matches the upstream comparison copy byte for byte. The private adaptation changes the branding, module list, media check option, progress display, archive permissions, graphics setup and live overlay. Subsequent changes remove the separate browser mount and restrict live access. The GPLv3 text in the installer notices has SHA-256 `1b3782ccad7b8614100cda30d3faf42fc39f2e97932908c543005053b654ca68`.

### Firmware triage for the original private preview

The reviewed live filesystem contains 3,746 regular firmware files. The WHENCE comparison found 2,734 single section notices, 359 multiple-notice cases and 10 entries marked unknown. Of the remaining files, 340 have Sound Open Firmware paths, 129 have Intel microcode paths and 174 have no identified match. Path leads require verification. Even a single notice can impose conditions. Keep the original WHENCE file and all applicable vendor notices. Inventory the early boot and offline archives separately.

### File content verification

For the same 43800 live root, decompressed SHA-256 values matched upstream content for all 3,746 regular files in `/usr/lib/firmware`. Comparison used filenames and content hashes for linux-firmware, Intel microcode and wireless-regdb, and content hashes for audio files. The archived recipe hashes matched the downloaded archives. This does not cover symlinks, initramfs copies, early microcode, the installer cache or optional downloads.

| Upstream release | File matches |
| --- | ---: |
| linux-firmware 20250509 | 3,149 |
| Sound Open Firmware 2025.05 | 464 |
| Intel microcode 20250512 | 129 |
| Intel sound-open-firmware-binaries v1.1-apl | 2 |
| [wireless-regdb 2023.09.01](https://github.com/clearlinux-pkgs/wireless-regdb-master/blob/23ce0d9db4ab84a534ff8ee23ea805cfc95ae8a0/wireless-regdb-master.spec) | 2 |

**Keep media private.** Identical hashes establish file provenance only. Check vendor conditions and include notices. Remove the following files from every distribution layer or establish redistribution rights before release. WHENCE marks their terms unknown.

```text
acenic/tg1.bin
acenic/tg2.bin
lgs8g75.fw
mts_mt9234mu.fw
mts_mt9234zba.fw
myricom/lanai.bin
qlogic/isp1000.bin
sun/cassini.bin
ttusb-budget/dspbootcode.bin
vicam/firmware.fw
```

The following SHA-256 values identify reviewed upstream inputs. Verify signatures and build provenance independently before using them.

```text
f4901727830c295a10145d0547b3161c92d8e17220ddea22c5ad95a4c038420d  2.7.16.tar.gz
6766ada7101d292b42b8b15681120acd68effa4a9660935853cf6d61f0d984d4  curl-8.14.1.tar.gz
d990e2b1ed2aaf5d4d3bad2e3623710255ca5e62a6540e85193cc00d19d02b70  linux-firmware-20250509.tar.gz
041af7d2f5791a47c1e914abd7d6255de4d4fc61b0f8e49ada6ee7014bcc3614  microcode-20250512.tar.gz
b410baf672f2351e2b24dd783fbb421173cd5a7f861f5b66052ade9709192b41  v1.1-apl.tar.gz
3507dd105b0a0e1101bd43d294472fccf853429a259a5fa7c67467bba318f8e9  linux-6.15.7.tar.xz
002a2d6b30b58bf4bea46c43bdd96365aaf8daa6c428782aa4feee06da197df3  openssl-3.4.1.tar.gz
e2f2603b0d38c7cbdb1672901863fbf84b4db4921f405952a236915cb8a86bcc  sof-bin-2025.05.tar.gz
558d10b9a1991fb3b9fa7fa7b07ec4405b7aefb5b3cb0b0871dbc81e3a88e558  sudo-1.9.15p5.tar.gz
77b22a854bd2a3315532972f57988b48d6e79b3317f212363fca9471224e5274  wireless-regdb-master-2023-09-01.tar.gz
```
