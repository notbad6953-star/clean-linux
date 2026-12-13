# Licensing and third-party materials

No project-wide license has been selected. Public visibility alone does not grant general permission to redistribute or modify this code. Existing third-party rights and terms continue to apply. Names of upstream projects identify compatibility or dependencies.

## Private build inputs

- The private kit adapts the [Clear Linux installer boot template](https://github.com/clearlinux/clr-installer/blob/master/iso_templates/initrd_init_template). Preserve the upstream GPLv3 terms, notices, modification history and corresponding source when preparing any future release. The adapted template is excluded here.
- The optional Firefox pack requests org.mozilla.firefox from Flathub. The original compressed base still contains a Firefox archive. Review [Mozilla's distribution policy](https://www.mozilla.org/en-US/foundation/trademarks/distribution-policy/) and the [MPL](https://www.mozilla.org/MPL/2.0/) before shipping a repackaged browser or its artwork.
- Resolve license and notice requirements for each firmware file, driver, runtime, desktop and base package. Retain matching sources, build instructions and any required relinking materials for static executables. Preserve the Expat and libpng notices with SU1.

This source snapshot excludes OS images, browser artwork, third-party archives, compiled package repositories, signing material and private Git history. Keep these exclusions in place for public branches, tags and release assets.
