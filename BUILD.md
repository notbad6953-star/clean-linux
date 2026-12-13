# Working with the source

Run `bash test.sh` from the checkout to exercise local components. GitHub Actions also runs `python3 tools/check-source.py` against the Git index. Neither step needs a private archive, network repository, root privileges or a release key.

## Private image reconstruction

For maintainers who already hold both verified inputs, use an isolated Linux build VM with Python 3.11+, Bash, xorriso, mtools, cpio, gzip and isomd5sum. Use absolute paths and a new output filename outside the checkout.

```sh
bash build.sh /private/base-0.2.iso /private/new-preview.iso /private/Clean-Linux-1.0-preview-kit.tar.gz
```

The build checks the base digest in [build.sh](build.sh). [stage.py](tools/stage.py) checks the kit digest and copies only the regular files listed in [private-inputs.txt](tools/private-inputs.txt) to temporary storage. These include the modified upstream boot script, browser filesystem, signed catalogs, offline packages and SU1. A digest identifies the reviewed input but cannot establish that it is safe to run.

The build adds the overlay to the initramfs and updates BIOS and EFI boot assets. A passing media checksum only confirms integrity. Keep generated media private.

## Separate build recipes

- The SU1 recipe requires the exact Expat and libpng source archives identified in [its build script](security/su1/build.sh). It covers only those libraries.
- The [OS repository recipe](repository/build-os.sh) requires a configured Mixer workspace, local RPMs, bundle definitions and a trusted certificate. The preview uses an offline archive.
- The [desktop recipes](repository/desktops.nix) require external Nix inputs. Check their provenance and update status before use.
- Rescue scripts are retained for review. The resulting console grants unrestricted root access.
