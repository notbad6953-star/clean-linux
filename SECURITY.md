# Security status

No Clean Linux version currently receives ongoing OS security updates. Treat the 1.0 preview as a research build. Do not use it with real credentials, personal files or production disks.

## Changes since Preview 1

These changes apply to new builds only. Old images still have the original risks.

- A random password per build replaces automatic graphical login. The live user leaves wheelnopw. The live SSH socket and services are masked. Live sudo and Xorg lose setuid privileges. Profile saving uses polkit. The installer refuses detected live account carryover and clears cloned machine IDs. Installed Xorg runs without setuid.
- Recovery builds require a separate high-entropy password before launching a shell. The existing recovery image remains unsafe.
- Firefox installation moves to Flathub. The added browser image and its artwork are excluded. The old stub is hidden at runtime. It is still in the underlying archive and needs removal before redistribution.
- Optional kernel and firmware downloads check the signed snapshot's recorded time window and package index digest. This does not update the default kernel.

## Private SU2 experiment

See [the SU2 build notes](security/su2/README.md) for the optional pinned sudo, curl and OpenSSL changes. The findings below still apply to the original base and the published preview tag. The new binaries require installed-system testing.

## Release blockers

- The archived base uses kernel 6.15.7. Inventory matches include sudo 1.9.15p5 ([CVE-2025-32463](https://www.sudo.ws/security/advisories/chroot_bug/)), OpenSSL 3.4.1 ([CVE-2025-15467](https://openssl-library.org/news/vulnerabilities/3.4/)) and [curl 8.14.1](https://curl.se/docs/vuln-8.14.1.html). Verify backports or replace affected builds.
- Establish maintained signed OS and browser updates and test recovery after failed updates. SU1 alone cannot maintain the base.
- Boot two complete installations and verify unique identities and normal administrator access. Validate graphical login, polkit, X11, Wayland, hardware support and recovery on rebuilt media. Installed sudo still requires a verified fix.
- Complete the [redistribution review](THIRD_PARTY.md) for every shipped artifact.

## Reporting

Use GitHub private vulnerability reporting if enabled. If unavailable, open an issue requesting a private contact method without disclosing technical details. Keep secrets, logs containing personal data and unpublished images out of issues and pull requests.
