"""Inventory a trusted Clean Linux preview ISO. Use a disposable Linux VM."""
from pathlib import Path as P
import collections, csv, hashlib, re, subprocess, sys, tempfile
if len(sys.argv)!=3:
    raise SystemExit("Usage: python3 tools/media-inventory.py preview.iso empty-directory")
iso=P(sys.argv[1]).resolve(strict=True)
repo=P(sys.argv[2])
repo.mkdir(parents=True,exist_ok=True)
if any(repo.iterdir()):raise SystemExit("Use an empty output directory")
tmp=tempfile.TemporaryDirectory()
samples=P(tmp.name)
listing=subprocess.check_output(['xorriso','-indev','stdio:'+str(iso),'-find','/images/rootfs.img','-exec','report_lba'],text=True)
offset=int(next(line.split(',')[1] for line in listing.splitlines() if line.startswith('File data lba:')))*2048
with (samples/'list').open('w') as out:
    subprocess.run(['unsquashfs','-lln','-o',str(offset),iso],check=True,stdout=out)
subprocess.run(['unsquashfs','-processors','2','-d',samples/'tree','-o',str(offset),iso,'usr/share/doc/linux-firmware/WHENCE','usr/share/package-licenses'],check=True)
data=(samples/'tree/usr/share/doc/linux-firmware/WHENCE').read_text(errors='replace')
defs=collections.defaultdict(list)
for sec in re.split(r'(?m)^-{10,}.*$',data):
 files=re.findall(r'^(?:File|RawFile):\s*(\S+)',sec,re.M)
 license_lines=re.findall(r'^Licen[cs]e:[ \t]*([^\n]*)',sec,re.M|re.I)
 for f in files:defs[f].extend(license_lines)
fw=[];priv=[];apps=[]
for line in open(samples/'list'):
 if 'squashfs-root/' not in line:continue
 path=line.strip().split('squashfs-root/',1)[1].split(' -> ')[0]
 if path.startswith('var/lib/clr-installer/offline-content/'):continue
 if line.startswith('-') and (line[3] in 'sS' or line[6] in 'sS'):priv.append((line[:10],path))
 if line.startswith('-') and path.startswith('usr/lib/firmware/'):
  k=path[17:].removesuffix('.zst')
  rows=[v.strip() for v in defs.get(k,[]) if v.strip()]
  fw.append((k,' | '.join(rows) or 'REVIEW - no exact file and licence match'))
 if path.startswith('usr/share/clear/bundles/') and line.startswith('-'):apps.append(path.split('/')[-1])
licenses=samples/'tree/usr/share/package-licenses'
items=sorted((p.relative_to(licenses).parts[0],str(p.relative_to(licenses)),hashlib.sha256(p.read_bytes()).hexdigest()) for p in licenses.rglob('*') if p.is_file())
for name,header,rows in [('notices',['package directory','relative notice path','sha256'],items),('privileged',['mode','live path'],priv),('firmware',['path without compression suffix','WHENCE section licence headings (triage only)'],fw)]:
 with open(repo/(name+'.csv'),'w') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(header);w.writerows(rows)
print('notice files and packages',len(items),len(set(i[0] for i in items)))
print('privileged',len(priv),'bundles',len(apps),'firmware',len(fw),'unmapped',sum('REVIEW' in v for _,v in fw))
print('unknown',[(k,v) for k,v in fw if 'unknown' in v.lower()][:8]);print(fw[:2])
(repo/'bundles.txt').write_text('\n'.join(sorted(apps))+'\n')
