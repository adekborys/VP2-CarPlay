# VP2-CarPlay

An independent investigation into running Apple CarPlay on the Continental Uconnect VP2 in a 2017 Citroën Jumper. The only target is firmware **13.00.80.01**. The goal is to use Maps or Waze with the phone locked, control the session by touch, handle navigation prompts and calls, and return safely to the factory interface.

**P02C · Native wired CarPlay through the original USB port.** The target uses the existing VP2 hardware and an iPhone cable. Carlinkit and AutoKit development is paused. Preserve [P02B](research/P02B-results.md) as a contingency only if direct operation proves technically impossible.

**[P05C · Factory Apple integration](research/P05C-results.md).** The owner confirmed stock USB iPod operation. The firmware implements classic iAP commands over HID. Live iAP2 and authorized CarPlay remain unverified. The preferred path combines an OEM-authorized Apple service and audio routing with [P05B's laboratory USB transport](research/P05B-results.md) and the existing NBT work. It requires explicit OEM support for both authentication and USB ownership.

**[P05D-B · HOLD](research/P05D-B-results.md) for bench and vehicle. Do not insert project media into the radio.** The private VP2Diag first-run build only displays a window and accepts EXIT. It has no snapshot, report, USB client, installer or AutoLaunch entry. It has not been run. The 36 ARM926 runs apply only to [P05D-A](research/P05D-A-results.md). A matching spare unit, verified bench wiring and factory authorization, independent recovery and an approved one-time RAM launch without USB are still outstanding. [Instrukcja dla właściciela i warsztatu](docs/VP2-recovery.md).

The [Windows attempt](research/P05A-results.md) stopped with error 50 before MODE4. Do not repeat it. Linux Live is deferred.

| Area | Current evidence |
|---|---|
| Factory USB | Stock requests 2, Audio + HID on the measured phone. Windows selected 4, mux and Apple Ethernet. A non-claiming GNU USB callback DLL passed synthetic ARM926 checks. Actual VP2 selection, ownership and RealVNC build remain open. |
| Apple authentication | IPDSvc calls ICI operations through IPDACPAPI. The driver has separate register read and write paths. Version comparisons include 3 and 5. Actual silicon, protocol, permissions and a passive version query remain unknown. |
| NBT components | The [integrated fixture](docs/P04-session.md) connects TLS over mux, lockdown, iAP2 SYN, simulated authorization, NCM, IPv6 TCP and RTSP to screen data and HID. No live trust or authentication. |
| Screen and audio | 600 generated frames plus six after reconnect on Windows, NBT prompt ducking, call mute and synthetic mic packetization. The ARM replay remains separate. |
| Vehicle | Stock USB and Bluetooth playback, metadata, artwork, steering wheel and radio controls, and audible Google Maps prompts confirmed by the owner. No project application, projection or recovery trial on VP2. |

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
