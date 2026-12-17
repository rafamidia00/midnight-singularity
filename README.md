# Midnight Singularity 5.2 — Nexus / Radial Connections (Beta 2)

A wallpaper-adaptive rice and GTK control panel for the MangoWC Wayland compositor. Designed by Rafa, powered by vibe coding.

> **Beta:** the original 4.x setup was developed on Fedora. This release adds multi-distro installation profiles, not a guarantee that every distribution or GPU works. The maintainer has run earlier builds on Fedora and CachyOS; the new 5.2 graphical panels are not yet end-to-end tested.

**[Download v5.2-beta.2](https://github.com/rafamidia00/midnight-singularity/releases/download/v5.2-beta.2/midnight-singularity-5.2-universal-beta2.zip)** · [Release notes](https://github.com/rafamidia00/midnight-singularity/releases/tag/v5.2-beta.2) · [Report an issue](https://github.com/rafamidia00/midnight-singularity/issues)

![Version](https://img.shields.io/badge/version-5.2--beta.2-89b4fa) ![License](https://img.shields.io/badge/license-MIT-blue) ![Wayland](https://img.shields.io/badge/Wayland-MangoWC-7f9bbd)

## Screenshots

<img width="1920" height="1080" alt="Midnight Singularity desktop screenshot" src="https://github.com/user-attachments/assets/753c6bc0-cd66-4470-b272-d19d094b61f9" />

<img width="1920" height="1080" alt="Midnight Singularity wallpaper carousel screenshot" src="https://github.com/user-attachments/assets/386ef249-e32d-4a50-bf9f-e2d2052def46" />

## What's new in 5.2 Beta 2

- Radial Bluetooth and Wi-Fi controls with device discovery and wallpaper-adaptive colors.
- Orbit Music with local synchronized lyrics, Atmosphere weather and exclusive panel switching.
- Stellar Orbit animation and a GitHub release checker in Settings.
- Modular CachyOS configuration handling, graphical Polkit support and Fedora `mango-contrib` dependency.

## Install / Instalação

Requires Linux, Python 3.10+, a normal user with `sudo` access for package installation, and MangoWC **0.19.8 or later in the 0.19 series** with text `config.conf` configuration. The installer attempts to install MangoWC if a matching package is in your enabled repositories. It does not add repositories, compile MangoWC, or migrate TOML configurations automatically.

Download and extract the release ZIP linked above. Open a terminal inside the extracted directory containing `install.py`, then run:

```bash
chmod +x install.py
./install.py --plan
./install.py
```

Brazilian ABNT2 keyboard / teclado brasileiro:

```bash
./install.py --keyboard br
```

Log out and select MangoWC in your display manager. If already using MangoWC, press Super+R or log in again. KDE/GNOME and the global Bash configuration are not replaced.

## Distribution profiles

| Family | Package manager | Status |
|---|---|---|
| Fedora / Nobara | DNF | Beta; original rice developed on Fedora |
| Arch / CachyOS / EndeavourOS | Pacman | Earlier builds used on CachyOS with manual adjustments; 5.2 experimental |
| Debian / Ubuntu / Mint | APT | Experimental; MangoWC and newer packages may require manual installation |
| openSUSE | Zypper | Experimental; package availability varies |
| Other / NixOS / immutable systems | Manual | Install dependencies with your distribution's tools, then use `--skip-deps` |

Package names are candidates, checked against enabled package repositories. A missing essential component aborts configuration; missing optional components can disable individual features. APT refreshes its package lists. No forced full-system upgrade, third-party repositories, or AUR installation is performed. On unsupported or immutable distributions, manual installation may require additional adaptation. The script expects `/usr/bin/python3` and a traditional user-local Mango layout.

Ski is optional: on x86_64 RPM/APT systems the installer offers the official pinned v0.7.11 package with a SHA-256 check. The user must approve the download. Elsewhere, an existing Ski installation is used if detected; otherwise Super+E opens Thunar. The installer does not download arbitrary tarballs as root. The release is available from https://github.com/ilyamiro/Ski/releases/tag/v0.7.11.

## Features

- Adaptive wallpaper colors, carousel, GTK settings with animated black hole.
- Waybar islands, app grid, glass effects, Foot terminal and compact Fastfetch.
- CMatrix and Cava palette integration in the Midnight shell.
- Native swaylock session lock with locally rendered black-hole artwork.
- Grim/slurp screenshots, and WF-recorder/FFmpeg H.264 recording when a compatible encoder is available.

## Live wallpapers (new in 5.1)

Press **Super+W** and choose **+ Imagem / vídeo** (add image/video), or add a folder. Supported media includes MP4, WebM, GIF, MKV, MOV and M4V, subject to decoder support. Navigate with the arrows or scroll, press Enter to apply, and press Super+W again or Esc to close. The selected video card previews a short, muted, looping clip; neighboring video cards use a still thumbnail. Image and video thumbnails and color analysis are decoded outside the GTK UI thread. Color filters fill progressively; previews start after a 350 ms navigation pause and obsolete video decodes are cancelled. A bounded 48-thumbnail cache and a 60 FPS carousel drawing target limit resource use. The first scan of a large library can still take time.

Video playback requires [mpvpaper](https://github.com/GhostNaN/mpvpaper) and FFmpeg. The installer checks enabled package repositories for mpvpaper and offers installation if available. If unavailable, install it using your distro's supported packaging or the upstream build instructions. No external repository is enabled automatically and no AUR helper is invoked. Static wallpapers work without mpvpaper.

The player uses all outputs, a muted infinite loop, best-effort hardware decoding, and mpvpaper's automatic pause option (`-p`, compositor-dependent). The first decoded frame is used to generate a consistent adaptive theme and static fallback; colors do not change on every video frame. Imported files are copied into the personal wallpaper library. Files selected from external folders must remain accessible at the original path. The selection is saved and replayed on login. If the player fails during startup or the source is missing, a static frame is used instead. To switch back, select any static image (including the generated wallpaper frame). A later player crash may require selecting the wallpaper again. See `~/.config/mango/midnight/live-wallpaper.log` for playback diagnostics.

The wallpaper overlay uses GTK Layer Shell when supported, with session-scoped single-instance IPC. Without Layer Shell it falls back to a normal window, but the toggle is retained. The graphical behavior, automatic pause and GPU compatibility still need live testing. A video wallpaper may increase GPU/CPU usage and power consumption.

## Nexus — connections, media and information

- Click the network indicator or the Bluetooth indicator next to it. The shared radial connection overlay has a central radio toggle, real device/network buttons connected by curved lines, bottom Internet/Bluetooth tabs, and wallpaper-adaptive colors. Select a node then Connect or Disconnect; use the arrows for more than six entries. NetworkManager (`nmcli`) provides Wi-Fi scanning, radio control, connect/disconnect; a Foot terminal asks for credentials when needed. Bluetooth uses BlueZ (`bluetoothctl`) for power, discovery and connections to paired devices; pairing and PIN confirmation open Blueman. There is no automatic pairing or password storage. Ethernet is not disabled by the Wi-Fi controls. If your system uses a different network manager, use its native tools.
- BlueZ and NetworkManager services must already be running for the corresponding features. On systems with Bluetooth hardware, if the installed BlueZ service is inactive, you can enable it explicitly with `sudo systemctl enable --now bluetooth.service`. The installer does not switch network backends or automatically enable system services.
- The media panel, Atmosphere calendar/forecast and connection overlay are mutually exclusive. Click the same panel again to close, or use Esc. The music panel uses playerctl/MPRIS, including seek safeguards, and imports local LRC lyrics; no copyrighted lyrics are bundled. The Atmosphere panel requests weather after you choose a city, using Open-Meteo.
- Super+S → **Atualizações e informações** queries the public GitHub release list asynchronously, including prereleases. It displays the latest recognized version and release notes, with a link to the releases page. It does not download or execute installers automatically.
- The settings artwork is an animated star with an orbiting black hole. The Waybar launcher uses a lightweight animated glyph sequence. The existing Zen integration is retained when its optional helper/profile already exists; new users can install the included `midnight-zen-theme.py` separately.
- On Fedora, `mango-contrib` supplies `mmsg`. If it is missing, run `sudo dnf install mango-contrib` and rerun the installer. On modular CachyOS setups, the installer backs up local included configurations, comments out conflicting Midnight bindings, and asks before disabling Noctalia autostart. `--replace-noctalia` explicitly authorizes that change. The full installer tries to start an existing graphical Polkit agent or LXQt PolicyKit without weakening authorization.

For existing 5.1 Beta 2 installations, use the included `midnight-nexus-hotfix.py` to add the panels without replacing compositor configuration. Close music, weather, wallpaper and settings panels before installation. The full installer is preferred for fresh systems. The patch installs missing client packages unless `--skip-deps` is specified.

## Keybindings

| Keys | Action |
|---|---|
| Super+Space / Super+D | Apps |
| Super+Enter | Terminal |
| Super+E | Ski or Thunar |
| Super+W | Toggle wallpaper carousel |
| Super+S | Settings |
| Super+L | Lock |
| Super+V | Notifications (SwayNC required) |
| Print / Shift+Print | Full screenshot / region |
| Super+Ctrl+R or Ctrl+Alt+R | Start/stop recording (no audio by default) |
| Super+R | Reload Mango (default binding) |

Recording uses a regular key chord instead of the modifier-only shortcut in 4.5 to avoid accidental triggering. Recordings go in `Midnight Recordings` under the XDG Videos directory. The recorder selects the first enabled output if detected. Screencopy, H.264 support and session locking depend on compositor/driver and package versions. Always verify that locking works before leaving the machine unattended.

## Monitor / keyboard

Existing monitor rules are preserved; no universal 240 Hz override is applied. To opt in to the fastest advertised refresh rate at the current resolution, from an active MangoWC session with no existing monitor rules:

```bash
./install.py --skip-deps --max-refresh
```

Confirm each proposed monitor rule. This skips rotated/negative-position outputs. Use the settings panel's wdisplays button if installed. Without `--keyboard`, the existing configuration (or compositor default) is preserved. UI labels are currently mostly Portuguese; English documentation and XKB layout choice are included, not full UI localization.

## Backup / rollback

Each installation prints the exact restore command and saves a manifest and copies of managed files in `~/.config/mango/midnight/singularity-backups/`. Run the printed command using the downloaded installer, for example:

```bash
./install.py --restore ~/.config/mango/midnight/singularity-backups/BACKUP_NAME
```

This restores managed configuration, not system packages installed by the package manager. For a full personal backup (including wallpaper library), also archive `~/.config/mango`. Do not publish your personal archive; it may contain local file paths and private images.

## Diagnostics

- `./install.py --help` — options
- `./install.py --plan` — read-only package/distro plan
- `./install.py --skip-deps` — use manually installed dependencies
- `./install.py --no-ski` — skip the optional external download
- `~/.config/mango/midnight/waybar.log`, `singularity-launch.log`, `recording.log`, `singularity-lock.log` — troubleshooting

Targeted tests cover syntax, mock distro selection, mock Foot parser and monitor discovery, simulated installation/reinstallation/rollback with temporary config paths, real FFmpeg frame extraction when available, video/image state switching, mocked renderer startup/fallback, and Unix socket toggle. The Nexus tests additionally cover release selection, mocked Wi-Fi/BlueZ output, module idempotence, real three-panel IPC and modular binding conflict handling. Actual Bluetooth hardware, package transactions, GTK rendering, live release API calls, locking and recording have not been tested in this environment. Report the distro, Mango version, relevant sanitized logs, and reproduction steps when filing an issue.

Upstream components retain their own licenses. Keep the existing repository MIT LICENSE when publishing this update; no third-party binaries are bundled.

## Updating from 5.2 Beta 1

Run `python3 midnight-radial-hotfix.py` from the extracted release to replace only the Nexus connection helper and update the version display. Close the connection and settings panels first. The patch preserves the bar, keyboard, monitor, and other local settings and prints a rollback command. Use `install.py` for fresh installations.
