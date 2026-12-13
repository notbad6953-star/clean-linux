from pathlib import Path
import base64,subprocess
def symbols(p):
    lines=subprocess.check_output(['nm','-D','--defined-only',str(p)],text=True).splitlines()
    return {s.split()[-1].split('@@')[0] for s in lines}
data={}
for name in ('libpng16.so.16','libexpat.so.1'):
    p=Path('built')/name
    missing=symbols(Path('base/usr/lib64')/name)-symbols(p)
    if missing: raise RuntimeError(missing)
    data[name]=base64.b64encode(p.read_bytes()).decode()
Path('release').mkdir(exist_ok=True)
Path('release/SU1.py').write_text(Path('installer.py.in').read_text().replace('@PAYLOAD@',repr(data)))
