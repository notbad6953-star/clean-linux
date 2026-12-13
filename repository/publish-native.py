"""Create a signed portable native repository from a directory of local binaries."""
from pathlib import Path
import json,hashlib,base64,subprocess,sys
source,out,key=sys.argv[1:]
src=Path(source)
index=json.loads((src/'index.json').read_text())
for name,row in index['packages'].items():
    data=(src/name).read_bytes()
    row.update(sha256=hashlib.sha256(data).hexdigest(),content=base64.b64encode(data).decode())
Path(out).write_text(json.dumps(index,sort_keys=True,separators=(',',':')))
subprocess.run(['gpg','--batch','--yes','--local-user',key,'--detach-sign',out],check=True)
