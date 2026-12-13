# Contributing

Start with a small issue describing the affected profile or command, expected behavior and observed result. See [security reporting](SECURITY.md) for sensitive findings. Licensing is pending, so please discuss code contributions with the maintainer before submitting patches.

For local changes, run `bash test.sh`, stage only the intended source files and run `python3 tools/check-source.py` and `git diff --cached --check`. Review the staged diff for sensitive data and third-party material. The automated checks cannot establish ownership or detect every secret.

Keep the original private history separate. Never merge the private repository into this one or attach build kits, keys, package caches or images to an issue.
