[README.md](https://github.com/user-attachments/files/36467547/README.md)
# midnight-singularity
A wallpaper-adaptive MangoWC rice with glass effects, animated black holes, dynamic themes and a multi-distro installer. Powered by vibe coding.
# 5.1 — Live Wallpapers Edition (beta 2)

A wallpaper-adaptive rice and GTK control panel for the MangoWC Wayland compositor. Designed by Rafa, powered by vibe coding.

> **Beta:** the original 4.x setup was developed on Fedora. This release adds multi-distro installation profiles, not a guarantee that every distribution or GPU works. No end-to-end graphical tests on other distributions have been performed.

## Install / Instalação

Requires Linux, Python 3.10+, a normal user with `sudo` access for package installation, and MangoWC **0.19.8 or later in the 0.19 series** with text `config.conf` configuration. The installer attempts to install MangoWC if a matching package is in your enabled repositories. It does not add repositories, compile MangoWC, or migrate TOML configurations automatically.

Download `install.py` and run these commands in its directory:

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
| Arch / CachyOS / EndeavourOS | Pacman | Experimental; update your system normally before installing |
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

## Dependencies
### Fedora dependency notice

The `mmsg` utility is required by Midnight Singularity.

If the installer reports a missing `mmsg` dependency, run:

```bash
sudo dnf install mango-contrib
```

Then run the installer again.

This dependency will be included automatically in the next release.

## Keybindings

| Keys | Action |
|---|---|
| Super+Space / Super+D | Apps |
| Super+Enter | Terminal |
| Super+E | Ski or Thunar |
| Super+W | Wallpaper carousel |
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

Targeted tests cover syntax, mock distro selection, mock Foot parser and monitor discovery, simulated installation/reinstallation/rollback with temporary config paths. Actual package transactions, graphics, locking, and recording have not been tested here. Report the distro, Mango version, relevant sanitized logs, and reproduction steps when filing an issue.

Upstream components retain their own licenses. Choose a license for this project before publishing if you want to grant redistribution rights; no third-party binaries are bundled.

## What's new in 5.1 Beta 2

- Animated wallpapers powered by mpvpaper.
- Adaptive color themes generated from video frames.
- Improved wallpaper carousel performance.
- Asynchronous color filtering and thumbnail caching.
- Super+W toggles the wallpaper selector.
- Fixed duplicate wallpaper selector instances.
- Reduced stuttering during fast navigation.

## Screenshots
<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/753c6bc0-cd66-4470-b272-d19d094b61f9" />
<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/386ef249-e32d-4a50-bf9f-e2d2052def46" />
