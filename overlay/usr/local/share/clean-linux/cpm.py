"""Clean Package Manager. Signed Flatpak applications and native swupd bundles."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from selection import catalog, selected, PROFILE
from engine import PACKS, REF, STEAM, BOTTLES, adapters

LOCAL = Path(__file__).resolve().parent / "repo"
STATE = Path(os.getenv("XDG_STATE_HOME") or Path.home()/".local/state") / "cpm"
CACHE = Path("/var/lib/clr-installer/offline-content")
FEED = Path("/etc/clean-linux/feed.json")
ALIASES = {name.lower().replace(" ", "-"): app for _, apps in PACKS.values() for name,app in apps}
ALIASES.update(firefox="org.mozilla.firefox", discord="com.discordapp.Discord", frames="org.cleanlinux.Frames")
GROUPS = {key.split()[0].lower(): [app for _,app in entries] for key,(_,entries) in PACKS.items()}
GROUPS["gaming"] = [STEAM, BOTTLES]
NAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.+-]*")

def run(*cmd, capture=False):
    p = subprocess.run(cmd, check=True, text=True, stdout=subprocess.PIPE if capture else None)
    if capture:
        return p.stdout.strip()

def fp(action, *args, **kwargs):
    return run("flatpak", action, "--user", *args, **kwargs)

def remote(name):
    if name == "clean-linux":
        fp("remote-add", "--if-not-exists", "--gpg-import="+str(LOCAL/"clean.gpg"), name, LOCAL.as_uri())
    elif name == "flathub":
        fp("remote-add", "--if-not-exists", name, REF)

def commits():
    refs = fp("list", "--columns=ref", capture=True).splitlines()
    return {ref: fp("info","--show-commit",ref,capture=True) for ref in refs if ref}

def save(path, data):
    with tempfile.NamedTemporaryFile(dir=STATE, mode="w", delete=False) as tmp:
        json.dump(data,tmp)
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name,path)

def restore(previous):
    current = commits()
    for ref,commit in previous.items():
        if ref not in current:
            raise RuntimeError(f"{ref} was removed. Reinstall it before retrying rollback.")
        if current[ref] != commit:
            fp("update","--noninteractive","-y","--no-related","--no-deps","--commit="+commit,ref)

def update_apps():
    pending = STATE/"pending.json"
    if pending.exists():
        raise RuntimeError("Interrupted update. Run cpm rollback to recover first.")
    before = commits()
    save(pending,before)
    try:
        fp("update","-y","--noninteractive")
        after = commits()
    except (subprocess.CalledProcessError,KeyboardInterrupt):
        print("Update interrupted. Restoring prior commits.",file=sys.stderr)
        restore(before)
        pending.unlink()
        raise
    changed = {ref:v for ref,v in before.items() if ref in after and v != after[ref]}
    if changed:
        save(STATE/"previous.json",changed)
    pending.unlink()

def rollback():
    path = STATE/"pending.json"
    if not path.exists():
        path = STATE/"previous.json"
    if not path.exists():
        raise RuntimeError("No previous cpm update recorded.")
    restore(json.loads(path.read_text()))
    path.unlink()
    print("Restored recorded Flatpak commits.")

def system(action,*names):
    if CACHE.is_dir() and action in {"bundle-add","bundle-remove"}:
        print("Live session. Applying this selection to the next installation.",flush=True)
        run("pkexec","/usr/bin/python3","-I",str(LOCAL.parent/"selection.py"),action,*names)
        return True
    if not FEED.exists() and action in {"bundle-add","bundle-remove"}:
        unsupported = set(names) - catalog().keys()
        if unsupported:
            raise ValueError("Outside the local bundle index: " + ", ".join(sorted(unsupported)))
    if FEED.exists():
        cfg = json.loads(FEED.read_text())
        if not cfg["url"].startswith("https://"):
            raise ValueError("A system feed must use HTTPS.")
        opts = ["--url="+cfg["url"],"--certpath=/etc/clean-linux/Swupd_Root.pem"]
    elif action == "update":
        print("OS 43800 is frozen. No current system security feed configured.",file=sys.stderr)
        return False
    else:
        cache = Path("/var/lib/swupd")
        opts = ["--cachedir="+str(cache),"--url=file:///home/update/www"]
        if not CACHE.is_dir():
            opts.append("--certpath="+str(LOCAL.parent/"offline-root.pem"))
    if not all(NAME.fullmatch(n) for n in names):
        raise ValueError("Invalid bundle name")
    run("sudo","/usr/bin/swupd",action,*opts,*names)
    return True

def install(ids,source):
    for origin in dict.fromkeys(source or ("clean-linux" if i=="org.cleanlinux.Frames" else "flathub") for i in ids):
        selection = [i for i in ids if source or (i=="org.cleanlinux.Frames") == (origin=="clean-linux")]
        remote(origin)
        available = set(fp("list","--app","--columns=application",capture=True).splitlines())
        needed = [i for i in selection if i not in available]
        if needed:
            fp("install","--noninteractive","-y",origin,*needed)

def main():
    parser=argparse.ArgumentParser(prog="cpm",description=__doc__)
    subs=parser.add_subparsers(dest="action",required=True)
    for action in ("list","clean","rollback","repos","status"):
        subs.add_parser(action)
    for action in ("update","drivers"):
        sub=subs.add_parser(action)
        sub.add_argument("--apps-only" if action=="update" else "--install",action="store_true")
    sub=subs.add_parser("pack")
    sub.add_argument("name",choices=sorted(GROUPS))
    sub=subs.add_parser("repo-add",help="Trust an HTTPS Flatpak repository using its separate public key")
    sub.add_argument("name")
    sub.add_argument("url")
    sub.add_argument("key",type=Path)
    sub=subs.add_parser("bundle")
    sub.add_argument("operation",choices=["list","install","remove","info","available","selected"])
    sub.add_argument("names",nargs="*")
    for action in ("install","remove","search","info"):
        sub=subs.add_parser(action)
        sub.add_argument("names",nargs="+")
        if action in ("install","info"):
            sub.add_argument("--from",dest="source")
    a=parser.parse_args()
    action=a.action
    STATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    lock=(STATE/"lock").open("a")
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if action=="bundle":
        if a.operation=="available":
            print("\n".join(sorted(catalog())))
        elif a.operation=="selected":
            print("\n".join(sorted(selected(PROFILE.read_text()))) if CACHE.is_dir() else "Use cpm bundle list on an installed system.")
        elif a.operation=="info" and not FEED.exists():
            if not a.names:
                parser.error("Supply a bundle name")
            records = catalog()
            for name in a.names:
                if name not in records:
                    raise ValueError(f"{name} is outside the archived bundle index")
                print(name, "· archive 43800 · manifest", records[name]["version"])
                print("swupd hash",records[name]["hash"])
                print("Installed" if (Path("/usr/share/clear/bundles")/name).exists() else "Available in archive")
        elif a.operation=="list":
            run("swupd","bundle-list")
        else:
            if not a.names:
                parser.error("Supply a bundle name")
            system({"install":"bundle-add","remove":"bundle-remove","info":"bundle-info"}[a.operation],*a.names)
    elif action=="status":
        print("OS feed:",FEED.read_text() if FEED.exists() else "archived 43800 only")
        print("Application sources:")
        fp("remotes","--show-details")
    elif action=="list":
        fp("list","--app")
    elif action=="repos":
        fp("remotes","--show-details")
    elif action=="repo-add":
        if not NAME.fullmatch(a.name) or a.name in {"flathub","clean-linux"} or not a.url.startswith("https://"):
            parser.error("Choose a unique name and HTTPS repository URL.")
        fp("remote-add","--gpg-import="+str(a.key.resolve(strict=True)),a.name,a.url)
    elif action=="drivers":
        cards=adapters()
        for pci,model,driver in cards:
            print(pci,model,driver)
        if not cards:
            print("No PCI display device detected.")
        if a.install:
            if not cards:
                raise RuntimeError("No GPU found")
            system("bundle-add","mesa","lib-opengl","linux-firmware-extras-basic")
            if not CACHE.is_dir():
                fp("update","--runtime","-y","--noninteractive")
    elif action=="pack":
        install(GROUPS[a.name],None)
    elif action=="clean":
        fp("uninstall","--unused","-y","--noninteractive")
    elif action=="rollback":
        rollback()
    elif action=="update":
        update_apps()
        if not a.apps_only and not system("update"):
            return 3
    elif action=="search":
        term = " ".join(a.names).lower()
        for name in ("frame-stats","frame-compare"):
            if term in name:print(name,"native · offline",flush=True)
        for name,app in ALIASES.items():
            if term in name or term in app.lower():
                print(name,app,flush=True)
        remote("clean-linux")
        remote("flathub")
        fp("search","--columns=name,application,description","--"," ".join(a.names))
    else:
        ids=[ALIASES.get(n.lower(),n) for n in a.names]
        if not all(NAME.fullmatch(n) for n in ids) or (getattr(a,"source",None) and not NAME.fullmatch(a.source)):
            parser.error("Invalid application ID or repository name")
        if action=="install":
            install(ids,a.source)
        elif action=="remove":
            fp("uninstall","--noninteractive","-y",*ids)
        else:
            for app in ids:
                origin=a.source or ("clean-linux" if app=="org.cleanlinux.Frames" else "flathub")
                remote(origin)
                fp("remote-info",origin,app)
    return 0

if __name__=="__main__":
    try:
        sys.exit(main())
    except (OSError,subprocess.CalledProcessError,ValueError,RuntimeError,KeyError) as exc:
        sys.exit(f"cpm: {exc}")
