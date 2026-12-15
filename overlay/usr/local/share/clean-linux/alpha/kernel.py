"""Prepare a second, version-isolated kernel without replacing Clear Linux files."""
from pathlib import Path as P
import os,subprocess,hashlib,json,sys,shutil,tempfile,tarfile,fcntl
sys.path.insert(0,str(P(__file__).resolve().parent))
from expand import expand
here=P(__file__).resolve().parent
raw_index=(here/'packages.json').read_bytes()
index=json.loads(raw_index)

def verify_snapshot(now):
    record=json.loads((here/'validity.json').read_text())
    if hashlib.sha256(raw_index).hexdigest()!=record['sha256']:
        raise ValueError('Kernel package index changed')
    if not record['start'] <= now < record['end']:
        raise ValueError('Kernel and firmware snapshot outside signed validity interval. Check clock or refresh signed metadata.')

K='7.3.4+deb13-amd64'
def get(name,directory,cache):
    import time
    verify_snapshot(time.time())
    item=index[name]
    download=cache/(name+'.deb')
    if not download.exists():
        tmp=download.with_suffix('.part')
        subprocess.run(['curl','--proto','=https','--fail','--location','--retry','2','--output',tmp,'https://deb.debian.org/debian/'+item['Filename']],check=True)
        tmp.replace(download)
    with download.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=item['SHA256']:raise ValueError('Digest mismatch '+name)
        f.seek(0)
        if f.read(8)!=b'!<arch>\n':raise ValueError('Bad Debian archive')
        while header:=f.read(60):
            length=int(header[48:58])
            if header.startswith(b'data.tar.'):
                if header.startswith((b'data.tar.xz',b'data.tar.zst')):
                    tool='xz' if header.startswith(b'data.tar.xz') else 'zstd'
                    with tempfile.TemporaryFile(dir=cache) as payload:
                        left=length
                        while left:
                            chunk=f.read(min(left,1048576))
                            if not chunk:raise ValueError('Truncated package')
                            payload.write(chunk)
                            left-=len(chunk)
                        payload.seek(0)
                        with subprocess.Popen([tool,'-dc'],stdin=payload,stdout=subprocess.PIPE) as proc:
                            with tarfile.open(fileobj=proc.stdout,mode='r|') as tar:tar.extractall(directory,filter='data')
                            while proc.stdout.read(1048576):pass
                            if proc.wait():raise ValueError('Failed to decompress package')
                else:
                    with tarfile.open(fileobj=f,mode='r|*') as tar:tar.extractall(directory,filter='data')
                return
            f.seek(length+length%2,1)
    raise ValueError('Missing data archive')
def stage(dest,cache,firmware):
    for p in ('base','binary','modules'):get('linux-'+p+'-'+K,dest,cache)
    kernel=dest/'usr/lib/modules'/K
    expand(kernel)
    for vendor in firmware:get('firmware-'+vendor,dest,cache)
    if firmware:shutil.move(dest/'usr/lib/firmware',kernel/'firmware')
    return kernel
def main():
    import argparse
    parser=argparse.ArgumentParser(prog='cpm kernel')
    parser.add_argument('command',choices=['list','prepare','entry','gaming','disable'])
    parser.add_argument('firmware',nargs='*')
    args=parser.parse_args()
    os.umask(0o022)
    module=P('/usr/lib/modules')/K
    if args.command=='list':
        print('Running',os.uname().release,'Optional',K,'Prepared',module.exists())
        print('Firmware options:',*[n[9:] for n in index if n.startswith('firmware-')])
        return
    if os.geteuid()!=0 or 'VARIANT_ID=clean-linux' not in P('/etc/os-release').read_text():sys.exit('Use sudo on an installed Clean Linux system')
    if P('/var/lib/clr-installer/offline-content').is_dir():sys.exit('Use an installed system')
    lock=open('/run/cpm-kernel.lock','w');fcntl.flock(lock,fcntl.LOCK_EX)
    esp=P(subprocess.check_output(['bootctl','--print-esp-path'],text=True).strip())
    if not esp.is_mount() or not (esp/'loader/entries').is_dir():sys.exit('A mounted systemd-boot ESP is required')
    folder=esp/'EFI/CleanLinux'/K
    entry=esp/'loader/entries/clean-test.conf'
    if args.command=='disable':
        if entry.exists() and entry.read_text().startswith('title Clean Linux test '):entry.unlink()
        print('Test entry disabled. Kernel files retained.');return
    if args.command=='prepare':
        if any('firmware-'+v not in index for v in args.firmware):sys.exit('Unknown firmware set')
        if module.exists() or folder.exists():sys.exit('Kernel already staged or incomplete. Inspect before retrying.')
        if shutil.disk_usage(esp).free<260*1024**2:sys.exit('Provide 260 MiB free on ESP')
        cache=P('/var/cache/clean-kernel')
        cache.mkdir(mode=0o700,parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=module.parent) as d:
            kernel=stage(P(d),cache,args.firmware)
            kernel.rename(module)
        try:
            subprocess.run(['depmod','-a',K],check=True)
            with tempfile.TemporaryDirectory(dir=module) as d:
                img=P(d)/'initrd'
                cmd=['dracut','--no-hostonly','--kver',K,'--force',img]
                if args.firmware:cmd[1:1]=['--fwdir',str(module/'firmware')+' /usr/lib/firmware']
                subprocess.run(cmd,check=True)
                folder.mkdir(parents=True)
                shutil.copyfile(module/'vmlinuz',folder/'linux')
                shutil.copyfile(img,folder/'initrd')
        except BaseException:
            if folder.is_dir():shutil.rmtree(folder)
            shutil.rmtree(module)
            raise
        print('Prepared',folder,'Review before adding the test entry.');return
    if args.command=='gaming':
        cmdline='preempt=full'
    else:cmdline=''
    if entry.exists() or not all((folder/n).is_file() for n in ['linux','initrd']):sys.exit('Entry exists or staged files are missing')
    secure=list(P('/sys/firmware/efi/efivars').glob('SecureBoot-*'))
    if not secure or secure[0].read_bytes()[4:]!=b'\x00':sys.exit('Unsigned BLS entry unavailable with Secure Boot or unknown firmware state')
    opts=[s for s in P('/proc/cmdline').read_text().split() if not s.startswith(('BOOT_IMAGE=','initrd=','firmware_class.path='))]
    if not any(s.startswith('root=') for s in opts):sys.exit('No root argument on this system')
    if cmdline:opts=[s for s in opts if not s.startswith('preempt=')]+[cmdline]
    if (module/'firmware').exists():opts.append('firmware_class.path='+str(module/'firmware'))
    with entry.open('x') as f:
        f.write(f'title Clean Linux test {K}\nsort-key zzzz-clean-test\nlinux /EFI/CleanLinux/{K}/linux\ninitrd /EFI/CleanLinux/{K}/initrd\noptions '+ ' '.join(opts)+'\n')
    print('Inspect bootctl list and keep the original kernel as default before restarting.')
if __name__=='__main__':main()
