# Working with the source

Run `bash test.sh` from the checkout to exercise local components. GitHub Actions also runs `python3 tools/check-source.py` against the Git index. Neither step needs a private archive, network repository, root privileges or a release key.

## Private image reconstruction

For maintainers who already hold both verified inputs, use an isolated Linux build VM with Python 3.11+, OpenSSL, Bash, xorriso, mtools, cpio, gzip and isomd5sum. Use absolute paths and a new output filename outside the checkout.

```sh
bash build.sh /private/base-0.2.iso /private/new-preview.iso /private/Clean-Linux-1.0-preview-kit.tar.gz
```

The build checks the base digest in [build.sh](build.sh). [stage.py](tools/stage.py) checks the kit digest and copies only the regular files listed in [private-inputs.txt](tools/private-inputs.txt) to temporary storage. These include the modified upstream boot script, signed catalogs, offline packages and SU1. A digest identifies the reviewed input but cannot establish that it is safe to run.

Current builds generate a separate random login secret for each image. Read `<output>.password` locally, sign in as `clrlinux` and keep that file private. Never reuse or publish it. To test just the boot changes, use a fresh output filename ending in `.gz` and append `--initrd-only` as the fourth argument. That output requires a matching kernel and the original media.

The build adds the overlay to the initramfs and updates BIOS and EFI boot assets. A passing media checksum only confirms integrity. Keep generated media private.

## Separate build recipes

- The SU1 recipe requires the exact Expat and libpng source archives identified in [its build script](security/su1/build.sh). It covers only those libraries.
- The [OS repository recipe](repository/build-os.sh) requires a configured Mixer workspace, local RPMs, bundle definitions and a trusted certificate. The preview uses an offline archive.
- The [desktop recipes](repository/desktops.nix) require external Nix inputs. Check their provenance and update status before use.
- Rescue scripts are retained for review. New builds require the separate random recovery password before starting a root shell. This protects the console only. It cannot prevent physical tampering or replace disk encryption.

## Kernel and firmware review

The current optional package snapshot expires on 19 December 2026 at 08:11:08 UTC. Verify upstream Debian trixie-backports metadata using a trusted archive keyring. Provide InRelease, main.xz and non-free-firmware.xz from the same snapshot. The latter two are the respective binary-amd64/Packages.xz files.

```sh
python3 repository/verify-pins.py /private/snapshot /usr/share/keyrings/debian-archive-keyring.gpg
```

For a refreshed snapshot, review package versions, hashes and the matching kernel ABI before adding `--record`. Review the resulting validity.json diff. A missing or changed package fails verification. Never extend the dates by hand.

Run `python3 tools/firmware-review.py firmware.csv WHENCE review.csv` on the output from tools/media-inventory.py and the same image's WHENCE document. A notice match is evidence for review. Confirm each file's provenance, terms and required notices separately, including offline packages and early boot firmware.

## Private media transport

Once an image has been reviewed, split it outside the checkout using its trusted digest. The tool creates a new directory and verifies the ordered parts against the original digest. No files are uploaded.

```sh
python3 tools/split-media.py /private/preview.iso /private/parts "$EXPECTED_SHA256"
cd /private/parts
sha256sum -c PARTS.sha256 &&
cat preview.iso.part[0-9][0-9][0-9] > preview.iso &&
sha256sum -c ISO.sha256
```

Each part is at most 1,900 MiB. Verify the final ISO digest against an independently authenticated value. Splitting does not resolve licensing or security issues.
