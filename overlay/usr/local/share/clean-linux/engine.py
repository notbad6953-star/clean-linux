"""Hardware discovery and user-scoped application operations for Clean Linux Hello."""
from pathlib import Path
import os
import json
import shlex
import tempfile
import shutil
import subprocess

FRAME_LIMITS = (0, 30, 40, 45, 60, 72, 75, 90, 120, 144, 165, 240)
STEAM = "com.valvesoftware.Steam"
BOTTLES = "com.usebottles.bottles"
PACKS = {
    "Browser": ("Install Firefox from Flathub for this user.", [("Firefox", "org.mozilla.firefox")]),
    "Terminal": ("KDE terminal for non-Plasma sessions.", [("Konsole", "org.kde.konsole")]),
    "Proton tools": ("Install and manage Proton-GE with ProtonPlus.", [("ProtonPlus", "com.vysp3r.ProtonPlus")]),
    "Steam gaming": ("Steam and Valve’s Proton for Windows games in your library.", [("Steam", STEAM)]),
    "Standalone games": ("Run Windows installers and games in a separate gaming bottle.", [("Bottles", BOTTLES)]),
    "Desktop tools": ("Back up your files and manage app permissions.", [
        ("Pika Backup", "org.gnome.World.PikaBackup"), ("Flatseal", "com.github.tchx84.Flatseal")]),
    "Development": ("A code editor and a visual file comparison tool.", [
        ("Kate", "org.kde.kate"), ("Meld", "org.gnome.meld")]),
    "Creative tools": ("Digital painting and vector illustration.", [
        ("Krita", "org.kde.krita"), ("Inkscape", "org.inkscape.Inkscape")]),
}
REMOTE = "flathub"
REF = "/usr/share/flatpak/remotes.d/flathub.flatpakrepo"

def adapters(sysfs=Path("/sys/bus/pci/devices")):
    result = []
    names = {}
    if sysfs == Path("/sys/bus/pci/devices") and shutil.which("lspci"):
        try:
            listing = subprocess.run(["lspci", "-Dmm"], capture_output=True, text=True, timeout=3)
            for line in listing.stdout.splitlines():
                fields = shlex.split(line)
                if len(fields) >= 4:
                    names[fields[0]] = fields[3]
        except (OSError, ValueError, subprocess.TimeoutExpired):
            pass
    for dev in sorted(sysfs.glob("*")):
        try:
            if not (dev / "class").read_text().strip().startswith("0x03"):
                continue
            vendor = (dev / "vendor").read_text().strip()
            model = (dev / "device").read_text().strip()
            driver = (dev / "driver").resolve().name if (dev / "driver").exists() else "unbound"
        except OSError:
            continue
        brand = {"0x8086": "Intel", "0x1002": "AMD", "0x10de": "NVIDIA"}.get(vendor, "Display adapter")
        result.append((dev.name, f"{brand} · {names.get(dev.name, model)}", driver))
    return result

def gpu_options(gpu):
    if gpu is None:
        return []
    address, _, driver = gpu
    if driver == "nvidia":
        return ["--env=__NV_PRIME_RENDER_OFFLOAD=1", "--env=__GLX_VENDOR_LIBRARY_NAME=nvidia",
                "--env=__VK_LAYER_NV_optimus=NVIDIA_only"]
    if driver in {"i915", "xe", "amdgpu", "radeon", "nouveau"}:
        selector = "pci-" + address.replace(":", "_").replace(".", "_")
        return ["--env=DRI_PRIME=" + selector]
    return []

def installed():
    p = subprocess.run(["flatpak", "list", "--user", "--app", "--columns=application"], text=True,
                       capture_output=True, check=True)
    return set(p.stdout.splitlines())

def install_commands(ids):
    allowed = {app for _, entries in PACKS.values() for _, app in entries}
    if not ids or not set(ids) <= allowed:
        raise ValueError("Unknown application selection")
    return [["flatpak", "remote-add", "--user", "--if-not-exists", REMOTE, REF],
            ["flatpak", "install", "--user", "--assumeyes", "--noninteractive", REMOTE, *ids]]

def game_command(app, gpu=None, executable=None, hud=False, shader_cache=False, fps=0):
    if app not in (STEAM, BOTTLES):
        raise ValueError("Unknown game launcher")
    options = gpu_options(gpu)
    if fps in FRAME_LIMITS and fps:
        options.extend([f"--env=DXVK_FRAME_RATE={fps}", f"--env=VKD3D_FRAME_RATE={fps}"])
    if shader_cache:
        options.append("--env=MESA_SHADER_CACHE_MAX_SIZE=4G")
    if hud and app == STEAM:
        options.append("--env=MANGOHUD=1")
    if executable:
        path = Path(executable).resolve(strict=True)
        if app != BOTTLES or path.suffix.lower() != ".exe" or not path.is_file():
            raise ValueError("Choose a Windows .exe file")
        return ["flatpak", "run", *options, "--file-forwarding", app, "@@u", path.as_uri(), "@@"]
    return ["flatpak", "run", *options, app]

def hud_ref():
    p = subprocess.run(["flatpak", "info", "--user", "--show-runtime", STEAM],
                       capture_output=True, text=True, check=True)
    runtime, arch, branch = p.stdout.strip().split("/")
    if runtime != "org.freedesktop.Platform":
        raise ValueError("Steam’s runtime does not expose a matching Freedesktop MangoHud branch.")
    return f"org.freedesktop.Platform.VulkanLayer.MangoHud/{arch}/{branch}"

def vulkan_report():
    if not shutil.which("vulkaninfo"):
        raise ValueError("vulkaninfo is unavailable in this installation.")
    return subprocess.run(["vulkaninfo", "--summary"], capture_output=True, text=True, timeout=25)

def config_dir():
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "clean-linux"

def load_preferences():
    try:
        value = json.loads((config_dir() / "gaming.json").read_text())
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}

def save_preferences(gpu, cache, hud, fps=0):
    folder = config_dir()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=folder, delete=False) as f:
        json.dump({"gpu": gpu[0] if gpu else None, "shader_cache": cache, "hud": hud, "fps": fps}, f)
    os.replace(f.name, folder / "gaming.json")
