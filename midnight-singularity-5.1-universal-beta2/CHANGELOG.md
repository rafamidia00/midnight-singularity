# Changelog

## 5.1.0-beta.2 — Smooth Carousel

- Move image decoding, thumbnail scaling and hue classification off the GTK UI thread.
- Populate color filters progressively in batched updates, preserving the selected card.
- Limit thumbnail cache to 48 entries and prioritize visible cards.
- Debounce video previews by 350 ms; cancel obsolete FFmpeg decoding and reduce preview resolution and frame rate.
- Cap carousel animation at approximately 30 FPS.
- Tested image downscaling, hue classification, FFmpeg cancellation and simulated install/rollback. Real GTK and GPU performance remain unverified.

## 5.1.0-beta.1 — Live Wallpapers Edition

- Added optional mpvpaper playback of local videos, looping without audio.
- Added asynchronous video thumbnails and a short animated preview in the carousel.
- Added persistent live wallpaper selection and adaptive palette extraction from a decoded frame.
- Added startup fallback to a still image when the video or renderer is unavailable.
- Integrated the wallpaper overlay hotfix: fixed Layer Shell surface, Super+W toggle, Escape, single instance per session.
- Retained multi-distro profiles, existing monitor rules, keyboard configuration and backups.

Known limitations: graphical tests and actual renderer playback have not been performed in the build environment. Package availability and automatic pause vary by distribution and compositor. The preview is a short clip, not full-length playback. Live wallpaper frames do not continuously change UI colors.
