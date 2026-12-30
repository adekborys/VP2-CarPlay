# VP2-CarPlay

An independent investigation into running Apple CarPlay on the Continental Uconnect VP2 in a 2017 Citroën Jumper. The only target is firmware **13.00.80.01**. The goal is to use Maps or Waze with the phone locked, control the session by touch, handle navigation prompts and calls, and return safely to the factory interface.

**P02B · Adapter first.** We have a native Windows CE replay prototype and a PC USB probe. No live CarPlay session or vehicle launch has been verified. Do not put project files on a vehicle USB drive.

The fastest candidate is a Carlinkit **CPC200-CCPA** receiver with a compatible host client. We would prefer a verified, non-persistent AutoKit build. The 2019 ARM package includes a registry-dependent driver setup, so we are testing the reusable Santa Fe code while looking for an approved VP2 bulk interface. The adapter can be the final solution.

| Area | Current evidence |
|---|---|
| VP2 Diagnostic Tool v0.1 | Standalone .NET Compact Framework 3.5 EXE builds locally. Eight report pages and a touch and graphics pattern were rendered with simulated inputs on Windows. |
| Native replay | A standalone ARM CE 6.0 PE decodes six synthetic 800 × 480 frames. RGB565 output matched the host in ARM926 emulation. CE calls were simulated. |
| USB | The factory configuration has no explicit Carlinkit binding for the two candidate IDs. PC descriptor and bulk simulations passed. A physical test and an authorized VP2 bulk client are still missing. |
| Video and audio | Santa Fe and CIC each matched FFmpeg on 360 pictures. Audio framing only. Hardware throughput, audio playback and microphone routing are unknown. |
| Direct iPhone path | Deferred. No evidence that factory iPod authentication grants CarPlay receiver rights. |

## Try the host checks

For the current work see [P02B results, build commands and test limits](research/P02B-results.md), [third-party notices](NOTICE-P02B.md) and the [future bench procedure](docs/P02B-bench.md). The most useful contribution is documentation of an existing, authorized WinCE USB bulk interface that requires no registration or registry changes.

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
