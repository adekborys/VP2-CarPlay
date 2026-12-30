# P02B · Fastest path to working CarPlay

29 December 2026 · Continental VP2 · 2017 Citroën Jumper · 13.00.80.01 only

Base `7eb9e660f9e23368b2c3e075375bdcfb871e5771`. [P01 inventory](P01-results.md), [P02 platform work](P02-results.md), [notices](../NOTICE-P02B.md), [bench and rollback checklist](../docs/P02B-bench.md).

## Decision

**Use a receiver adapter and prioritize USB access.** The first bench candidate is a Carlinkit CPC200-CCPA. Prefer a verified, vendor-supported AutoKit client if a non-persistent mode can be demonstrated. The inspected ARM build is plausible at the PE level. Its USB setup and dynamic dependencies prevent clearance for use on VP2. In parallel, the MIT Hyundai sources now produce a native offline VP2 prototype. No live CarPlay, USB hardware, performance on VP2 or safe radio launch has been demonstrated.

A confirmed, already authorized CE bulk interface is the highest-value missing evidence. Without it, both clients face the same obstacle. Direct iPhone authentication, a new protocol stack and BMW DSP loading are outside this route.

## AutoKit discovery and static compatibility

| Candidate | Evidence and disposition |
|---|---|
| 2019.06.27-2715 | Public WinCE distribution linked by the [TomTop report](https://www.mustang6g.com/forums/threads/tutorial-carplay-on-tomtop-unit-wince-6-0.143951/). The historical HTTP link returned a 14,607,896-byte RAR. No publisher signature or independent provenance confirmation. Inspected in memory only. No redistribution rights assumed. |
| 2021.01.13:5130 | [CCPW issue](https://github.com/Veyron2K/Carlinkit-CPC200-Autokit-Reverse-Engineering/issues/4) identifies a community folder. Public metadata lists a 361 KB AutoKit.exe dated 13 January 2021, box.reg and the CE USB driver pair. No confirmed publisher authorization for the mirror. Metadata only. No inferred PE compatibility. |
| 2022 label | [Reinaldo Soares, Reiaudio](https://reiaudio.com.br/projeto-apple-carplay-e-android-auto-em-central-multimidia-original-antiga/) reports experiments on Tinnos systems. The public OneDrive download returned HTTP 401. No authenticated access attempted. Neither the version nor the CPU was verified. |
| Current AutoKit downloads | [CCPA](https://www.carlinkit.com/ccpa) and [CCPM](https://www.carlinkit.com/ccpm) product pages specify Android. No current signed ARMV4I WinCE release was identified there. |

The TomTop author reports map display, Bluetooth audio and problems with navigation voice and Siri. Reiaudio reports trouble returning after using factory functions. The CCPW issue reports black screens on resume with some revisions. These are leads for testing on other equipment. Neither their radio-specific launch methods nor updates are suitable here.

### 2019 archive

SHA-256 `fa5127ad2e1b6b195f6b203c4be2bac49836aeffe9aa6f2563f9acdd9c0a3a81`. Two executables are different files despite identical sizes and matching version strings.

| File | Bytes or image | SHA-256 or key evidence |
|---|---:|---|
| AutoKit.exe | 367,616 file | `694a663267cadd75c89e7a65f04c347dd275f7fd83abde376bf76d44168d522c` |
| AutoKit-2.exe | 367,616 file | `f0df6c6414e6689137574e5ce07cf08d0e025f9af83cb761fa2c3d4da4fc4748` |
| CEUSBBOX.DLL | 61,440 image | 57 imports resolved, USBDeviceAttach, USBInstallDriver, USBUnInstallDriver, stream operations |
| ceusbkwrapper.dll | 28,672 image | 25 imports resolved, 24 exported functions including device enumeration, claim, bulk, cancellation and release |
| libBoxUSB.dll | 65,536 image | 48 imports resolved, host_init, host_recv, host_send and host_close |

The two EXEs and three USB libraries have CE subsystem 9, version 6.0, ARM/Thumb machine `0x1c2` and ARMV4I build markers. A non-VP2 Atlas VI SDK is indicated. Across 88 parsed PE files, 57 target `0x1c2` CE 5.0, 24 target `0x1c2` CE 6.0, five target `0x1c0` CE 6.0 and two target `0x1c0` CE 3.0. RC.DLL and RCVEC.DLL lack normal PE32 headers and were excluded. No package scripts, registry files, update payloads or executables were run.

**Imports.** Each EXE has 431 entries across CoreDLL (227 ordinals), ole32 (6), Uigeardll2 (193), PALinterface2 (2) and Thread (3). The last three and Communicatedll2 are bundled. Their transitive static imports matched by name or ordinal against the local package and P01 Windows/XIP inventory. This establishes symbol availability in the image, subject to P01 coverage. Ordinal semantics, calling conventions, device policy, dynamically loaded DLLs and active drivers remain unverified.

**RAM.** Each EXE reserves 65,536 stack bytes and 1,048,576 heap bytes in the PE header. SizeOfImage is 417,792 bytes. One EXE with its four statically required bundled DLLs totals 1,351,680 mapped bytes. avcodec-56, avutil-54 and swscale-3 would add 4,079,616 bytes if all loaded. A single 800 × 480 YUV420 frame needs 576,000 bytes and an RGB565 surface needs 768,000 bytes. These figures describe distinct allocations or reservations. They cannot be added to claim a minimum working set. No trustworthy minimum RAM specification or measurement was found.

**Video and audio.** CoreDLL imports include CreateDIBSection, BitBlt and wave input/output functions. The EXE also references H.264, FFmpeg, GStreamer, DirectDraw and platform-specific video DLLs. The package contains ARMv5, ARMv6 and NEON strings in avcodec. They cannot establish safe runtime dispatch on ARM926EJ-S. Seven modules name COREDLL without an extension. Assuming it resolves to coredll.dll, 20 modules still have gaps. Thirteen reference libgstaudio, two libgstrtsp, four msdkcore and one DDRAW (DirectDrawCreate). These paths may be optional. GDI rendering and software decode are plausible, with no demonstrated selection or speed.

**USB is the stop condition.** BOX.REG identifies `1314:1520` and a client registration for the supplied driver. The EXE references that file and imports RegCreateKeyExW, RegSetValueExW, RegDeleteKeyW and ActivateDeviceEx. The wrapper references a CBX stream device. libBoxUSB names UkwIssueBulkTransfer. The VP2 inventory has no identified matching bridge. This does not prove a write on every startup. It prevents asserting a safe, zero-write launch. Do not run either EXE, import the registry file, copy DLLs to Windows, register drivers or modify the package. Ask for vendor documentation of a supported existing-driver mode. No safe minimal binary adaptation was established.

## Adapter choice and CE driver assessment

| Device | What is known | Decision |
|---|---|---|
| [CPC200-CCPA](https://www.carlinkit.com/ccpa) | Aftermarket Android receiver. [Santa Fe observations](https://github.com/cluth17/window-ce-mips-carplay-starter/blob/6f0e70cb85fe35aa6162fbc992d2629c2f98cfee/docs/CARPLAY.md) document one unit with software 2025.10.15, 800 × 480 CABAC, controls, audio and heartbeat. | First choice for a returnable PC bench unit. Confirm revision, power, descriptors, wired iPhone operation and real projection. No WinCE guarantee. |
| [CPC200-CCPM](https://www.carlinkit.com/ccpm) | Different wired product. Reiaudio comments mention a Ford installation and Android Auto. | Alternate only with proof for the exact client and hardware revision. |
| CPC200-CCPW | Community WinCE reports including failures after returning to the app. | Lower priority. Do not transfer firmware or assume identical commands. |
| Wireless conversion adapters that require factory CarPlay | Require a working receiver in the car. | Unsuitable for creating the receiver. |

The Santa Fe notes mention `1314:1520` or `1314:1521`. Only the first appears in the analyzed AutoKit registration. The IDs do not establish a product model. The PC probe discovers a unique vendor-class bulk pair instead of assuming endpoint numbers. A Microsoft [USBDeviceAttach](https://learn.microsoft.com/en-us/previous-versions/windows/embedded/ms923216%28v%3Dmsdn.10%29) client receives a function table and uses [bulk transfers](https://learn.microsoft.com/en-us/previous-versions/windows/embedded/ms902169%28v%3Dmsdn.10%29). These older CE references describe the model. VP2 exports 13 USBD functions including host attachment and registration, without a direct application bulk API. Installed mass-storage, HID and MTP support does not provide a generic pipe.

The [historical libusb CE backend](https://android.googlesource.com/platform/external/libusb/+/97df42b3a1365bed017183594736334de888d290/libusb/os/wince_usb.c) dynamically requires the same family of Ukw functions. It still needs a compatible underlying provider. Neither a matching CE wrapper nor a supported generic application interface was found in the P01 inventory. Investigate OEM-supported access first. No private driver was installed or loaded.

### Factory USB bindings checked on 30 December 2026

[The offline reader](../tools/p02b_bindings.py) verifies the complete 13.00.80.01 ZIP hash, locates image 0019 in 4010102.FRG and walks its XIP file tables. It checks the source hashes of the local LZX decoder and Santa Fe hive parser before loading them. Only the boot and default hives are decompressed in memory. No hive is saved or mounted. The script counts DLL registrations under `Drivers\USB\LoadClients` only. The HID subtree has a separate branch with the same name.

| Static input | Expanded bytes | DLL registrations | Vendor-independent | Fully generic |
|---|---:|---:|---:|---:|
| boot.hv | 90,112 | 0 | 0 | 0 |
| default.hv | 487,424 | 33 | 7 | 1 |

No first-level selector starts with vendor 4884 (hex 1314), including decimal pairs `4884_5408` and `4884_5409`. No device or interface selector explicitly specifies class 255. This is the class required by our conservative PC probe, pending actual descriptors. Neither hive contains case-insensitive UTF-16LE markers for CEUSBBOX, ceusbkwrapper, libBoxUSB, USB_Box or libusb.

The sole fully generic DLL registration selects `MtpHostUsbCdd.dll`. P01 found `USBDeviceAttach`, `MHU_Read`, `MHU_Write` and `MHU_IOControl` exports there. The names do not document a raw bulk contract, prove that the driver accepts an adapter or show which device wins at runtime. Do not open an MTP stream as a Carlinkit transport or replace its binding. These are factory defaults. Provisioning and runtime registration could differ. Obtain a documented OEM application interface or a supported non-persistent receiver before a live VP2 trial.

**PC preflight.** `--descriptors-pc` reads the active configuration through [PyUSB](https://github.com/pyusb/pyusb/blob/master/usb/core.py) and prints numeric descriptors only. It skips compilation, interface claims and application traffic. Descriptor reads may still issue standard USB control requests. The mock verified cleanup after both a valid and an empty configuration with zero bulk I/O. It rejected endpoint zero, missing and ambiguous pairs. The CLI rejected combining the two hardware modes. This host lacked PyUSB in its embedded interpreter and Windows reported zero connected candidate IDs. No physical transfer was attempted.

## Source review and adaptation

All six local HEADs matched remote HEAD during P02B. [License texts and attribution](../NOTICE-P02B.md) cover the local dependencies and the changes made here.

| Source | Revision | Assessment |
|---|---|---|
| [Santa Fe](https://github.com/cluth17/window-ce-mips-carplay-starter/tree/6f0e70cb85fe35aa6162fbc992d2629c2f98cfee) | `6f0e70cb85fe35aa6162fbc992d2629c2f98cfee` | 47 tracked paths, MIT. Reused the original protocol, C decoder and RGB565 conversion directly. |
| [Grandeur](https://github.com/Suoliman/WindowsCE-car-mod/tree/fd9702c9453d69aafa13ae3b087ea8d6b9f07f53) | `fd9702c9453d69aafa13ae3b087ea8d6b9f07f53` | 49 paths, MIT. Adapted its PE construction to a freestanding multi-object ARM build. |
| [LAN2100](https://github.com/debeliakvitalii-ux/AutoKitMIPS-LAN2100/tree/de43a7f64f2f0bce3b536023558fbdea9c58d9e7) | `de43a7f64f2f0bce3b536023558fbdea9c58d9e7` | 22 paths, no general license. Host QUERY lifetime checks only, no real Jungo provider. |
| [Enhance](https://github.com/moppeeer/enhance-uconnect-5/tree/71313886697011e7e798bfbb3edc43f553097cda) | `71313886697011e7e798bfbb3edc43f553097cda` | AGPL-3.0-only original work. Reference for VP2 viewport, contact handling, focus and exit. |
| [CIC](https://github.com/wdijahah/bmw-cic-mmi/tree/0c9c3b160d7c8b5ddc32083ad2b8d2b08844048f) | `0c9c3b160d7c8b5ddc32083ad2b8d2b08844048f` | GPLv3 c64avc C path, separate host comparison. |
| [NBT](https://github.com/valinet/nbt-aacp/tree/f623ed305e539487b89e45d9303f68cb08422cdd) | `f623ed305e539487b89e45d9303f68cb08422cdd` | Mixed terms. Keep P01's Annex B and reconnect findings. No need for BMW QNX networking or graphics in this receiver path. |

**Hyundai scope.** Inventoried both complete trees and scanned their text sources. Reviewed the decoder interfaces, conditional C fallback, memory sizing, MIPS assembly dependencies, protocol builder, headers, build/link programs, test scripts, examples, safety and integration notes. This is a portability review, not an exhaustive correctness audit. The Santa Fe [case study](https://github.com/cluth17/window-ce-mips-carplay-starter/blob/6f0e70cb85fe35aa6162fbc992d2629c2f98cfee/docs/CASE_STUDY.md) concerns a Mobis Au1300 MIPS system. Its Jungo bridge, factory hooks and installer are absent. Factory message changes, audio-source selection and controller power handling are specific to that unit. The MIPS linker, ordinal lists and cerun emulator do not target ARM. Registry/hive scanners, reporting and installation tools are unnecessary on the VP2 path.

Grandeur uses an OMAP2430. Its home configuration, tile switch, player, HGV encoder, UI headers, preview, generated art workflow and deployment tools address another factory stack. HGV uses indexed, preprocessed differential frames. It cannot decode CCPA AVC. The preview needs external assets. Only the ARM PE strategy carries over. The new writer separates RX code and RW imports/data, eliminates nonzero BSS padding, links the C objects and uses only 21 named imports matched against VP2 CoreDLL. It emits `0x1c0` ARM code with a fixed base, like Grandeur. Windows CE 6.0 loader and private ABI compatibility remain open. A CPU emulator cannot establish either.

**What runs.** [Replay](../src/Replay/ce.c) embeds six source-generated frames with synthetic CCPA envelopes. The pipeline accepts fragmented input up to 1 MiB per message, checks magic and inverted type, separates video metadata, tracks PCM byte counts and events, handles attachment, and encodes scaled touch into memory. It reserves a readable decoder tail and requests an IDR in memory on decode failure. The input contract is one complete Annex B access unit per VIDEO with a single slice. Keep untrusted media out of this prototype. It is not a hardened network decoder. GDI StretchDIBits presents a top-down RGB565 surface in a centered 5:3 viewport. A visible exit, focus-loss handler, Back/Escape and 30-second deadline replace any need for a persistent factory plugin. Windows and GDI were simulated, with no actual CE calls.

The full eleven-message upstream startup sequence was generated only in host memory. It contains file and configuration operations. The separate PC probe permits only Open and heartbeat packets, with no pairing, firmware update, driver changes or payload recording. It does not initiate a complete CarPlay session. The CE replay has no USB binding or audio playback. A live build also needs asynchronous I/O, safe cancellation, decoder isolation from the UI thread, negotiated geometry, discontinuity handling, real touch transmission, audio routing and microphone policy.

## Measured results

Windows x64, PowerShell 5.1, CPython 3.12.10, Zig 0.13.0, FFmpeg 7.1 with libx264, devkitARM GCC 16.1.0, Unicorn 2.1.4. Sources and tools were compiled locally. Neither AutoKit nor external radio binaries were executed.

**P02B-H1.** Both decoders matched FFmpeg on every Y, U and V byte of 360 frames each. The encoder used High profile, CABAC, 8×8 transform enabled, no B frames or weighted P prediction, one slice, one thread and AUD delimiters. Each case includes dependent pictures. CIC NV12 was deinterleaved before comparison. The first five 800 × 480 patterns come from the Santa Fe test design. Seeded inputs and the 400 × 240 case improve repeatability and coverage.

| Pattern | Size | Refs | Santa Fe exact | CIC exact | Host elapsed Santa Fe / CIC, s |
|---|---|---:|---:|---:|---:|
| testsrc2 | 800 × 480 | 3 | 60/60 | 60/60 | 0.312 / 0.302 |
| testsrc2 | 400 × 240 | 1 | 60/60 | 60/60 | 0.109 / 0.078 |
| Mandelbrot | 800 × 480 | 1 | 60/60 | 60/60 | 0.284 / 0.280 |
| Noise | 800 × 480 | 1 | 60/60 | 60/60 | 2.576 / 2.982 |
| Life | 800 × 480 | 4 | 60/60 | 60/60 | 0.532 / 0.592 |
| Scroll | 800 × 480 | 2 | 60/60 | 60/60 | 0.257 / 0.231 |

These are single process wall times including file I/O and different conversions. Santa Fe also processes envelopes and RGB565. They do not rank decoder speed or predict ARM fps. Host allocations were 6,060,800 bytes requested by Santa Fe and 6,369,792 bytes of CIC caller buffers. The default Santa Fe batch of 30 rows exceeded the replay's 7 MiB arena. Setting the existing BATCH option to four fixed the failed initialization with no observed pixel changes. Select Santa Fe for the integrated receiver because its protocol and converter fit, it uses the original portable C branch and has permissive terms.

**P02B-H2.** Synthetic host tests passed for eleven startup messages, heartbeat, microphone header, invalid magic, inverted type, oversize, invalid video state, partial reads, audio counts, touch boundaries and unplug. The separate USB mock selected by direction, rejected ambiguous configurations, counted fragmented responses and wrote Open plus three heartbeats. Windows PnP returned zero connected matches for the two IDs. No physical exchanges.

**P02B-H3.** LAN2100 passed 46/46 assertions with a local Windows threading adapter. The initial POSIX build failed on missing pthread.h. The Windows run used critical sections, condition variables and a joinable worker. It did not run the upstream Linux sanitizers or test Jungo hardware.

**P02B-E1.** VP2Replay.exe measured 96,256 bytes, SizeOfImage 9,281,536. SHA-256 `34ed3558ae8a131ab302deb239d037dd3a87b21a147ebc4d6cf3f8bc659d7c58`. Unicorn ARM926 executed the built PE entry, decoder, conversion and window callback with mocked imports. Six frames matched the host rolling RGB565 checksum `43d31801` in each tap, focus and Escape scenario. The simulated deadline closed after one frame. Each scenario destroyed one window. The checksum is a regression signal, not a panel measurement.

**P02B-HW blocked.** Missing physical CCPA, iPhone session, approved VP2 launch and recovery, authorized USB transport, measured CPU/RAM and GDI behavior. No changes to firmware, bootloader, security, registry or vehicle. No installer.

## Reproduction

Use a private checkout on Windows. [P01](P01-results.md) gives the exact Python, Zig and FFmpeg paths, archive identity, Enhance and CIC checkouts. Generate `local/p01/inventory.json` with `tools/p01.py` using only the authorized 13.00.80.01 ZIP. [P02](../docs/diagnostic.md) describes the optional Unicorn setup with `tools/p02_arm.py --prepare --test`. Set `VP2_ARM` to the directory containing the devkitARM `bin` folder. Use clean local sources. For an empty upstream directory for the new projects run the following.

```powershell
$py = '.\local\py\python.exe'
$repos = @{
 'KodaSec/wince-decompr' = 'd08163aeda0dec22dbcc363dabf80606413d119c'
 'cluth17/window-ce-mips-carplay-starter' = '6f0e70cb85fe35aa6162fbc992d2629c2f98cfee'
 'Suoliman/WindowsCE-car-mod' = 'fd9702c9453d69aafa13ae3b087ea8d6b9f07f53'
 'debeliakvitalii-ux/AutoKitMIPS-LAN2100' = 'de43a7f64f2f0bce3b536023558fbdea9c58d9e7'
}
foreach ($r in $repos.Keys) {
  $d = "upstream/$($r.Split('/')[1])"
  git clone --no-checkout "https://github.com/$r.git" $d
  git -C $d checkout --detach $repos[$r]
  git -C $d ls-remote origin HEAD
}
$env:VP2_ARM='C:/devkitPro/devkitARM'
& $py -B tools/p02b_bindings.py
& $py tools/p02b_usb.py
& $py tools/p02b.py
& $py tools/p02b_arm.py
& $py tools/p02b_emulate.py
pnputil.exe /enum-devices /connected | Select-String 'VID_1314&PID_152[01]' | Measure-Object
```

The USB default is synthetic. The emulator rebuilds the ARM PE and needs the host comparator from the prior commands. Host-only decoder checks require Santa Fe and CIC but no firmware. The scripts place all artifacts in ignored `local/p02b/`. A short decoder run is available with `--quick`.

```powershell
$env:ZIG_GLOBAL_CACHE_DIR="$PWD/local/zig-cache"
$t='upstream/AutoKitMIPS-LAN2100/examples/usb-query-boundary'
.\local\zig\ziglang\zig.exe c++ -std=c++98 -nostdlib++ -Wall -Wextra -Werror -Itools/lan_host -I"$t/include" "$t/src/UsbwareSyncEp0QueryBackend.cpp" "$t/src/akusb01_query_terminal_gate.cpp" "$t/tests/test_drain_withdraw_release.cpp" -o local/p02b/lan.exe
if (!$LASTEXITCODE) { .\local\p02b\lan.exe }
```

For static comparison only, place an independently authorized copy matching the 2019 SHA at `local/p02b/AutoKit.rar`. Windows tar could list the archive but rejected a compression filter. Installed UnRAR 7.13 at `%ProgramFiles%\WinRAR\UnRAR.exe` successfully streamed the selected members. No archive extraction to the executable search path.

```powershell
& $py tools/p02b_autokit.py
```

Detailed local metadata is written to `local/p02b/kit.json`. Do not publish that file, archives, private evidence, binaries, device identifiers or captures.
