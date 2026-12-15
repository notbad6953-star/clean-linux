"""Generate a unique, high entropy password per private build."""
import hashlib
import os
from pathlib import Path
import secrets
import subprocess
import sys

target = Path(sys.argv[1])
password = secrets.token_urlsafe(24)
encoded = subprocess.check_output(
    ["openssl", "passwd", "-6", "-stdin"], input=password+"\n", text=True
)
if not encoded.startswith("$6$"):
    sys.exit("Cannot generate password verifier")
with os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as out:
    out.write(password+"\n")
if sys.argv[2:] == ["--recovery"]:
    print(hashlib.sha256(password.encode()).hexdigest())
else:
    sys.stdout.write(encoded)
