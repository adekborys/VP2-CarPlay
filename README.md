# VP2-CarPlay

An independent investigation into running Apple CarPlay on the Continental Uconnect VP2 in a 2017 Citroën Jumper. The only target is firmware **13.00.80.01**. The goal is to use Maps or Waze with the phone locked, control the session by touch, handle navigation prompts and calls, and return safely to the factory interface.

**P02 · Host prototype. There is no working CarPlay receiver or approved radio launch procedure.** No code has been run on the vehicle. Do not put project files on a vehicle USB drive.

| Area | Current evidence |
|---|---|
| VP2 Diagnostic Tool v0.1 | Standalone .NET Compact Framework 3.5 EXE builds locally. Eight report pages and a touch and graphics pattern were rendered with simulated inputs on Windows. |
| Platform | Static evidence for Windows CE 6.0 and ARM926EJ-S. A separate native sample passed ARM926 instruction emulation. Device loading remains unverified. |
| USB and authentication | The image contains USB host components and an iPod authentication path. Application access, installed hardware and CarPlay authorization are unknown. |
| Video and audio | No confirmed VP2 H.264 decoder or audio routing. No latency or throughput measurements on hardware. |
| Transport options | Direct USB and a receiver adapter such as CPC200-CCPA remain research options. Neither has been tested. Screen mirroring is outside scope. |

## Try the host checks

On Windows x64 with Python 3.11+ and the .NET Framework 3.5 feature already available, run this from the repository root. No firmware or hardware is needed.

```powershell
python tools/p02.py --host
```

Inspect the simulated pages in `local/p02/mock-0.png` through `mock-7.png` and `pattern.png`. They contain example values. For the CE build, optional ARM tools, exact dependencies and test limits see [Building and operating the diagnostic](docs/diagnostic.md).

## Help with the research

Useful contributions include reproducible host tests, documentation of authorized CE interfaces, and evidence about available video formats or USB client support. Read [CONTRIBUTING](CONTRIBUTING.md) before posting. Keep firmware, vendor libraries, device identities and private logs off GitHub.

- [P02 results and source review](research/P02-results.md) · [Module boundaries](docs/architecture.md)
- [P01 baseline in Polish](research/P01-results.md) · [Roadmap](ROADMAP.md) · [Known issues](KNOWN_ISSUES.md)
- [Test log](TESTLOG.md) · [Development log](DEVLOG.md) · [Changes](CHANGELOG.md)

This project has no affiliation with Apple, Continental or Stellantis. No project-wide license has been selected. Public visibility alone does not grant a general reuse license.
