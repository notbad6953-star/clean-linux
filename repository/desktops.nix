let p = import ./pkgs {system="x86_64-linux";config = {};overlays=[];};
    common = with p; [mesa libglvnd libxkbcommon xkeyboard_config];
    tiling = with p; [foot fuzzel waybar swaybg xwayland xwayland-satellite mako];
in builtins.mapAttrs (_: ps: map (x: x.outPath) (ps ++ common)) {
  plasma = with p.kdePackages; [frameworkintegration kauth kcoreaddons kfilemetadata kguiaddons kiconthemes kimageformats qtimageformats kio knighttime kpackage kservice kwallet plasma-activities solid libkscreen kde-cli-tools kwrited libplasma qqc2-breeze-style plasma-workspace plasma-desktop plasma-integration plasma-nm plasma-pa kdeplasma-addons kscreen systemsettings kwin breeze breeze-icons kactivitymanagerd kglobalacceld kded kio-extras kirigami konsole dolphin polkit-kde-agent-1 powerdevil qtwayland qtsvg qt5compat qtdeclarative qtbase qqc2-desktop-style layer-shell-qt kscreenlocker milou];
  niri = [p.niri] ++ tiling;
  hyprland = [p.hyprland p.xdg-desktop-portal-hyprland p.hyprpolkitagent] ++ tiling;
  mango = [p.mango] ++ tiling;
  xfce = with p; [xfce4-exo xfce4-session xfwm4 xfce4-panel xfce4-settings xfdesktop xfconf thunar xfce4-terminal garcon xfce4-notifyd xfce4-power-manager xfce4-appfinder xfce4-pulseaudio-plugin tumbler];
}
