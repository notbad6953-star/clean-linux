"""Adapt the digest-pinned private kit boot script without importing its source."""
from pathlib import Path
import sys

text = Path(sys.argv[1]).read_text()
# Keep the nested live mounts out of switch_root's recursive initramfs cleanup.
anchor = '    mkdir /mnt/media'
if text.count(anchor) != 1:
    sys.exit('Unexpected media mount layout')
text = text.replace(anchor, '    mount -t tmpfs -o size=1M,nodev,nosuid tmpfs /mnt || shell_trap "Cannot isolate live mounts"\n' + anchor)
start = text.index('    mkdir -p "$root/opt/firefox"')
end = text.index('    rm -f "$root/usr/share/glib', start)
boot = Path(__file__).with_name("live-init.sh").read_text()
text = text[:start] + boot + text[end:]
text = text.replace('    ln -s /usr/local/bin/firefox "$root/usr/bin/firefox"\n', '')
if '/opt/firefox' in text or 'firefox.sfs' in text:
    sys.exit('Unexpected browser mount in init')
Path(sys.argv[2]).write_text(text)
