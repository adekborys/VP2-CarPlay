# Changelog
## Unreleased
- P03, 2026-12-30. Traced factory Audio/HID selection and Apple version checks. Added separate CF service and lab probes, desktop USB inspection, CE layout checks and a mixed ARM/Thumb offline NBT, lwIP and Hyundai build. [Results and hardware hold](research/P03-results.md).
- P02C, 2026-12-30. Prioritized wired CarPlay on the factory USB port and paused adapter development. Added a factory Apple interface inventory, NBT ARM object builds and simulations, an offline direct screen and touch replay, and a descriptor-only RealVNC source profile. [Results and limitations](research/P02C-results.md).
- P02B, 2026-12-30. Added an in-memory check of factory USB bindings and a separate PC descriptor inspection mode. No explicit receiver binding found in the two factory hives.
- P02B, 2026-12-29. Prioritized a receiver adapter and reusable clients. Added offline AutoKit inspection, a native ARM CE replay build, a PC USB probe and multi-frame comparisons with FFmpeg. [Results](research/P02B-results.md) and [notices](NOTICE-P02B.md). No live device release.
- P02, 2026-12-29. Added VP2 Diagnostic Tool v0.1, reproducible CF and native sample builds, Windows host checks, ARM926 emulation, projection interfaces and [English research notes](research/P02-results.md). Added contributor guidance and a guarded launch and exit checklist. Source only. No installer or hardware release.
- P01, 2026-12-29. Dodano [raport wykonalności](research/P01-results.md), lokalny inwentarz generowany przez `tools/p01.py`, kontrolę referencji i kompilacji `tools/p01_host.py` oraz porównanie dekodera CIC z FFmpeg `tools/p01_avc.c`. Bez instalatora i zmian na VP2.
- Inicjalizacja dokumentacji i zasad projektu. Brak działającego CarPlay.
