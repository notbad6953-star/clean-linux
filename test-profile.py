"""Exercise profile switches on disposable fixtures using the production selection logic."""
import tempfile,sys,os,re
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
 for k in ('minimal','gnome','xfce','plasma','niri','mango','minimal','gnome'):
  sys.argv=['clean-install','--save',k]+(['terminal'] if k=='gnome' else [])
  try:exec(code,{})
  except SystemExit as e:assert e.code is None
  selection=set(re.search('bundles: \\[([^\\]]*)',p.read_text())[1].split(', '))
  if k=='minimal':assert 'gnome-shell' not in selection and 'os-core' in selection
  else:assert selection==standard
  assert (d/'clean-install-choice').read_text().strip()==k
  assert (d/'clean-install-packs').read_text().strip()==('terminal' if k=='gnome' else '')
print('Desktop selection tests passed')
