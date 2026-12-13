# Security status

No Clean Linux version currently receives ongoing OS security updates. Treat the 1.0 preview as a research build. Do not use it with real credentials, personal files or production disks.

## Release blockers

- The archived base uses kernel 6.15.7. Inventory matches include sudo 1.9.15p5 ([CVE-2025-32463](https://www.sudo.ws/security/advisories/chroot_bug/)), OpenSSL 3.4.1 ([CVE-2025-15467](https://openssl-library.org/news/vulnerabilities/3.4/)) and [curl 8.14.1](https://curl.se/docs/vuln-8.14.1.html). Verify backports or replace affected builds.
- Establish maintained signed OS and browser updates and test recovery after failed updates. SU1 alone cannot maintain the base.
- The live session allows passwordless administration. Verify that installed systems have unique identities and do not inherit live privileges. Require authorization for recovery access.
- Complete the [redistribution review](THIRD_PARTY.md) for every shipped artifact.

## Reporting

Use GitHub private vulnerability reporting if enabled. If unavailable, open an issue requesting a private contact method without disclosing technical details. Keep secrets, logs containing personal data and unpublished images out of issues and pull requests.
