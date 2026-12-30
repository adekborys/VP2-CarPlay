# VP2-CarPlay

An independent investigation into running Apple CarPlay on the Continental Uconnect VP2 in a 2017 Citroën Jumper. The only target is firmware **13.00.80.01**. The goal is to use Maps or Waze with the phone locked, control the session by touch, handle navigation prompts and calls, and return safely to the factory interface.

**P02C · Native wired CarPlay through the original USB port.** The target uses the existing VP2 hardware and an iPhone cable. Carlinkit and AutoKit development is paused. Preserve [P02B](research/P02B-results.md) as a contingency only if direct operation proves technically impossible.

**P04 · Offline prototype only.** The owner's phone exposed no configuration with both usbmux and standard CDC-NCM. The next question is whether VP2 can request mode 4 and select the newly advertised configuration without displacing a factory service. Keep project files off vehicle USB drives. [Results and builds](research/P04-results.md) · [USB evidence](docs/P04-USB.md) · [PC-only instructions in Polish](docs/P04-owner.md).

| Area | Current evidence |
|---|---|
| Factory USB | Stock requests 2, Audio + HID on the measured phone. Windows selected 4, mux and Apple Ethernet. A non-claiming GNU USB callback DLL passed synthetic ARM926 checks. Actual VP2 selection, ownership and RealVNC build remain open. |
| Apple authentication | The iPod service imports all four ICI operations. Factory settings associate ICI1 with entIPodDRM. The software mentions a v2 chip. Physical revision and CarPlay authorization remain unknown. |
| NBT components | The [integrated fixture](docs/P04-session.md) connects TLS over mux, lockdown, iAP2 SYN, simulated authorization, NCM, IPv6 TCP and RTSP to screen data and HID. No live trust or authentication. |
| Screen and audio | 600 generated frames plus six after reconnect on Windows, NBT prompt ducking, call mute and synthetic mic packetization. The ARM replay remains separate. |
| Vehicle | Owner confirmed Bluetooth playback and track changes. USB music, projection, recovery and hardware performance remain untested. |

## Try the host checks

For the direct build use the [P04 reproduction steps](research/P04-results.md#reproduction). The earlier [diagnostic](docs/diagnostic.md) also runs on mock data.

On Windows x64 with Python 3.11+ and the .NET Framework 3.5 feature already available, run this from the repository root. No firmware or hardware is needed.

```powershell
python tools/p02.py --host
```

Inspect the simulated pages in `local/p02/mock-0.png` through `mock-7.png` and `pattern.png`. They contain example values. For the CE build, optional ARM tools, exact dependencies and test limits see [Building and operating the diagnostic](docs/diagnostic.md).

## Help with the research

Useful contributions include reproducible host tests, documentation of CE USB configuration selection, and OEM evidence for the factory Apple authentication interface. Read [CONTRIBUTING](CONTRIBUTING.md) before posting. Keep firmware, vendor libraries, device identities and private logs off GitHub.

- [P02 results and source review](research/P02-results.md) · [Module boundaries](docs/architecture.md)
- [P01 baseline in Polish](research/P01-results.md) · [Roadmap](ROADMAP.md) · [Known issues](KNOWN_ISSUES.md)
- [Test log](TESTLOG.md) · [Development log](DEVLOG.md) · [Changes](CHANGELOG.md)

This project has no affiliation with Apple, Continental or Stellantis. The [direct module](src/Direct/COPYING) uses GPLv3. See [component terms](research/P02C-results.md#sources-and-terms) and [Hyundai notices](NOTICE-P02B.md). No project-wide license has been selected. Public visibility alone does not grant a general reuse license.
