# SU2 private image experiment

SU2 addresses specific archived packages. It does not provide ongoing OS updates. Keep the test image isolated. Never apply these files manually to a running system.

## Provenance and compatibility

The input hashes were checked against the Debian trixie amd64 Packages and Sources indexes from the signed 21 November 2026 InRelease. The package list is pinned for review. Check for newer security advisories before using it again.

- sudo 1.9.16p2 uses Debian revision 3+deb13u5 security patches including CVE-2025-32463, CVE-2025-32462, CVE-2026-35535 and CVE-2026-96512. The build uses PAM and static sudoers with Clear Linux's default policy directory. The live copy stays unprivileged. The installer checks hashes and runs version checks before enabling setuid on the target. Installed admin login and recovery still need testing.
- curl 8.14.1 includes security backports from Debian revision 2+deb13u7. The displayed upstream version does not encode the patch level. The build uses Clear Linux's CA directory and libpsl. Test proxy settings, HTTPS and system services before adoption.
- OpenSSL 3.5.9 uses Debian revision 1~deb13u1 with the matching legacy provider. It omits IDEA and MDC2 symbols. Compatibility with all archived clients remains unverified.
- These libraries replace files through the live overlay and the offline install hook. The original compressed filesystem and swupd packs remain unchanged. An archived bundle repair could revert replacements. Check the installed hashes before trusting a repaired system.

## Rebuild for review

Run prepare.sh by absolute path from an empty private directory. Use Debian 13 amd64 with the build tools, libssl-dev, libnghttp2-dev, libpsl-dev, zlib1g-dev and libzstd-dev. The build uses installed PAM runtime libraries and pinned PAM headers. Compare any differing compiled digests independently. Compiler options, directories and build identifiers can affect the result. The image builder rejects unreviewed bytes.

Supply the absolute path to the verified update directory through CLEAN_SU2_DIR when running build.sh. Without this variable the original source preview is built. Binaries and private kit inputs are excluded from Git. The installer checks the live copies against the manifest before copying to the offline target. No kernel or firmware changes are included.
