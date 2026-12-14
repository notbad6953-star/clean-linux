"""Exercise profile switches on disposable fixtures using the production selection logic."""
import tempfile,sys,os,re,runpy
from pathlib import Path
root=Path(__file__).resolve().parent/'overlay'
a=root/'usr/local/share/clean-linux'
text=(root/'usr/local/bin/clean-install').read_text()
with tempfile.TemporaryDirectory() as t:
 d=Path(t)
 p=d/'profile.yaml'
 p.write_text((root/'var/lib/clr-installer/clr-installer.yaml').read_text())
 code=compile(text.replace('/var/lib/clr-installer/clr-installer.yaml',str(p)).replace('/run/',t+'/').replace('/usr/local/share/clean-linux/desktop.list',str(a/'desktop.list')).replace('os.geteuid()', '0'),'clean-install','exec')
 standard=set((a/'desktop.list').read_text().split())
 for k in ('minimal','plasma','xfce','niri','hyprland','mango','minimal','plasma'):
  sys.argv=['clean-install','--save',k]+(['terminal'] if k=='xfce' else [])
  try:exec(code,{})
  except SystemExit as e:assert e.code is None
  selection=set(re.search('bundles: \\[([^\\]]*)',p.read_text())[1].split(', '))
  if k=='minimal':assert 'gnome-shell' not in selection and 'os-core' in selection
  else:assert selection==standard
  assert (d/'clean-install-choice').read_text().strip()==k
  assert (d/'clean-install-packs').read_text().strip()==('terminal' if k=='xfce' else '')

 before=p.read_bytes()
 sys.argv=['clean-install','--save','gnome']
 try:exec(code,{})
 except SystemExit as e:assert e.code==2
 else:raise AssertionError('Removed profile accepted')
 assert p.read_bytes()==before and (d/'clean-install-choice').read_text().strip()=='plasma'

 finish=runpy.run_path(str(a/'finish.py'))['finish']
 resume=runpy.run_path(str(a/'desktops/manage.py'))['resume_graphical_login']
 for key in ('plasma','niri','hyprland','mango','xfce','minimal','retry-xfce','retry-hyprland'):
  target=d/key
  for folder in ('usr/share/clear','usr/share/xsessions','usr/share/wayland-sessions','etc'):
   (target/folder).mkdir(parents=True)
  (target/'usr/share/clear/version').write_text('43800')
  (target/'etc/passwd').write_text('tester:x:1000:1000::/home/tester:/bin/bash\n')
  (target/'usr/share/xsessions/gnome.desktop').touch()
  (target/'usr/share/wayland-sessions/gnome-wayland.desktop').touch()
  desktop=key not in ('minimal','retry-xfce','retry-hyprland')
  if desktop:
   folder='xsessions' if key=='xfce' else 'wayland-sessions'
   session=target/'usr/share'/folder/f'clean-{key}.desktop'
   session.touch()
  finish(target,key)
  assert not list(target.rglob('gnome*.desktop'))
  default=target/'etc/systemd/system/default.target'
  if desktop:
   assert session.exists()
   assert f'Session=clean-{key}\n' in (target/'var/lib/AccountsService/users/tester').read_text()
  else:
   assert default.readlink().name=='multi-user.target'
   if key.startswith('retry-'):
    assert 'install '+key[6:] in (target/'etc/issue.d/clean-desktop.issue').read_text()
   resume(target)
   assert default.readlink().name==('multi-user.target' if key=='minimal' else 'graphical.target')
print('Desktop selection tests passed')

# Exercise the Wayland session wrapper without a compositor or a real user bus.
from unittest.mock import patch
with tempfile.TemporaryDirectory() as tmp:
    directory=Path(tmp)
    manager=runpy.run_path(str(a/'desktops/manage.py'))
    assert set(manager['names'])==set(manager['paths'])
    assert manager['session']('hyprland')==Path('/usr/share/wayland-sessions/clean-hyprland.desktop')
    assert any('-hyprland-' in ref and 'portal' not in ref for ref in manager['paths']['hyprland'])
    for filename in (None, 'hyprland.lua', 'hyprland.conf'):
        if filename:
            profile=directory/'hypr'/filename
            profile.parent.mkdir(exist_ok=True)
            profile.write_text('user settings')
        with patch.dict(os.environ, XDG_CONFIG_HOME=tmp), patch.object(sys,'argv',['start','hyprland']), \
             patch('subprocess.run'), patch('os.execvp') as launch:
            runpy.run_path(str(a/'desktops/start'))
            assert os.environ['XDG_CURRENT_DESKTOP']=='Hyprland'
            assert os.environ['XDG_SESSION_TYPE']=='wayland'
            expected=['start-hyprland','--no-nixgl']
            if not filename:
                expected+=['--','--config',str(a/'desktops/hyprland.lua')]
            launch.assert_called_once_with('start-hyprland',tuple(expected))
        if filename:
            assert profile.read_text()=='user settings'
            profile.unlink()
print('Hyprland launcher tests passed')

# Verify offline trust selection and isolation from the HTTPS feed.
from unittest.mock import patch

src = a
sys.path.insert(0, str(src))
import cpm

with tempfile.TemporaryDirectory() as tmp, patch.object(cpm, "run") as run, patch.object(cpm, "catalog", return_value={"os-core": {}}):
    cpm.CACHE = Path(tmp) / "cache"
    cpm.FEED = Path(tmp) / "feed.json"
    assert cpm.system("bundle-add", "os-core")
    run.assert_called_once_with("sudo", "/usr/bin/swupd", "bundle-add", "--cachedir=/var/lib/swupd", "--url=file:///home/update/www", "--certpath="+str(src/"offline-root.pem"), "os-core")
    run.reset_mock()
    assert not cpm.system("update")
    run.assert_not_called()
    cpm.FEED.write_text('{"url":"https://example.invalid/os"}')
    assert cpm.system("update")
    run.assert_called_once_with("sudo", "/usr/bin/swupd", "update", "--url=https://example.invalid/os", "--certpath=/etc/clean-linux/Swupd_Root.pem")
    cpm.CACHE.mkdir()
    assert cpm.system("bundle-add", "os-core")
    assert run.call_args.args[0] == "pkexec"
print("Offline trust selection passed")
