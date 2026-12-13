import argparse, fcntl, hashlib, json, os, shutil, subprocess, tempfile
from pathlib import Path as P
base=P(__file__).resolve().parent
paths=json.loads((base/'paths.json').read_text())
names={'plasma':('KDE Plasma','KDE','startplasma-wayland'),'xfce':('XFCE','XFCE','startxfce4'),
       'hyprland':('Hyprland','Hyprland','start-hyprland'),
       'mango':('MangoWM','mango;wlroots','mango'),'niri':('Niri','niri','niri')}
nix=P('/nix')
exe=nix/'store/xlg2s2hdngc2gjb6kfwac1g7b4q2pcg5-nix-2.28.3/bin/nix'
def session(k):
    folder='xsessions' if k=='xfce' else 'wayland-sessions'
    return P('/usr/share')/folder/('clean-'+k+'.desktop')
def call(*args,**kw):
    subprocess.run(args,check=True,**kw)
def bootstrap():
    if nix.is_symlink() or (nix.exists() and (nix.stat().st_uid or nix.stat().st_mode & 0o022 or not (nix/'.clean-desktops').is_file())):
        raise SystemExit('An existing /nix belongs to another installation. Leaving it intact.')
    if exe.exists() and (nix/'.ready').exists(): return
    with tempfile.TemporaryDirectory(dir='/var/tmp') as tmp:
        tar=P(tmp)/'nix.tar.xz'
        call('curl','-fL','--proto','=https','--retry','3','-o',tar,'https://releases.nixos.org/nix/nix-2.28.3/nix-2.28.3-x86_64-linux.tar.xz')
        if hashlib.sha256(tar.read_bytes()).hexdigest()!='85d1847d06d5d56167796d3f61cd992908de84584db3e700da031a782b59ea22':
            raise SystemExit('Unexpected Nix bootstrap digest')
        nix.mkdir(exist_ok=True)
        (nix/'.clean-desktops').touch()
        call('tar','-xJf',tar,'--no-same-owner','--strip-components=1','-C',nix,'nix-2.28.3-x86_64-linux/store','nix-2.28.3-x86_64-linux/.reginfo')
        (nix/'var/nix').mkdir(parents=True,exist_ok=True)
        with (nix/'.reginfo').open('rb') as f: call(exe.with_name('nix-store'),'--load-db',stdin=f)
        (nix/'.ready').touch()
def integration(k,remove=False):
    # Export only session-specific systemd and D-Bus entries, leaving vendor files intact.
    if k == 'hyprland':
        prefixes = ('hyprland-', 'hyprpolkitagent.', 'org.hyprland.', 'xdg-desktop-portal-hyprland.', 'org.freedesktop.impl.portal.desktop.hyprland.')
    elif k in ('plasma','xfce'):
        prefixes = ('plasma-','kde-','org.kde.','org.xfce.','xfce','xfconf','thunar')
    else:
        return
    for root in map(P, paths[k]):
        for d in ['share/systemd/user','lib/systemd/user','share/dbus-1/services']:
            for src in (root/d).glob('*'):
                if not src.is_file() or not src.name.lower().startswith(prefixes):continue
                rel='dbus-1/services' if 'dbus-1' in d else 'systemd/user'
                dest=P('/usr/local/share')/rel/src.name
                if remove:
                    if dest.is_symlink() and dest.readlink()==src:dest.unlink()
                elif not os.path.lexists(dest) and not (P('/usr/share')/rel/src.name).exists():
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    dest.symlink_to(src)
def register(k):
    label,ids,command=names[k]
    if not any(os.access(P(p)/'bin'/command,os.X_OK) for p in paths[k]):
        raise SystemExit('Missing '+command)
    integration(k)
    dest=session(k)
    dest.parent.mkdir(parents=True,exist_ok=True)
    text=f"""[Desktop Entry]
Name={label}
Comment={label} session
Type=Application
DesktopNames={ids};
TryExec={base}/start
Exec={base}/start {k}
"""
    with tempfile.NamedTemporaryFile(mode='w',dir=dest.parent,delete=False) as f:
        f.write(text)
        os.fchmod(f.fileno(),0o644)
    os.replace(f.name,dest)
def download(refs):
    os.umask(0o022)
    proxy={k:v for k,v in os.environ.items() if k.lower() in ('https_proxy','no_proxy')}
    os.environ.clear()
    os.environ.update(proxy)
    os.environ.update(PATH='/usr/local/bin:/usr/bin:/bin', HOME='/root',NIX_CONFIG='build-users-group =\nexperimental-features = nix-command\nrequire-sigs = true\nmax-jobs = 0')
    for ca in ['/var/cache/ca-certs/anchors/ca-certificates.crt','/etc/ssl/certs/ca-certificates.crt','/usr/share/ca-certs/.prebuilt-store/anchors/ca-certificates.crt']:
        if P(ca).is_file():
            os.environ['NIX_SSL_CERT_FILE']=ca
            os.environ['CURL_CA_BUNDLE']=ca
            break
    print('Downloading signed packages. This may take several minutes.',flush=True)
    bootstrap()
    if subprocess.run([exe.with_name('nix-store'),'--check-validity',*refs],stderr=subprocess.DEVNULL).returncode:
        call(exe,'copy','--from','https://cache.nixos.org',*refs)
    call(exe.with_name('nix-store'),'--check-validity',*refs)

def resume_graphical_login(root):
    # Only undo the text login forced by a failed desktop download.
    marker = root/'etc/issue.d/clean-desktop.issue'
    if not marker.is_file():
        return
    link = root/'etc/systemd/system/default.target'
    if link.is_symlink() and link.readlink() == P('/usr/lib/systemd/system/multi-user.target'):
        tmp = link.with_name('.clean-graphical.target')
        tmp.symlink_to('/usr/lib/systemd/system/graphical.target')
        tmp.replace(link)
    marker.unlink()


def main():
    p=argparse.ArgumentParser(prog='cpm desktop')
    p.add_argument('action',choices=['install','remove','list','help'],default='list',nargs='?')
    p.add_argument('desktop',choices=[*names,'mangowm'],nargs='?')
    args=p.parse_args()
    if args.action=='help':p.print_help();return
    if args.action=='list':
        for k,(name,*_) in names.items(): print(k,name,'enabled' if session(k).exists() else 'available')
        return
    if not args.desktop:p.error('select a desktop')
    k='mango' if args.desktop=='mangowm' else args.desktop
    if os.getuid()!=0:raise SystemExit('Administrator access required')
    os.umask(0o022)
    lock=os.open('/run/clean-desktops.lock',os.O_RDWR|os.O_CREAT,0o600)
    fcntl.flock(lock,fcntl.LOCK_EX)
    if args.action=='remove':
        if session(k).exists() and not any(session(other).exists() for other in names if other != k):
            raise SystemExit('Install another desktop before disabling your last session.')
        session(k).unlink(missing_ok=True)
        integration(k,True)
        print('Disabled. Downloaded packages are retained for reuse.')
        return
    download(paths[k])
    register(k)
    resume_graphical_login(P('/'))
    print('Installed. Reboot, select your account and use the gear menu before signing in.')
if __name__=='__main__':
    try: main()
    except subprocess.CalledProcessError as e:
        raise SystemExit(f'{e.cmd[0]} failed. Check connectivity and disk space, then retry.')
