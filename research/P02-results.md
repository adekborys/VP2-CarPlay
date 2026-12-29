# P02 · VP2 Diagnostic Tool v0.1 and platform evidence

29 December 2026 · Continental VP2 · Citroën Jumper 2017 · 13.00.80.01 only

Base commit `f3ff56c904d4cc92ec1f3e1db5cfe88321fc75f5`

**Decision.** The managed diagnostic and a separate native build experiment are reproducible on the host. Vehicle execution remains blocked pending owner approval, an authorized launch path and a tested recovery method. CarPlay, a usable authentication service and accelerated AVC decoding remain unconfirmed.

## Reproduction and results

See [build prerequisites, operation and exit](../docs/diagnostic.md) and [module ownership](../docs/architecture.md). Run from the repository root on Windows x64 with CPython 3.12.10 and C# compiler 8.00.50727.9149. The first command needs no firmware. The optional ARM preparation requires network access.

```powershell
$py = '.\local\py\python.exe'
& $py tools/p02.py --host
& $py tools/p02.py --test
& $py tools/p02_arm.py --prepare --test
& $py tools/p02_arm.py --test
```

For the static check, use an authorized local ZIP as described in the build guide. To regenerate the inventory in a fresh checkout, use the following pinned Enhance tree. If it already exists, check the revision and local changes before using it. No other upstream project is required for the build.

```powershell
git clone --no-checkout https://github.com/moppeeer/enhance-uconnect-5.git upstream/enhance-uconnect-5
git -C upstream/enhance-uconnect-5 checkout --detach 71313886697011e7e798bfbb3edc43f553097cda
& $py tools/p01.py
& $py tools/p02_evidence.py
```

P02 used the existing P01 inventory and verified the ZIP SHA-256 again. The evidence script reads the two original fragments and resolves imports from the inventory. It outputs selected labels and offsets only. The original [P01 report](P01-results.md) documents archive layout and coverage.

| ID | Observed result | Boundary |
|---|---|---|
| P02-H1 | PASS. `VP2Diagnostic.exe` 24,576 bytes, IL-only, four CF 3.5.0.0 references with expected identity. `Projection.dll` 4,608 bytes, compiled separately. | No desktop framework references in the CE executable. No application execution on CE. |
| P02-H2 | PASS. Desktop and post-build runs checked six client sizes, edge coordinates, margins, page wrap, exit bounds, idle threshold and tick wrap, CPU and RAM fixtures. All eight report pages rendered. Contact marker, red bar, bitmap pixels and moving bar changed as expected. | Synthetic inputs, offscreen GDI+. No CE P/Invoke, real touch, focus or timing measurements. |
| P02-H3 | PASS. Free Pascal 3.2.2 and GNU WinCE ld produced `Pixel.dll`, 4,748 bytes, PE32 ARM `0x1c0`, CE 6.0, one export and zero imported functions. Unicorn 2.1.4 ARM926 executed 14 calls covering DLL entry and six RGB565 cases with both ARM and Thumb return state. | ARMv4T with interworking and soft float. No OS emulation or proof of OEM ARMV4I loader compatibility. |
| P02-S1 | PASS for static matching. All ten P/Invoke names and five graphics lookups matched named CoreDLL exports. The authentication markers and media subtype counts below were reproduced. | No proof that any API is accessible under device policy. |
| P02-HW | BLOCKED. No VP2, adapter or iPhone session, no driver access and no radio execution. | Owner authorization and hardware procedure outstanding. |

SHA-256 of this local EXE build was `b37fb7786bb0cff322b7caaf95bbf61fd96e585609521e09cef9d0277f960c6c`. Compiler-generated metadata varies across builds. Record the hash of the actual artifact selected for any later review. Host images and the evidence transcript were kept under ignored `local/p02/`.

### Issues encountered

- The default Free Pascal library experiment pulled in startup code and a desktop `kernel32.dll` import. The final build links only a self-contained Pascal unit with an explicit DLL entry and one public function. The GNU linker rejected the symbolic subsystem `windowsce:6.0` and accepted numeric `9:6.0`. Its empty import table contains a single zero descriptor. The validator checks its contents instead of rejecting the table by address alone.
- The native machine field differs from the dominant `0x1c2` in the target image. No compatible OEM SDK was found on this host. Keep native delivery blocked. The diagnostic uses managed IL and the installed CE runtime. The sample DLL is never loaded by it.
- The working tree initially contained the complete P01 changes with an older local HEAD. Git blob comparisons and a clean comparison against the fetched P01 tree confirmed agreement before advancing the local reference. No P01 changes were overwritten.

## Reference and license review

Local clean trees matched `git ls-remote origin HEAD` in each checkout. The following links pin the inspected commits. License scope was checked against license files and notices.

| Project | Commit | Use and restrictions |
|---|---|---|
| [Enhance Uconnect 5](https://github.com/moppeeer/enhance-uconnect-5/tree/71313886697011e7e798bfbb3edc43f553097cda) | `71313886697011e7e798bfbb3edc43f553097cda` | Primary integration reference. LICENSE and THIRD_PARTY_NOTICES.md specify AGPL-3.0-only for original material and separate terms for imports. |
| [BMW CIC](https://github.com/wdijahah/bmw-cic-mmi/tree/0c9c3b160d7c8b5ddc32083ad2b8d2b08844048f) | `0c9c3b160d7c8b5ddc32083ad2b8d2b08844048f` | NOTICE and cpl/LICENSE cover CPL and c64avc under GPLv3 with exceptions. AA and cpl/src/dsp use PolyForm Noncommercial 1.0.0. Other components have their own terms. |
| [BMW NBT](https://github.com/valinet/nbt-aacp/tree/f623ed305e539487b89e45d9303f68cb08422cdd) | `f623ed305e539487b89e45d9303f68cb08422cdd` | LICENSE defaults to PolyForm Noncommercial 1.0.0. NOTICE.md lists src/carplay and specific decoder files under GPL-3.0-only with additional permission. |

The independent diagnostic follows Enhance's restricted reference set, logical geometry, single contact, dedicated close area and resource cleanup. Its standalone lifetime avoids the persistent widget installation. Enhance describes USB delivery and a phone bridge. No WinCE bulk client was inferred from that workflow. BMW QNX device interfaces and platform binaries have no established ABI on VP2.

P02 adds original source and text. No third-party implementation, firmware content, binary dependencies, SDK files, Apple credentials or private logs are distributed. Local tools retain their own terms. Free Pascal and GNU tools use GPL terms with separate RTL terms in COPYING.FPC. innoextract uses zlib/libpng. Unicorn's Python package identifies BSD bindings and a GPLv2 engine. See [tool sources and pins](../tools/p02_arm.py). No broad project license has been granted.

## Apple accessory hardware

Offsets below are byte positions from the start of the uncompressed FRG. They refer to matching tokens, which can be inside longer messages. Evidence is limited to accessible imports, exports and text.

| Layer | Static evidence | Interpretation |
|---|---|---|
| IPDSVC.dll, 4010107 | Exports IPD_Init/Open/Close/Deinit/IOControl. Imports all four functions from IPDACPAPI, plus IHDAPI and BTPairAPI dependencies. An authentication mutex at `0x2768850`, a v2 chip reference at `0x2768A88`, response text at `0x2769342` and AUTHENTICATEV2 at `0x276D176`. | A service coordinates an iPod authentication transaction. A mutex suggests shared ownership. Its exports do not document a public CarPlay identity interface. |
| IPDACPAPI.dll, 4010102 | Exports ICIRead, ICIWrite, ICIReset and ICIPower. Imports CreateFileW and DeviceIoControl. Same device-name marker at `0xAE032C` and in IPDSVC at `0x276A016` in 4010107. | Strong evidence for a service-to-device wrapper. The exact device binding and access policy remain unknown. |
| ENTIPODDRM.dll, 4010107 | Ten ICI stream-driver exports including open, control, read/write and power management. I²C send and transfer diagnostics at `0xA68D04` and `0xA68DB4`. | The combination of names, bus diagnostics and control operations supports a physical accessory-controller hypothesis. No direct import edge establishes the runtime binding. |

[NBT's ACP module](https://github.com/valinet/nbt-aacp/blob/f623ed305e539487b89e45d9303f68cb08422cdd/src/carplay/cp_acp.c) describes a particular BMW I²C ACP 2.0B and supplies identity, version and signing operations to its session. [CIC's interface](https://github.com/wdijahah/bmw-cic-mmi/blob/0c9c3b160d7c8b5ddc32083ad2b8d2b08844048f/cpl/src/common/cp_mfi.h) separates a protocol version and identity provider from the session. Its local provider is file-backed and depends on externally provisioned material. Neither model establishes that VP2 provides a permitted equivalent. The VP2 v2 text alone cannot identify an ACP revision, provisioned permissions or an installed part.

**Assessment.** An existing hardware path is technically plausible. Reuse for CarPlay remains unsupported. Require an authorized hardware inventory, vendor API and ownership documentation, supported protocol generation and confirmation of permitted receiver use under [Apple's MFi program](https://developer.apple.com/carplay/). Stop the direct path if those conditions cannot be met. The diagnostic checks module visibility only. No chip access, credential handling, reset, signing, registry change or security bypass was attempted.

## Jacinto video, DirectShow and DSP

- In 4010107, 14 of 14 ASCII H264 matches and 14 of 15 AVC1 matches have the complete standard FOURCC media subtype GUID suffix. Pairs occur in ADEAACDECODER, ADESBCDMO, BTAVSVC, ENTBACKENDIPSP, k.ADESBCDMO, MP4PARSER and SBCDMO. The remaining `avc1` at `0x2B9C987` also belongs to MP4PARSER. Neither string occurs in the raw 4010102 scan. Repeated subtype tables, even inside audio modules, provide weak evidence for a decoder.
- Quartz and MP4PARSER expose COM class factories. MP4PARSER has no direct DSPLink import. Accepting a container, advertising a subtype and producing decoded frames are distinct capabilities. A dynamic or compressed implementation remains possible.
- entVideoSink and entVideoAppCE each import five DSPLink operations for process attachment, detachment, pool management and address translation. Neither directly imports channel submission or reclamation. Rear-camera checks at `0x1199081` and `0x11B2677`, an NTSC capture marker at `0x119BDBD` and RGB565 layer text at `0x119CDFB` in 4010102 support capture and display use. Avoid interfering with this safety-relevant path.
- In contrast, ADESBCDMO imports message and ring-buffer operations. dspload_jacinto imports process loading and startup. These demonstrate DSP infrastructure. No callable AVC service or spare DSP capacity was identified. No DSP code was loaded. The P01 CIC host result for a single IDR cannot predict VP2 performance.

**Next evidence needed.** With separate approval on a suitable bench, identify permitted filter enumeration and negotiate an AVC input and raw output without registration or system changes. Use a synthetic IDR plus dependent frames, verify pixels and timestamps against a reference, and measure CPU, memory, dropped frames and p95 presentation time. At 30 fps the total budget is 33.3 ms. Require independent evidence of hardware offload. Keep a software fallback and test the optional CPC200-CCPA separately on a PC. An adapter that supplies H.264 still leaves decoding and presentation on VP2.
