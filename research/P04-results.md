# P04 · Native wired USB mode and session integration

30 December 2026 · Citroën Jumper 2017 · Continental Uconnect VP2 **13.00.80.01 only** · base `230a764b5b139f5e6ff9e8410ab91034ba1356c7`

**PARTIAL.** The owner's iPhone offers no usable NBT configuration in the observed state. A mode request followed by fresh selection is supported by three upstream implementations. The factory host can select 2 again even after the phone adds configurations. The decisive question is whether the OEM permits the entire sequence while preserving the stock clients. No evidence rules out the native path. No installation or vehicle launch.

- [Owner measurements, all interface rows and USB negotiation](../docs/P04-USB.md)
- [PC-only command and separate conditional active procedure](../docs/P04-owner.md)
- [Session design, tested boundaries and authorization contract](../docs/P04-session.md)

**31 December 2026 update.** The [owner has since confirmed factory USB iPod playback and controls](P05C-results.md). [P05A](P05A-results.md) stopped before the mode request. The table below records the original P04 scope.

## Results

| Environment | Status | Observation |
|---|---|---|
| Owner's physical iPhone on Windows | PASS | 05AC/12A8, 4 active, 2 Audio + HID, 3/4 mux, 4 Apple Ethernet, no standard mux + NCM configuration. No endpoint details inferred from counts. |
| Owner's physical VP2 | PASS | Bluetooth music and track changes from the radio. |
| Physical VP2 USB music, chosen configuration, mode switch, ACP, projection and recovery | NOT TESTED ON HARDWARE | No P04 code ran on the radio. No change request went to the phone. |
| Windows reader here | PASS | AppleHubPC.exe 11,264 B. One hub, zero Apple devices, zero incomplete. Synthetic detail output and BOS redaction checked. Actual detailed iPhone read pending. |
| Simulated USB | PASS | Initial class layout, 64/512 B models, change request, removal, fresh generation, candidates 5 and 6, stock 2, select 6, NTB16, alt 1, endpoint addresses, unplug. Busy, timeout, wrong Union, stale generation, missing NCM and NTB32-only held. |
| Windows integrated session | PASS | For each packet size, denial, unavailable provider, then 600 and 6 pictures across two lab sessions. 14,622 and 168 NTB16 blocks. Repeated checksums 43d31801 full and 034e56de sampled. HID down/move/up, prompt ducking, media mute, 300 + 3 synthetic mic headers. |
| First integrated run | FAIL | Aborting the screen PCBs enqueued reset frames before the count check. Drained them on the memory link, retained the equality assertion and reran both sizes successfully. |
| GNU ARMv4T session | PARTIAL | session.o 304,908 B after partial link, including the fixture. Unresolved compiler helpers, C runtime, math, time/metrics and mbedtls_platform_entropy_poll. No ARM execution of this object. |
| GNU diagnostic USB DLL | PASS | Build and synthetic ARM926 calls only, see below. |
| RealVNC CE build, supported USB binding, live Apple authorization | BLOCKED | Missing licensed build environment, ownership contract and approved identity service. |
| Regression | PASS | Both CF profiles, six viewports, 9/10 pages, active-value model, conflict and truncation cases. Original TLS and TCP harnesses passed. Rebuilt P03 ARM PE with unchanged SHA, 21 mock imports, both corruptions rejected, tap/focus/Escape checksum 43d31801, timeout after one picture and one close per scenario. Prior libgcc wchar_t warnings remain. |

### Host cost

Windows x64, Zig 0.13.0 -O2 with assertions enabled, generated 800×480 video. One run per packet profile. CPU is process time, working set is process peak, elapsed covers four lab cases. The per-frame clock starts before the screen header and stops on RGB availability, excluding checksum, display and audio. No pacing. These are not VP2 timings.

| USB model | Elapsed ms | CPU ms | Peak working set B | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|
| 64 | 1139.01 | 1140.63 | 6,737,920 | 1.337 | 2.506 |
| 512 | 1144.12 | 1140.63 | 6,750,208 | 1.345 | 2.557 |

Decoder requirement 6,060,800 B inside 7 MiB reserved arena, RGB565 768,000 B, input 1 MiB + 4096 B, NBT TX 209,408 B, RX 67,584 B, three 1,600-frame stereo queues 19,200 B and lwIP heap setting 32,768 B. Reserved capacity can exceed resident pages. Add TLS, mux, pools, stacks, code and OS costs before assessing feasibility. No ARM CPU or RAM measurement.

## Factory contracts · static PARTIAL

[Reader](../tools/p04_factory.py) verifies the [P01 ZIP](P01-results.md) digest through rom.image and uses the pinned LZX reader. XIP addresses are text-relative. PE sites are file offsets. The [P03B selector](P03B-results.md#factory-selection-and-coexistence) and [layout evidence](P03B-results.md#usb-layout-and-binary-evidence) still apply. The slot names combine the CE table order, [RealVNC call sites](https://github.com/RealVNC/CEUSBKWrapper/blob/36d347bc2ecb702a265231483ff9bdce3ac212ca/drv/UsbDevice.cpp) and ARM observations. Name matches alone cannot establish every signature.

| USB_FUNCS byte offset → USBD text | Evidence and use |
|---|---|
| 12/16 → 2e6c/2ed4, 28 → 1e94 | Register/unregister notifications and find interface by table order. Confirm callback quiescence on detach before retaining state. |
| 52 → 3088 | GetDeviceInfo validates r0 then returns the pointer at handle +160 or null. Treat the result as borrowed. No free or cross-generation retention. |
| 56 → 21f0, 60/64 → 36a4/3700, 68 → 3758 | Device request and Get/SetInterface, GetDescriptor. At 3708 and 370c alt and interface come from entry SP+4 and SP. Builds 01/0B and calls 21f0. At 3760–37ac type, index, language, length and buffer come from five stack words. Builds 80/06 and calls the same helper. Supports EP0 in a client context. |
| 92/96/104 → 2050/3618/349c, 112 → 2444 | OpenPipe, abort pipe transfers, ClosePipe and IssueControlTransfer by order. Pipe control must be distinguished from the device request helper. No public app handle was found. |
| 116 → 2650 | IssueBulkTransfer uses r0 pipe, r1 callback, r2 context, r3 flags. With a 108-byte prologue, +108/+112/+116 are size, virtual buffer and physical-address argument. Direction bit 0x80 affects buffer mapping. +271c calls veneer 4f68 resolved to CoreDLL CeAllocAsynchronousBuffer. +27c4 dispatches indirectly to HCD. |
| 128/132 → 2e40/2f60 | IsTransferComplete checks transfer +60. GetTransferStatus takes handle, optional byte and error outputs in r0–r2. Loads +64/+68 only when complete. The pending path can write zeros and return true. Never infer completion from those zeros. |
| 140/144 → 2cf0/39f4 | AbortTransfer tests flag 0x100. CloseTransfer checks pipe membership and pending state. At 3a94 it can call abort with flags zero, then Sleep(1) through 4f78 and retry up to 1,000 times. This is not a guaranteed time bound or proof of callback completion. |

At IPDHID USBDeviceAttach +6004 the 56-byte prologue places the fifth argument at SP+56. The code clears its output, reads interface subclass at r2+10 and branches away for subclass 2. This supports the [documented seven-argument CE callback](https://learn.microsoft.com/en-us/previous-versions/windows/embedded/ms923216%28v%3Dmsdn.10%29). USBHID imports LoadDriver, ActivateDeviceEx and DeactivateDevice. IPDApi IPSGetDeviceInfo +3214 checks two inputs and extracts the top byte of one. IHDAPI IHDGetReportDescriptors +1238 checks r1 and r3 before its helper. No evidence that either exposes generic EP0, active USB configuration or independent bulk pipes. Jacinto +d1a4 still selects by array index. No supported application transaction for atomically replacing the composite configuration was identified.

**Lifetime rule.** A future authorized client must stop new submissions on removal, retain a generation-tagged request, callback context and mapped buffer until cancellation and completion are settled, inspect status and length, close exactly once, then close pipes and release mappings. Bound and validate user buffers, pair CeOpenCallerBuffer/CeCloseCallerBuffer and any required asynchronous mapping, flush and free under the actual CE6 contract. USBD's internal mapping does not prove safe user IOCTL handling. Quarantine an unresolved transfer instead of reusing its memory. The DLL below never transfers data or maps caller buffers. No live cancellation test.

## Minimal DLL and toolchain

[UsbInspect.c](../native/UsbInspect.c) uses 32-bit views of the reviewed fields and compile-time layout checks. [USBDeviceAttach](../native/UsbAttach.s) clears fAcceptControl and returns false. Only a non-null mux alt-zero callback with matching sizes can call slot 52. A private diagnostic word holds configuration count and interface number. VP2LastObservation reads it for the emulator. There is no install export, user service, registration, pipe, transfer or persistent state. This probe cannot observe a phone held solely in configuration 2. It is a laboratory ABI experiment, not a deployable USB transport.

[Builder](../tools/p04_driver.py) uses devkitARM GCC 16.1.0 Thumb ARMv4T soft float and the [P02](P02-results.md) GNU WinCE assembler/linker from the verified Free Pascal distribution. It checks a relocation-free Thumb function at offset zero, embeds it into an ARM wrapper, and uses GNU PE relocations. GNU ld emits 0x1c0. The builder explicitly sets the mixed ARM/Thumb Machine field to 0x1c2 and clears the stale checksum. PE32 DLL, CE subsystem 9 version 6.0, 5,623 B, mapped 24,576 B, two HIGHLOW entries, two named exports and zero imported functions. No static OEM library dependency. Unicorn 2.1.4 ARM926 exercised entry, both exports, ARM and Thumb callback returns, saved r4/SP, valid mux, bad table size, Apple Ethernet and missing slot at 0x10000000 and relocated 0x31000000. Simulated structs and an identity stub replace USBD. This does not verify the CE loader, actual dwCount values, privilege, unloading races or full compiler ABI.

[Microsoft PB SP1](https://www.microsoft.com/en-us/download/details.aspx?id=4097) is an update. [Toradex workspaces](https://developer.toradex.com/windows-ce/knowledge-base/windows-ce-platform-builder-workspace/) require their BSP and tools. No licensed VP2 environment emerged. RealVNC still needs licensed VS2005 SP1 Smart Device C++, CE6 PB, ARMV4I OS design, windows.h, usbdi.h, usbtypes.h, devload.h, generated coredll.lib, ceddk.lib and ws2.lib as applicable, build.exe, CE cl/link and matching C++ exception runtime. No rights inferred from [BetterTools](P03B-results.md#bettertools-and-the-build-decision). The GNU probe avoids those dependencies by design. It does not replace RealVNC.

## Factory Apple service and first launch

**BLOCKED.** IPDACPAPI ICIRead +4b0–544 calls a setup helper and marshals a request before a second helper. Together with entIPodDRM DeviceIoControl and the [IPDSvc reset and four reads](P03-results.md#authentication-evidence), this does not establish a passive query. AUTHENTICATEV2 and comparisons with 1, 2, 3 and 5 are software clues. [NBT](https://github.com/valinet/nbt-aacp/blob/8335a3a701dc3208a65b350b2723714e38d8bf9a/src/carplay/cp_acp.c) maps 3/5 to 2.0B/2.0C and reports 2.0B with protocol 2.0 on BMW. Do not infer either revision on VP2. No calls to ICIRead, ICIWrite, ICIReset or ICIPower. The [VP2](https://fccid.io/Y7OVP2/Internal-Photos/internal-photos-1763749) and [Refresh](https://fccid.io/m/369de850b818fca92d3ee26ef3b7d00e01d0ccb9307670cd7682d3fc521a0bb8.pdf) records yielded no readable marking tied to this board. No matching schematic or service command was verified. Require OEM BOM/reference designator and an authorized cached revision/protocol query with freshness and permission for both sessions. [Provider design](../docs/P04-session.md#authorized-service-contract--blocked).

**RAM launch · BLOCKED.** [Enhance](https://github.com/moppeeer/enhance-uconnect-5/blob/71313886697011e7e798bfbb3edc43f553097cda/usb-autolaunch/README.md) concerns a different build. On 13.00.80.01 the EXE has direct calls to LoadLibraryW at 2930, LoadDriver at 2938 and GetProcAddressW at 27fc. The DLL calls CreateProcessW at d9c. A flag comparison at dc8–dd0 controls a loop with 1,000 ms waits, exit-code inspection and a branch back at e10. One second is a polling interval. No verified application timeout, RAM staging or safe eject follows. The counter path includes WriteFile. No direct CopyFileW import in either reviewed launcher. That does not exclude indirect copying.

The simplest conditional first run is a service-approved launch of only VP2Services.exe from a verified volatile filesystem. Establish OEM permission, sufficient RAM, non-persistence, closed media handles and a known ejection point before freeing the port. No evidence that an arbitrary CE path is volatile. On an equivalent isolated unit rehearse launch refusal, EXIT, delivered Back/Escape, deactivation, USB removal and hung UI. The 90 s idle timer needs a responsive UI. Require an independent OEM supervisor or documented service recovery even when USB and UI are stuck. Verify stock HMI, reverse camera priority, audio, phone and controls before and after every case. Stop on interference. Only after successful rehearsal and owner consent consider the parked vehicle. [Recovery checklist](P03-results.md#first-test-and-recovery--conditional-procedure). No launch media or installer was generated.

## Source review and terms

Git remote heads checked against the following pins. Only pinned local sources are staged. Required Notice: Copyright (c) 2026 the NBT Android Auto contributors. Valentin Radu and contributors, [GPL-3.0-only CarPlay code](https://github.com/valinet/nbt-aacp/blob/8335a3a701dc3208a65b350b2723714e38d8bf9a/NOTICE.md). Preserve [GPLv3](../src/Direct/COPYING), [P03 terms](P03-results.md#reproduction-and-notices) including lwIP 77dcd25a72509eb83f72b033d219b1d40cd8eb95 BSD-3-Clause and Mbed TLS 068ff080b369adfac81509f9b57b2afabaf82dc5 Apache-2.0 option, and [Hyundai notices](../NOTICE-P02B.md). Local staging selects portable functions, removes device/file output and restricts the mic path to synthetic LPCM before sealing. No binary distribution.

| Project and HEAD | Review |
|---|---|
| valinet/nbt-aacp `8335a3a701dc3208a65b350b2723714e38d8bf9a` | Same as P03B remote. Build retains `6a31987b6458e061ff2603c204d737553919c083`. USB unchanged. Newer mixer has configurable duck level, lab uses pinned fixed gain. |
| wdijahah/bmw-cic-mmi `bc395d9ae39124113efd65e2b0f1524db728eba4` | [Changes](https://github.com/wdijahah/bmw-cic-mmi/compare/0c9c3b160d7c8b5ddc32083ad2b8d2b08844048f...bc395d9ae39124113efd65e2b0f1524db728eba4) include QNX locking, recovery, wired lockdown and decoder. CPL GPLv3 reference only. No DSP. |
| shilapi/xcertplay `1298fb35e29ee30e7bd849cb0e751b52aa22a13f` | Unchanged GPLv3, USB comparison and existing report adaptation. |
| RealVNC/CEUSBKWrapper `36d347bc2ecb702a265231483ff9bdce3ac212ca` | Unchanged LGPL-2.1-or-later, RealVNC, Simon Haggett and Toby Gray. Client contracts only. |
| moppeeer/enhance-uconnect-5 `71313886697011e7e798bfbb3edc43f553097cda` | Unchanged AGPL-3.0-only original work. Launcher and UI reference, local FRG reader. |
| cluth17/window-ce-mips-carplay-starter `6f0e70cb85fe35aa6162fbc992d2629c2f98cfee` and Suoliman/WindowsCE-car-mod `fd9702c9453d69aafa13ae3b087ea8d6b9f07f53` | Unchanged MIT. Decoder and existing PE approach. |
| [libusb v1.0.23](https://github.com/libusb/libusb/blob/e782eeb2514266f6738e242cdcb18e3ae1ed06fa/libusb/os/wince_usb.c) `e782eeb2514266f6738e242cdcb18e3ae1ed06fa` | RealVNC et al., LGPL-2.1-or-later. Requires Ukw. HEAD `949e64a5d4b5a660d723b8db88cdb618d18128ef` no longer has this backend. |
| libimobiledevice/usbmuxd `362d747bf7cb63b68900729a62452df9d1a49e68` | Hector Martin, Nikias Bassen, Martin Szulecki, Mikkel Kamstrup Erlandsen. usb.c GPL-2.0-or-3.0. Reference only. |
| libimobiledevice/libusbmuxd `9e277ffea2f43d95e1c39af5a181958547b88592` and libimobiledevice/libimobiledevice `d575e482df84eab43d84cbd8670e63892992bd20` | Bassen, Szulecki and contributors. Client and lockdown files LGPL-2.1-or-later. Reference only. |
| MelonameDaBlueKid/WindowsCE-BetterTools `3e9c58f8e79fb12511a79c519f46cb52e3fd2e8e` | Unchanged, declaration order reference only. No Microsoft code imported. |
| torvalds/linux `f69035c81d74357401522b7e4275fa6d7f482a85` | Diego Giagio's ipheth (BSD-3-Clause or GPLv2), ST-Ericsson and Hans Petter Selasky's cdc_ncm (BSD-2-Clause or GPLv2). [USB comparison](../docs/P04-USB.md) only. |

## Reproduction

From the repository root, Windows PowerShell, use [P03B setup](P03B-results.md#reproduction-and-notices) with clean pinned trees. Windows x64, Python 3.12.10, C# 8.00.50727.9149, FFmpeg 7.1, Zig 0.13.0, devkitARM GCC 16.1.0 and the verified P02 GNU WinCE tools and Unicorn. Keep outputs private. The P04 session and probe builds need no firmware. Static audit, CF and previous PE regression require the approved local material. Run separately and check exit codes.

```powershell
$py = '.\local\py\python.exe'
$env:VP2_ARM = 'C:/devkitPro/devkitARM'
& $py -B tools/p04.py --pc-only
& $py -B tools/p04.py --arm
& $py -B tools/p04_driver.py
& $py -B tools/p04_factory.py --disassemble
& $py -B tools/p03_cf.py
& $py -B tools/p03b_session.py
& $py -B tools/p03_arm.py
& $py -B -c "import sys;sys.path.insert(0,'tools');import p03_wrapper as w;w.prerequisites()"
```

The final prerequisite check exits nonzero here as expected. Omit --arm for the Windows-only session. The optional disassembly prints selected spans locally. Do not post its output. [Owner command](../docs/P04-owner.md). No PC reader invocation is part of the build. No vehicle package.
