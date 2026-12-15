#!/usr/bin/python3
import subprocess
import sys
import threading
from collections import deque
from pathlib import Path

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk, Pango
from engine import (BOTTLES, FRAME_LIMITS, PACKS, REF, REMOTE, STEAM, adapters, config_dir, game_command,
                    gpu_options, hud_ref, install_commands, installed, load_preferences, save_preferences, vulkan_report)

CSS = b"""
.hero {background: #163c40; color: #f1fbf5; border-radius: 12px; padding: 22px;}
.hero-title {font-size: 26pt; font-weight: 700;}
.hero-sub {color: #bfdfd6;}
.heading {font-size: 18pt; font-weight: 700;}
.item-title {font-weight: 600;}
.item-note {opacity: 0.82;}
.item {border: 1px solid alpha(currentColor,0.17);border-radius: 8px;padding:12px;}
"""
def label(text, style=None):
    w = Gtk.Label(label=text, xalign=0)
    w.set_line_wrap(True)
    w.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    if style:
        w.get_style_context().add_class(style)
    return w

def button(text, action):
    w = Gtk.Button(label=text)
    w.set_valign(Gtk.Align.CENTER)
    w.connect("clicked", lambda *_: action())
    return w

def column(spacing):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)

class Hello(Gtk.Window):
    def __init__(self):
        super().__init__(title="Clean Linux Hello")
        self.set_default_size(960, 670)
        self.busy = False
        self.cards = []
        self.gpus = adapters()
        self.apps = set()
        outer = column(0)
        self.add(outer)
        header = Gtk.HeaderBar(title="Clean Linux Hello", show_close_button=True)
        self.set_titlebar(header)
        stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        tabs = Gtk.StackSwitcher(stack=stack, halign=Gtk.Align.CENTER)
        tabs.set_margin_top(10)
        tabs.set_margin_bottom(6)
        outer.pack_start(tabs, False, False, 0)
        outer.pack_start(stack, True, True, 0)
        self.status = label("Ready")
        self.status.set_margin_start(18)
        self.status.set_margin_end(18)
        self.status.set_margin_bottom(8)
        outer.pack_end(self.status, False, False, 0)
        self.status.set_ellipsize(Pango.EllipsizeMode.END)
        self.page(stack, "Welcome", self.home)
        if not Path("/var/lib/clr-installer/offline-content").exists(): self.page(stack, "Desktops", self.desktops)
        self.page(stack, "Packs", self.packs)
        self.page(stack, "Packages", self.packages)
        self.page(stack, "Gaming", self.games)
        self.page(stack, "Graphics", self.graphics)
        self.page(stack, "Settings", self.settings)
        if "--settings" in sys.argv:stack.set_visible_child_name("Settings")
        self.refresh()
        self.connect("delete-event", self.close_window)
        self.connect("destroy", lambda *_: Gtk.main_quit())

    def page(self, stack, name, fill):
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        box = column(12)
        box.set_border_width(18)
        fill(box)
        scroll.add(box)
        stack.add_titled(scroll, name, name)

    def row(self, box, title, detail, action, callback):
        frame = Gtk.Box(spacing=14)
        frame.get_style_context().add_class("item")
        words = column(4)
        words.pack_start(label(title, "item-title"), False, False, 0)
        words.pack_start(label(detail, "item-note"), False, False, 0)
        frame.pack_start(words, True, True, 0)
        b = button(action, callback)
        frame.pack_end(b, False, False, 0)
        box.pack_start(frame, False, False, 0)
        return b

    def home(self, box):
        hero = column(4)
        hero.get_style_context().add_class("hero")
        hero.pack_start(label("Clean Linux", "hero-title"), False, False, 0)
        hero.pack_start(label("1.0 preview  /  Clear Linux 43800", "hero-sub"), False, False, 0)
        box.pack_start(hero, False, False, 0)
        box.pack_start(label("Make yourself at home", "heading"), False, False, 0)
        packs=Path('/var/lib/clean-install/packs')
        if packs.is_file():
            keys={k.split()[0].lower():[a for _,a in apps] for k,(_,apps) in PACKS.items()}
            keys['gaming']=[STEAM,BOTTLES]
            picks=list(dict.fromkeys(app for name in packs.read_text().split() for app in keys.get(name,[])))
            if picks:
                self.row(box,'Selected during setup',', '.join(picks),'Review',lambda:self.ask_install('Selected software',picks))
        self.row(box,"Software","Browse applications and install updates for your apps.","Open Software",lambda:self.launch(["gnome-software"]))
        self.row(box,"App sources","Enable Flathub for this user in Software.","Enable Flathub",lambda:self.job("Adding Flathub",[["flatpak","remote-add","--user","--if-not-exists","flathub",REF]]))
        report=Path('/var/lib/clean-install/result')
        if report.is_file():
            lines=report.read_text().splitlines()
            for line in lines:
                if line.startswith('retry ') and line[6:] in ('mango','hyprland','niri','plasma','xfce'):
                    key=line[6:]
                    folder='xsessions' if key=='xfce' else 'wayland-sessions'
                    if not Path('/usr/share',folder,'clean-'+key+'.desktop').exists():
                        self.row(box,'Desktop download incomplete','Connect to the internet and retry '+key+'.',
                                 'Retry install',lambda key=key:self.desktop_action('install',key))
                if line=='su1 failed':
                    box.pack_start(label('Security Update 1 was not applied. See /var/lib/clean-install/install.log and the SU1 guide.', 'item-note'),False,False,0)
        self.row(box, "Desktop settings", "Set your display scale, keyboard, sound and power preferences.",
                 "Open settings", lambda: self.launch(["gnome-control-center"]))
        if Path("/var/lib/clr-installer/offline-content").is_dir():
            self.row(box, "Install Clean Linux", "Choose KDE Plasma, XFCE, Hyprland, Niri, MangoWM or Minimal before disk setup.",
                     "Choose desktop", lambda: self.launch(["gtk-launch", "clr-installer-gui"]))
        self.row(box, "Update optional apps", "Check the Flatpaks and graphics runtimes installed for your user.",
                 "Update apps", lambda: self.job("Updating apps", [["/usr/local/bin/cpm", "update", "--apps-only"]]))
        box.pack_start(label("This experimental system uses Intel’s archived OS and kernel. It has no current base-system security update feed.", "item-note"), False, False, 0)

    def packages(self, box):
        box.pack_start(label("Package manager", "heading"), False, False, 0)
        self.query = Gtk.SearchEntry(placeholder_text="Search by name or Flatpak ID")
        self.query.connect("search-changed", self.filter_apps)
        box.pack_start(self.query, False, False, 0)
        self.catalog = {"org.cleanlinux.Frames": "Frame Stats · offline"}
        self.catalog.update({app:name for _, items in PACKS.values() for name,app in items})
        self.row(box, "Application catalog", "Search installed apps and packs immediately. Load Flathub for the full online catalog.",
                 "Load Flathub", self.load_catalog)
        self.row(box, "Restore previous versions", "Restore recorded app and runtime commits from your last update when available.",
                 "Roll back", lambda: self.confirm("Roll back the last app update?", ["rollback"]))
        self.results = column(8)
        box.pack_start(self.results, False, False, 0)

    def load_catalog(self):
        def fetch():
            try:
                subprocess.run(install_commands([STEAM])[0], check=True)
                lines = subprocess.check_output(["flatpak","remote-ls","--user","--app","--columns=application,name",REMOTE],
                                                 text=True, timeout=90)
                apps = dict(line.split("\t",1) for line in lines.splitlines() if "\t" in line)
                GLib.idle_add(loaded, apps)
            except (OSError,subprocess.SubprocessError) as exc:
                GLib.idle_add(self.details,"Catalog unavailable",str(exc))
        def loaded(apps):
            self.catalog.update(apps)
            self.filter_apps()
            self.status.set_text(f"Loaded {len(apps)} Flathub apps")
            return False
        self.status.set_text("Loading Flathub…")
        threading.Thread(target=fetch, daemon=True).start()

    def confirm(self, question, args):
        d = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
                              buttons=Gtk.ButtonsType.OK_CANCEL, text=question)
        answer = d.run()
        d.destroy()
        if answer == Gtk.ResponseType.OK:
            self.job(question.rstrip("?"), [["/usr/local/bin/cpm", *args]])

    def filter_apps(self, *_):
        for item in self.results.get_children():
            self.results.remove(item)
        query = self.query.get_text().strip().lower()
        ids = sorted(set(self.catalog) | self.apps, key=lambda i: (i not in self.apps, self.catalog.get(i,i).lower()))
        matches = [i for i in ids if query in (i+" "+self.catalog.get(i,"")).lower()]
        for app in matches[:30]:
            action = "Remove" if app in self.apps else "Install"
            self.row(self.results, self.catalog.get(app,app.split(".")[-1]), app, action,
                     lambda a=app,op=action: self.confirm(f"{op} {a}?", [op.lower(), a]))
        if not matches:
            self.results.add(label("No matches. Try a shorter name or load Flathub."))
        if len(matches)>30:
            self.results.add(label("Showing 30 matches. Refine your search to see more."))
        self.results.show_all()

    def desktops(self, box):
        box.pack_start(label("Choose a desktop", "heading"), False, False, 0)
        box.pack_start(label("KDE Plasma, Hyprland, Niri and MangoWM use Wayland. XFCE uses X11. Sign out, choose your account, then use the gear menu to change sessions. Hardware can limit the choices. Additional desktops require a download.", "item-note"), False, False, 0)
        for key, title, desc in [
            ("plasma", "KDE Plasma 6", "Wayland · Customizable panels, Dolphin and Konsole"),
            ("xfce", "XFCE 4.20", "X11 · Lightweight desktop with Thunar"),
            ("hyprland", "Hyprland", "Wayland · Dynamic tiling, Waybar, Foot and Fuzzel"),
            ("niri", "Niri", "Wayland · Scrollable columns, Foot and Fuzzel"),
            ("mango", "MangoWM", "Wayland · Dynamic tiling and numbered tags")]:
            folder = "xsessions" if key == "xfce" else "wayland-sessions"
            enabled = Path("/usr/share", folder, "clean-" + key + ".desktop").exists()
            action = "remove" if enabled else "install"
            self.row(box, title, desc, "Disable" if enabled else "Install",
                     lambda key=key, action=action: self.desktop_action(action, key))
        box.pack_start(label("Hyprland, Niri and MangoWM defaults · Super + Enter opens a terminal, Super + Space launches apps, Super + Shift + E exits. Reopen Hello to refresh status. Disabling a session keeps its packages.", "item-note"), False, False, 0)

    def desktop_action(self, action, key):
        self.launch(["/usr/bin/kgx", "--", "/bin/bash", "-c",
                     'echo "Desktop selection: $1 $2"; read -rp "Continue? [y/N] " a; if [[ $a == [yY] ]]; then /usr/local/bin/cpm desktop "$1" "$2"; read -rp "Press Enter to close." a; fi',
                     "desktop", action, key])

    def packs(self, box):
        box.pack_start(label("Optional packs", "heading"), False, False, 0)
        box.pack_start(label("Install only the tools you want. Downloads include shared runtimes from Flathub."), False, False, 0)
        for name, (desc, apps) in PACKS.items():
            ids = [a for _, a in apps]
            b = self.row(box, name, desc + "  " + " · ".join(n for n, _ in apps),
                         "Install", lambda n=name, i=ids: self.ask_install(n, i))
            self.cards.append((b, ids))

    def settings(self,box):
        box.pack_start(label("System and updates","heading"),False,False,0)
        self.row(box,"Compatibility report","CPU, firmware, Secure Boot, storage and graphics devices.","Inspect",lambda:self.terminal(["hardware"]))
        self.row(box,"Offline security update","Verify SU1 and check installed XML and PNG libraries.","Verify",lambda:self.terminal(["security","check"]))
        self.row(box,"Updates","Review application sources and the OS feed status.","Check",lambda:self.terminal(["status"]))
        self.row(box,"Flatpak updates","Update applications and runtimes. The OS feed stays disabled.","Update apps",lambda:self.confirm("Update user applications?",["update","--apps-only"]))
        self.row(box,"Package repair","Verify and repair user Flatpaks and the signed native profile.","Repair",lambda:self.confirm("Repair installed packages?",["repair"]))
        self.row(box,"System snapshot","Capture a read-only snapshot on a Btrfs root. Nested subvolumes are excluded.","Create",lambda:self.terminal(["snapshot","create"]))
        self.row(box,"Power policy","Choose a temporary CPU or platform policy. Availability depends on hardware.","Change",self.power_dialog)
        self.row(box,"Native frame tools","Install signed CPU-optimized frame statistics and log comparison tools offline.","Install",lambda:self.job("Frame tools",[["/usr/local/bin/cpm","native","install","frame-compare"]]))
        self.row(box,"Optional kernel","Check the running kernel and available firmware sets. Experimental kernels require separate preparation.","Inspect",lambda:self.terminal(["kernel","list"]))

    def terminal(self,cmd):
        self.launch(["/usr/bin/kgx","--","/bin/bash","-c",
             '/usr/local/bin/cpm "$@"; read -rp "Press Enter to close." a',"cpm",*cmd])

    def power_dialog(self):
        d=Gtk.Dialog(title="Choose power policy",transient_for=self,modal=True)
        for i,name in enumerate(("Battery","Balanced","Performance"),1):d.add_button(name,i)
        d.add_button("Cancel",Gtk.ResponseType.CANCEL)
        v=d.run();d.destroy()
        if v in (1,2,3):self.terminal(["profile",("battery","balanced","performance")[v-1]])

    def games(self, box):
        box.pack_start(label("Windows games", "heading"), False, False, 0)
        box.pack_start(label("Choose your GPU before opening a launcher. Quit an already running launcher to apply a change."), False, False, 0)
        self.row(box,"Gaming tools","Install GameMode, Gamescope, MangoHud and separate 32-bit and 64-bit Mesa libraries for cpm play.","Install tools",lambda:self.terminal(["game-tools"]))
        self.row(box,"Proton-GE","Manage community Proton versions in ProtonPlus.","ProtonPlus",lambda:self.ask_install("ProtonPlus",["com.vysp3r.ProtonPlus"]) if "com.vysp3r.ProtonPlus" not in self.apps else self.launch(["flatpak","run","com.vysp3r.ProtonPlus"]))
        self.gpu = Gtk.ComboBoxText()
        self.gpu.append_text("System default GPU")
        self.choices = [None]
        for card in self.gpus:
            if gpu_options(card):
                self.gpu.append_text(f"{card[1]}  /  {card[2]}  /  {card[0]}")
                self.choices.append(card)
        prefs = load_preferences()
        active = next((i for i, g in enumerate(self.choices) if g and g[0] == prefs.get("gpu")), 0)
        self.gpu.set_active(active)
        self.gpu.get_accessible().set_name("Game graphics adapter")
        box.pack_start(self.gpu, False, False, 0)
        self.limit = Gtk.ComboBoxText()
        for rate in FRAME_LIMITS:
            self.limit.append_text(f"Frame limit · {rate} FPS" if rate else "Frame limit · Game default")
        rate = prefs.get("fps", 0)
        self.limit.set_active(FRAME_LIMITS.index(rate) if rate in FRAME_LIMITS else 0)
        self.limit.set_tooltip_text("Choose a steady target for games using DXVK or VKD3D-Proton.")
        self.limit.get_accessible().set_name("Windows game frame rate limit")
        box.pack_start(self.limit, False, False, 0)
        self.cache = Gtk.CheckButton(label="Allow up to 4 GiB for the Mesa shader cache")
        self.cache.set_tooltip_text("Keep compiled shaders between sessions to reduce recompilation when the cache fills. Space is used on demand.")
        self.cache.set_active(prefs.get("shader_cache") is not False)
        box.pack_start(self.cache, False, False, 0)
        self.row(box, "Steam / Proton", "Choose a Windows game in Steam. Set a Proton version under Properties → Compatibility if needed.",
                 "Open Steam", lambda: self.play(STEAM))
        self.row(box, "Standalone .exe", "Create a Gaming bottle once, then choose your installer or game. Use Bottles’ drive settings for games that need an entire folder.",
                 "Choose .exe…", self.pick_exe)
        self.row(box, "Bottles", "Manage game environments, DXVK for Direct3D 9–11 and VKD3D-Proton for Direct3D 12.",
                 "Open Bottles", lambda: self.play(BOTTLES))
        self.row(box, "Steam frame times", "Install the MangoHud layer matching Steam’s runtime. Relaunch Steam from Hello to apply the overlay.",
                 "Install overlay", self.install_hud)
        self.hud = Gtk.CheckButton(label="Show MangoHud when launching Steam")
        self.hud.set_active(prefs.get("hud") is True)
        box.pack_start(self.hud, False, False, 0)
        self.limit.connect("changed", self.store_gaming_preferences)
        self.gpu.connect("changed", self.store_gaming_preferences)
        self.cache.connect("toggled", self.store_gaming_preferences)
        self.hud.connect("toggled", self.store_gaming_preferences)

    def store_gaming_preferences(self, *_):
        try:
            save_preferences(self.choices[self.gpu.get_active()], self.cache.get_active(),
                             self.hud.get_active(), FRAME_LIMITS[self.limit.get_active()])
        except OSError as e:
            self.status.set_text(f"Could not save game preferences · {e}")

    def graphics(self, box):
        box.pack_start(label("Graphics drivers", "heading"), False, False, 0)
        for pci, name, driver in self.gpus:
            box.pack_start(label(f"{name}   /   {pci}   /   {driver}"), False, False, 0)
        if not self.gpus:
            box.pack_start(label("No PCI graphics adapter was reported by the kernel."), False, False, 0)
        self.row(box, "Open driver packages", "Install Mesa, OpenGL and firmware bundles. In a live session this sets the installer selection.",
                 "Driver setup", lambda: self.launch(["/usr/bin/kgx", "--", "bash", "-c",
                    "/usr/local/bin/cpm drivers --install; read -p 'Press Enter to close'"]))
        self.row(box, "Vulkan devices", "Read the live driver name, API version and device type. A CPU device indicates software rendering.",
                 "Run check", self.check_vulkan)
        box.pack_start(label("Intel and AMD use the in-kernel drivers and Mesa. Supported NVIDIA cards use Nouveau and NVK. Hardware coverage depends on the archived kernel, Mesa and firmware."), False, False, 0)

    def refresh(self):
        try:
            self.apps = installed()
        except (OSError, subprocess.SubprocessError) as e:
            self.status.set_text(f"Flatpak inventory unavailable · {e}")
        self.filter_apps()
        for b, ids in self.cards:
            ready = set(ids) <= self.apps
            b.set_label("Installed" if ready else "Install")
            b.set_sensitive(not ready and not self.busy)

    def ask_install(self, name, ids):
        missing = [a for a in ids if a not in self.apps]
        if not missing or self.busy:
            return
        d = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
                              buttons=Gtk.ButtonsType.CANCEL, text=f"Install {name}?")
        d.format_secondary_text("Download for this user from Flathub, including required runtimes.\n\n" + "\n".join(missing))
        d.add_button("Install", Gtk.ResponseType.OK)
        answer = d.run()
        d.destroy()
        if answer == Gtk.ResponseType.OK:
            self.job(f"Installing {name}", install_commands(missing))

    def close_window(self, *_):
        if self.busy:
            self.status.set_text("An operation is running. Keep Hello open until it finishes.")
        return self.busy

    def details(self, title, text):
        dialog = Gtk.Dialog(title=title, transient_for=self, modal=True)
        dialog.set_default_size(620, 360)
        dialog.add_button("Close", Gtk.ResponseType.CLOSE)
        view = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        view.get_buffer().set_text(text or "No output returned.")
        scroller = Gtk.ScrolledWindow()
        scroller.add(view)
        dialog.get_content_area().pack_start(scroller, True, True, 8)
        dialog.show_all()
        dialog.run()
        dialog.destroy()
        return False

    def launch(self, cmd):
        try:
            subprocess.Popen(cmd, start_new_session=True)
        except OSError as e:
            self.details("Could not open application", str(e))

    def play(self, app, path=None):
        if app not in self.apps:
            self.ask_install("Steam" if app == STEAM else "Bottles", [app])
            return
        try:
            command = game_command(app, self.choices[self.gpu.get_active()], path,
                                   self.hud.get_active(), self.cache.get_active(),
                                   FRAME_LIMITS[self.limit.get_active()])
            self.launch(command)
        except (ValueError, OSError) as exc:
            self.details("Could not start game", str(exc))

    def pick_exe(self):
        if BOTTLES not in self.apps:
            self.ask_install("Bottles", [BOTTLES])
            return
        d = Gtk.FileChooserNative.new("Select a Windows game or installer", self, Gtk.FileChooserAction.OPEN, "Open", "Cancel")
        filt = Gtk.FileFilter()
        filt.set_name("Windows executables")
        filt.add_pattern("*.[eE][xX][eE]")
        d.add_filter(filt)
        if d.run() == Gtk.ResponseType.ACCEPT:
            self.play(BOTTLES, d.get_filename())
        d.destroy()

    def install_hud(self):
        if STEAM not in self.apps:
            self.ask_install("Steam", [STEAM])
            return
        try:
            ref = hud_ref()
            self.job("Installing MangoHud", [["flatpak", "remote-add", "--user", "--if-not-exists", REMOTE, REF],
                       ["flatpak", "install", "--user", "--assumeyes", "--noninteractive", REMOTE, ref]])
        except (ValueError, OSError, subprocess.SubprocessError) as e:
            self.details("MangoHud setup", str(e))

    def check_vulkan(self):
        def work():
            try:
                p = vulkan_report()
                result = p.stdout + p.stderr
            except (OSError, ValueError, subprocess.SubprocessError) as e:
                result = str(e)
            GLib.idle_add(self.details, "Vulkan report", result)
        threading.Thread(target=work, daemon=True).start()

    def job(self, name, commands):
        if self.busy:
            self.status.set_text("Wait for the current operation to finish.")
            return
        self.busy = True
        self.status.set_text(name + "…")
        for b, _ in self.cards:
            b.set_sensitive(False)
        def finish(error):
            self.busy = False
            self.status.set_text(name + (" failed" if error else " complete"))
            self.refresh()
            if error:
                self.details(name, error)
            return False
        def run():
            log = deque(maxlen=40)
            try:
                for command in commands:
                    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                          text=True, errors="replace") as proc:
                        for line in proc.stdout:
                            log.append(line)
                        if proc.wait():
                            raise RuntimeError("".join(log) or f"{command[0]} returned {proc.returncode}")
                GLib.idle_add(finish, None)
            except (OSError, RuntimeError) as exc:
                GLib.idle_add(finish, str(exc))
        threading.Thread(target=run, daemon=True).start()

def main():
    marker = config_dir() / "welcomed"
    if "--first-login" in sys.argv and marker.exists():
        return
    css = Gtk.CssProvider()
    css.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    window = Hello()
    window.show_all()
    if '--settings' in sys.argv:
        for widget in window.get_child().get_children():
            if isinstance(widget,Gtk.Stack):widget.set_visible_child_name("Settings")
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.touch()
    Gtk.main()

if __name__ == "__main__":
    main()
