"""Attach a reviewed update to a fresh private initramfs tree."""
from pathlib import Path
import hashlib, shutil, sys

links = {
    'usr/lib64/libcurl.so.4': 'libcurl.so.4.8.0',
    'usr/lib/ssl/certs': '/var/cache/ca-certs/anchors',
    'usr/lib/ssl/cert.pem': '/var/cache/ca-certs/anchors/ca-certificates.crt',
    'usr/lib/ssl/openssl.cnf': '/usr/share/defaults/ssl/openssl.cnf',
}
def attach(source, target):
    manifest = Path(__file__).with_name('payload.txt')
    for row in manifest.read_text().splitlines():
        digest, name = row.split()
        path = source / name
        if path.resolve() != path or not path.is_file():
            raise SystemExit('Missing or linked input ' + name)
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise SystemExit('Unexpected digest for ' + name)
        dest = target / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as out:
            out.write(data)
        dest.chmod(0o644 if name.startswith('usr/share/') else 0o755)
    for name, value in links.items():
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(value)
    shutil.copyfile(manifest, target / 'usr/local/share/clean-linux/su2.sha256')

if __name__ == '__main__':
    attach(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]).resolve(strict=True))
