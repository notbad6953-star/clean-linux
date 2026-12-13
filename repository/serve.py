"""Serve a signed repository on loopback behind an HTTPS reverse proxy."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse

parser=argparse.ArgumentParser()
parser.add_argument("directory", type=Path)
parser.add_argument("--port", type=int, default=8800)
args=parser.parse_args()
root=args.directory.resolve(strict=True)
if not ((root/"summary.sig").is_file() or (root/"version").is_dir()):
    parser.error("Select a Flatpak export or a mixer update/www directory")
if any(p.is_symlink() for p in root.rglob("*")):
    parser.error("Use a self-contained export with no symlinks")
ThreadingHTTPServer(("127.0.0.1",args.port),
                    partial(SimpleHTTPRequestHandler,directory=str(root))).serve_forever()
