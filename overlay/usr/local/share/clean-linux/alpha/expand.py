import subprocess,sys
from pathlib import Path
def expand(root):
    for p in root.rglob('*.ko.xz'):
        if p.is_symlink(): raise ValueError('Unexpected symlink')
        p.with_suffix('').write_bytes(subprocess.check_output(["xz","-dc","--",p]))
        p.unlink()
if __name__=='__main__':expand(Path(sys.argv[1]))
