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
 for k in ('minimal','plasma','xfce','niri','mango','minimal','plasma'):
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
 for key in ('plasma','niri','mango','xfce','minimal','retry-xfce'):
  target=d/key
  for folder in ('usr/share/clear','usr/share/xsessions','usr/share/wayland-sessions','etc'):
   (target/folder).mkdir(parents=True)
  (target/'usr/share/clear/version').write_text('43800')
  (target/'etc/passwd').write_text('tester:x:1000:1000::/home/tester:/bin/bash\n')
  (target/'usr/share/xsessions/gnome.desktop').touch()
  (target/'usr/share/wayland-sessions/gnome-wayland.desktop').touch()
  desktop=key not in ('minimal','retry-xfce')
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
   if key=='retry-xfce':
    assert 'install xfce' in (target/'etc/issue.d/clean-desktop.issue').read_text()
   resume(target)
   assert default.readlink().name==('multi-user.target' if key=='minimal' else 'graphical.target')
print('Desktop selection tests passed')
