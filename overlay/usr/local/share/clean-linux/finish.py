import configparser,os,re,sys
from pathlib import Path
def set_session(root,key):
    if key not in ('plasma','niri','hyprland','mango','xfce'):raise ValueError(key)
    session='clean-'+key
    where='xsessions' if key=='xfce' else 'wayland-sessions'
    if not (root/'usr/share'/where/(session+'.desktop')).is_file():raise ValueError('Unregistered session')
    directory=root/'var/lib/AccountsService/users'
    directory.mkdir(parents=True,exist_ok=True,mode=0o700)
    for line in (root/'etc/passwd').read_text().splitlines():
        user,_,uid,_,_,home,shell=line.split(':')
        if not (1000<=int(uid)<60000 and home.startswith('/home/') and re.fullmatch('[a-zA-Z0-9_][a-zA-Z0-9._-]*',user)):continue
        file=directory/user
        cfg=configparser.RawConfigParser(strict=False)
        cfg.optionxform=str
        if file.exists():cfg.read(file)
        if not cfg.has_section('User'):cfg.add_section('User')
        cfg['User']['Session']=session
        cfg['User']['XSession']=session
        cfg['User']['SessionType']='x11' if key=='xfce' else 'wayland'
        tmp=directory/('.clean-'+user)
        with tmp.open('w') as out:
            os.fchmod(out.fileno(),0o600)
            cfg.write(out,space_around_delimiters=False)
        tmp.replace(file)

def finish(root, key):
    root = root.resolve(strict=True)
    if root == Path('/') or (root/'usr/share/clear/version').read_text().strip() != '43800':
        raise ValueError('Expected an installed 43800 root')
    retry = key.startswith('retry-')
    if retry:
        requested = key.removeprefix('retry-')
        if requested not in ('plasma','niri','hyprland','mango','xfce'):
            raise ValueError('Invalid retry profile')
    elif key != 'minimal':
        set_session(root, key)
    # Keep GDM greeter components. Do not expose the base desktop as a user session.
    for folder in ('xsessions', 'wayland-sessions'):
        directory = root/'usr/share'/folder
        if directory.resolve() != directory:
            raise ValueError('Unexpected session directory link')
        for entry in directory.glob('gnome*.desktop'):
            entry.unlink()
    if retry or key == 'minimal':
        system = root/'etc/systemd/system'
        if system.resolve() != system:
            raise ValueError('Unexpected systemd directory link')
        system.mkdir(parents=True, exist_ok=True)
        if retry:
            message = root/'etc/issue.d'
            if message.resolve() != message:
                raise ValueError('Unexpected issue directory link')
            message.mkdir(parents=True, exist_ok=True)
            with (message/'clean-desktop.issue').open('x') as out:
                out.write(f'Connect to the internet, sign in and run sudo cpm desktop install {requested}, then reboot.\n')
        link = system/'default.target'
        link.unlink(missing_ok=True)
        link.symlink_to('/usr/lib/systemd/system/multi-user.target')


if __name__=='__main__':
    finish(Path(sys.argv[1]), sys.argv[2])
