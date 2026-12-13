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
