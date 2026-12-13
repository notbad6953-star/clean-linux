"""Install self-contained commands into an atomic user profile."""
import argparse,base64,fcntl,hashlib,json,os,re,shutil,subprocess,sys,tempfile,uuid
from pathlib import Path as P
HERE=P(__file__).resolve().parent
ROOT=P.home()/'.local/share/cpm/native'
CURRENT=ROOT/'current'
KEY=HERE.parent/'repo/clean.gpg'
def read(repo):
    # Verify exactly the bytes used by the resolver.
    data=repo.read_bytes()
    verifier=shutil.which('gpgv')
    cmd=[verifier] if verifier else ['gpg','--batch','--no-default-keyring']
    cmd+=['--keyring',str(KEY)]
    if not verifier:cmd+=['--verify']
    subprocess.run([*cmd,str(repo)+'.sig','-'],input=data,check=True)
    doc=json.loads(data)
    if doc['arch']!='x86_64' or type(doc['revision'])!=int:raise ValueError('Repository mismatch')
    for name,row in doc['packages'].items():
        if not re.fullmatch('[a-z][a-z0-9-]*',name):raise ValueError('Invalid package name')
        if row['sha256']!=hashlib.sha256(base64.b64decode(row['content'],validate=True)).hexdigest():
            raise ValueError('Corrupt package '+name)
    return doc,data
def resolve(packages,wanted):
    selected=[];visiting=set()
    def add(name):
        if name in visiting:raise ValueError('Dependency cycle at '+name)
        if name in selected:return
        if name not in packages:raise ValueError('Missing dependency '+name)
        visiting.add(name)
        for child in packages[name]['depends']:add(child)
        visiting.remove(name);selected.append(name)
    for name in sorted(wanted):add(name)
    return selected
def point(name,path):
    tmp=ROOT/('.link-'+uuid.uuid4().hex)
    tmp.symlink_to(path.name)
    os.replace(tmp,ROOT/name)
def check(profile):
    doc,_=read(profile/'repo')
    for name in resolve(doc['packages'],json.loads((profile/'wanted').read_text())):
        f=profile/'bin'/name
        if f.is_symlink() or not os.access(f,os.X_OK) or hashlib.sha256(f.read_bytes()).hexdigest()!=doc['packages'][name]['sha256']:
            raise ValueError('Damaged executable '+name)
    return doc
def main():
    p=argparse.ArgumentParser(prog='cpm native')
    p.add_argument('action',choices='list search install remove run repair update rollback verify'.split())
    p.add_argument('--repo',type=P,help='Local signed catalog with adjacent .sig')
    p.add_argument('args',nargs=argparse.REMAINDER)
    a=p.parse_args()
    ROOT.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (ROOT/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        previous=ROOT/'previous'
        if a.action=='rollback':
            if not previous.exists():raise ValueError('No previous generation')
            check(previous);old=CURRENT.resolve();point('current',previous.resolve());point('previous',old);return
        if a.action in ('verify','run'):
            if not CURRENT.exists():raise ValueError('No native generation installed')
            doc=check(CURRENT)
            if a.action=='run':
                if not a.args or a.args[0] not in resolve(doc['packages'],json.loads((CURRENT/'wanted').read_text())):raise ValueError('Unknown command')
                target=CURRENT.resolve()/'bin'/a.args[0]
                os.execv(target,[str(target),*a.args[1:]])
            print('All installed native packages verified');return
        old,wanted=0,set()
        if CURRENT.exists():
            old=read(CURRENT/'repo')[0]['revision']
            wanted=set(json.loads((CURRENT/'wanted').read_text()))
        repo=(CURRENT/'repo' if CURRENT.exists() else HERE/'native.json')
        if a.action=='update':repo=a.repo or HERE/'native.json'
        doc,data=read(repo)
        packages=doc['packages']
        if a.action in ('list','search'):
            for n in sorted(packages if a.action=='search' else resolve(packages,wanted)):
                if ' '.join(a.args).lower() in n:print(n,packages[n]['version'])
            return
        if doc['revision']<old:raise ValueError('Use rollback for older versions')
        if a.action in ('install','remove') and not a.args:raise ValueError('Specify packages')
        if a.action=='install':wanted.update(a.args)
        if a.action=='remove':
            if not set(a.args)<=wanted:raise ValueError('Only explicitly installed packages can be removed')
            wanted.difference_update(a.args)
        names=resolve(packages,wanted)
        if a.action=='remove' and set(names)&set(a.args):raise ValueError('Required by another package')
        dest=P(tempfile.mkdtemp(dir=ROOT,prefix='gen-'))
        (dest/'bin').mkdir()
        (dest/'repo').write_bytes(data)
        shutil.copyfile(str(repo)+'.sig',dest/'repo.sig')
        (dest/'wanted').write_text(json.dumps(sorted(wanted)))
        for n in names:
            target=dest/'bin'/n
            target.write_bytes(base64.b64decode(packages[n]['content']))
            target.chmod(0o755)
        check(dest)
        if CURRENT.exists() and a.action!='repair':point('previous',CURRENT.resolve())
        point('current',dest)
        print('Enabled:',', '.join(names) or 'none')
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,OSError,subprocess.CalledProcessError) as exc:sys.exit(str(exc))
