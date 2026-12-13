from pathlib import Path as P
import os,sys,json,platform,shutil,subprocess,re
HERE=P(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from engine import adapters
def run(*args):
    return subprocess.run(args,check=True)
def hardware():
    print('Kernel',platform.release(),platform.machine())
    flags=set(P('/proc/cpuinfo').read_text().split('flags',1)[-1].splitlines()[0].split())
    print('x86-64-v2 CPU screen', 'pass' if {'ssse3','sse4_1','sse4_2','popcnt','cx16','lahf_lm','pni'}<=flags else 'check CPU features')
    print('Free space on /',round(shutil.disk_usage('/').free/2**30,1),'GiB')
    print('Memory',int(P('/proc/meminfo').read_text().split()[1])//1024,'MiB')
    print('Firmware','UEFI' if P('/sys/firmware/efi').exists() else 'legacy or unavailable')
    secure=list(P('/sys/firmware/efi/efivars').glob('SecureBoot-*'))
    print('Secure Boot',('on' if secure[0].read_bytes()[-1] else 'off') if secure else 'unknown')
    print('Graphics',adapters() or 'No PCI GPU found')
    for _,name,driver in adapters():
        if 'NVIDIA' in name: print('NVIDIA driver',driver,'· proprietary support requires a matching signed kernel module and userspace')
    print('Vulkan manifests',', '.join(p.stem for p in P('/usr/share/vulkan/icd.d').glob('*.json')) or 'none')
    print('OS security feed','configured, freshness unknown' if P('/etc/clean-linux/feed.json').exists() else 'disabled · archived system')
    if shutil.which('lsblk'):subprocess.run(['lsblk','-o','NAME,SIZE,FSTYPE,TYPE,MOUNTPOINTS'])
def power(mode,root=P('/sys')):
    modes={'battery':('low-power','power'),'balanced':('balanced','balance_performance'),'performance':('performance','performance')}
    if mode not in modes:sys.exit('Choose battery, balanced or performance')
    profile,epp=modes[mode]
    plan=[]
    p=root/'firmware/acpi/platform_profile'
    if p.is_file() and profile in p.with_name('platform_profile_choices').read_text().split():plan.append((p,profile))
    for p in (root/'devices/system/cpu/cpufreq').glob('policy*/energy_performance_preference'):
        available=p.with_name('energy_performance_available_preferences')
        if available.exists() and epp in available.read_text().split():plan.append((p,epp))
    if not plan:raise ValueError('No compatible platform or CPU power interface')
    saved=[]
    try:
        for p,value in plan:
            saved.append((p,p.read_text().strip()))
            p.write_text(value+'\n')
    except OSError:
        for p,old in reversed(saved):
            try:p.write_text(old+'\n')
            except OSError:pass
        raise
    print(mode,'active until reboot or another policy change')
def snapshot(args):
    import time
    root=P('/.clean-snapshots')
    fs=subprocess.check_output(['findmnt','-n','-o','FSTYPE','/'],text=True).strip()
    if fs!='btrfs':sys.exit('Root must use Btrfs')
    if root.is_symlink():sys.exit('Invalid snapshot directory')
    root.mkdir(exist_ok=True,mode=0o700)
    if root.stat().st_uid or root.stat().st_mode&0o022:sys.exit('Unsafe snapshot directory')
    if args==['list']:
        for x in sorted(root.iterdir()):print(x)
    elif args==['create']:
        run('btrfs','subvolume','snapshot','-r','/',root/time.strftime('%Y%m%d-%H%M%S'))
    elif len(args)==2 and args[0]=='restore-copy' and re.fullmatch(r'[0-9]{8}-[0-9]{6}',args[1]):
        run('btrfs','subvolume','snapshot',root/args[1],root/('restore-'+args[1]))
    else:sys.exit('snapshot list | create | restore-copy YYYYMMDD-HHMMSS')
def tools():
    sys.path.insert(0,str(HERE.parent/'desktops'))
    import manage
    if os.getuid()!=0:sys.exit('Run sudo cpm game-tools')
    manage.download(json.loads((HERE/'games.json').read_text()))
    print('Gaming tools ready. Try cpm play --hud -- your-game')
def play(args):
    import argparse
    p=argparse.ArgumentParser(prog='cpm play')
    for opt in ['scope','hud','gamemode','mesa']:p.add_argument('--'+opt,action='store_true')
    p.add_argument('command',nargs='+')
    a=p.parse_args(args)
    if os.getuid()==0:sys.exit('Run games as a desktop user')
    paths=list(map(P,json.loads((HERE/'games.json').read_text())))
    if not all(p.exists() for p in paths):sys.exit('Install sudo cpm game-tools first')
    os.environ['PATH']=':'.join(str(p/'bin') for p in paths if (p/'bin').is_dir())+':'+os.environ['PATH']
    os.environ['XDG_DATA_DIRS']=':'.join(str(p/'share') for p in paths)+':'+os.environ.get('XDG_DATA_DIRS','/usr/local/share:/usr/share')
    if a.mesa:
        os.environ['VK_DRIVER_FILES']=':'.join(str(f) for p in [paths[3],paths[7]] for f in sorted((p/'share/vulkan/icd.d').glob('*.json')))
        os.environ['__EGL_VENDOR_LIBRARY_DIRS']=':'.join(str(p/'share/glvnd/egl_vendor.d') for p in [paths[3],paths[7]])
        os.environ['LIBGL_DRIVERS_PATH']=':'.join(str(p/'lib/dri') for p in [paths[3],paths[7]])
        if not os.environ['VK_DRIVER_FILES']:sys.exit('Mesa manifests unavailable')
    cmd=a.command
    if a.hud:cmd=['mangohud',*cmd]
    if a.scope:cmd=['gamescope','-f','--',*cmd]
    if a.gamemode:
        if subprocess.run(['pgrep','-u',str(os.getuid()),'-x','gamemoded'],stdout=subprocess.DEVNULL).returncode:
            subprocess.Popen(['gamemoded'],start_new_session=True)
        cmd=['gamemoderun',*cmd]
    os.execvp(cmd[0],cmd)
def main():
    k,*args=sys.argv[1:]
    if k=='hardware':hardware()
    if k=='profile' and len(args)==1:power(args[0])
    if k=='snapshot':snapshot(args)
    if k=='game-tools':tools()
    if k=='play':play(args)
    if k=='repair':
        run('flatpak','repair','--user')
        if (P.home()/'.local/share/cpm/native/current').exists():run('/usr/local/bin/cpm','native','repair')
if __name__=='__main__':
    try:main()
    except (ValueError,subprocess.CalledProcessError,OSError) as exc:sys.exit(str(exc))
