# P03 · Native USB and Apple authentication

30 December 2026 · Continental VP2 · Citroën Jumper 2017 · **13.00.80.01 only** · baseline `dd1828986989abf05c0d692949864a723ca2c501`

**Hardware hold.** The factory configuration selector can prefer an iPod configuration without the interfaces needed for wired CarPlay. The physical chip, actual phone configuration, OEM sharing contract and independent recovery path are unknown. No application ran on the VP2. No adapter work, installation, credential handling, ownership change or mode switch.

## Factory USB path

[Offline inspection](../tools/p03_factory.py) rechecks the [P01](P01-results.md) package SHA-256 `d9bd83950b88b70c20271f49d9db2e8eb23eda1305ffa4f4789eee0440606ea8`. It reads image 0019 of 4010102 and PE records in 4010107 in memory. Only the pinned local readers run. Offsets below are relative to the named PE file or the uncompressed XIP code section. The script checks the reviewed instruction spans and resolves ARM direct calls through import veneers. Counts exclude indirect calls and say nothing about runtime frequency.

1. The [P02C USB bindings](P02C-results.md#factory-evidence) put Apple Audio class 1 on IPDHID and HID class 3 on USBHID. A second dispatch occurs under `Drivers\HID\LoadClients\1452\Default\Default\iPod`. It names IPDHID. The iPod HID client key supplies prefix IHD. USBHID has the HID LoadClients path at 0x56c, imports driver loading and activation, and exports USBDeviceAttach and HID stream operations. IPDHID exports both USB and HID attachment functions.
2. **USBCheckConfiguration** at IPDHID text +0x40e4 checks its two arguments and the configuration count. It walks configuration records in order, skips nonzero alternates when counting base interfaces, and tests for both classes 1 and 3 within the same configuration. On the first match it writes the zero-based array index through the second argument and returns true. It returns false on exhaustion. The byte written is independent of bConfigurationValue. The routine does not test FF/FE/02, CDC control 02/0D, CDC data 0A, endpoints or Apple authorization. This is static evidence for one callback. Whether USBD calls it and honors its answer on this vehicle remains open.
3. IHDAPI has 14 exports including attached-device lookup, caps and **HID report** descriptors. IPDApi has 62, including IPSGetDeviceInfo/2, notification, passthrough and A2A operations. Both import CreateFileW and DeviceIoControl. Neither exposes a documented general configuration-descriptor, alternate-selection or bulk pair contract in the inspected interface. IPDHID also imports waveOut and has audio parsing and SetUsbInterface diagnostics. Internal USB capabilities give no app permission. Never call attachment callbacks from an application.
4. First request the licensed OEM declarations and side-effect/ownership rules for attached-device and IPS metadata, then a supported snapshot of configurations and pipe ownership. If the selected configuration includes mux and NCM, check the CDC Union, data alternate, both bulk pairs and shared lifetime before asking for transfers. If it lacks either, require OEM support for configuration selection and re-enumeration. Do not unload the iPod stack or issue the NBT mode request. A read-only HID report path alone cannot provide the [NBT wired transport](https://github.com/valinet/nbt-aacp/blob/6a31987b6458e061ff2603c204d737553919c083/docs/CARPLAY.md). Direct operation remains an open question.

## Authentication evidence

| Component | Evidence in this build |
|---|---|
| IPDSvc.dll | IPD1, order 4512. Imports IHDAPI and all four ICI operations. ARM direct branch counts are 18 read, 2 write, 1 reset and 3 power. CPGUSB_GetAuthResponse at 0x1068e, ICI1 at 0x111d4 and v2 failure text at 0xfc46. |
| IPDACPAPI.dll | XIP CE 6.0. ICIRead, ICIWrite, ICIReset and ICIPower. References ICI1, CreateFileW, DeviceIoControl and critical sections. No exported version-only query. |
| entIPodDRM.dll | ICI1, order 4528. CE 6.0 ARM/Thumb stream driver. IOCTL_ICIRW, I2CWriteRegister and I2CReadRegister markers at 0xac4, 0xb3c and 0xbcc. Registration order cannot prove availability. |

The IPDSvc sequence at 0x4a3b8–0x4a47c contains a reset, delay and four reads. The first result is explicitly compared with 1, 2, 3 and 5. A later result distinguishes 1 and 2. This fits the device version, firmware revision and protocol major/minor order in [BMW NBT cp_acp.c](https://github.com/valinet/nbt-aacp/blob/6a31987b6458e061ff2603c204d737553919c083/src/carplay/cp_acp.c). NBT maps 3 to 2.0B, 5 to 2.0C and 7 to 3.0. BMW observed 3 and protocol 2.0. No comparison with 7 was seen in this VP2 branch. These are candidate interpretations of software behavior. No VP2 silicon measurement or exclusion of other revisions follows.

**Approved identification path.** Obtain the board variant and part revision from the authorized parts record, then ask the OEM to confirm whether the running service exposes cached device, firmware and protocol versions through a supported diagnostic. Require an explicit indication of success and freshness. Keep the iPod lingo and accessory identity version fields separate. If no sanctioned read-only result exists, leave all four fields unknown. The sequence includes reset, so it is unsuitable for passive probing. Do not invoke ICI or read the bus. For later iAP2 and AirPlay, require authorization for this receiver and a broker that serializes both users with IPDSvc, keeps credentials inside the approved service and reports busy/unsupported. Verify each session independently. No external identity, remote signing, or certificate export.

## Build environment and wrapper

[Microsoft's CE 6 PB SP1 page](https://www.microsoft.com/en-us/download/details.aspx?id=4097) requires licensed base CE 6, non-Express VS2005 and VS2005 SP1. Both linked evaluation URLs returned HTTP 404. [VS2005 SP1 identification](https://devblogs.microsoft.com/setup/detecting-visual-studio-2005-service-pack-1/) identifies KB926601. The [R3 rollup](https://www.microsoft.com/en-gb/download/details.aspx?id=55109) requires an installed R3. The [subscription portal](https://visualstudio.microsoft.com/vs/older-downloads/) does not establish access to these versions. [Toradex CE6 SDK 2.1](https://docs.toradex.com/102480) is a board-specific application SDK. Its download led to a license form. No terms were accepted. No confirmed VP2 SDK or matching USB DDK was obtained.

Only the standalone C# 2005 compiler and cross-tools were usable here. No installed PB shell, OS design, matching SDK, usbdi.h, devload.h, build.exe or CE compiler/linker pair. The PATH link.exe belongs to MSYS. The desktop Zig USB headers target Windows NT. No licensed legacy guest image or base installation media were found in the checked locations. No VM was created. With authorized media, use an isolated offline guest supported by those exact installers, no vehicle USB forwarding, snapshot before installation, verify publisher and entitlement, install VS2005 with Smart Device C++, SP1, CE6 PB and applicable updates, then the matching ARMV4I design with USB host support. Check generated coredll, ceddk and ws2 libraries against the target. Keep the guest and vendor files private.

[RealVNC staging](../tools/p03_wrapper.py) builds on P02C. It accepts only an individual alt-zero mux callback within the existing filtered profile to avoid multiple list records. It caps descriptor reads at 16 configurations of 8192 bytes each and checks transfer status, length and close. The DLL uses an existing UKW0 only. Device attachment still accepts control and can perform synchronous descriptor requests. **Lab only.** The inherited filter rejects repeated interface numbers, so some alternate layouts can fail before inspection. No binding is installed.

The following byte offsets and strides are inferred from the selector and enforced as compile-time constraints against the future DDK.

| CE object | Observed fields |
|---|---|
| USB_DEVICE | bNumConfigurations +21, lpConfigs +24 |
| USB_CONFIGURATION | stride 32, bNumInterfaces +8, lpInterfaces +24 |
| USB_INTERFACE | stride 28, alternate +7, class +9 |

**DLL compilation blocked before build.exe.** The [PE audit](../tools/p03_factory.py) can check both DLLs for ARM/Thumb 0x1c2, CE subsystem 9 version 6.0, exports and named/ordinal imports against XIP. It fails closed on unknown modules. No wrapper DLL was produced or checked. Full USB_FUNCS layout, packing, callbacks, kernel/user buffer mappings, exception ABI, removable-device lifetime and loader behavior still require a real DDK and isolated CE run.

## Applications and verification

- **VP2Services.exe**, CF 3.5 IL, 14,848 bytes. Only candidate for future passive evaluation. [Prev from System](../docs/diagnostic.md) queries IPD1, ICI1, IHD*, HID* and UKW0 using [FindFirstDevice](https://learn.microsoft.com/en-us/previous-versions/windows/embedded/aa447798(v=msdn.10)) and FindClose. Both are exported. The [CE32 information structure](https://learn.microsoft.com/en-us/previous-versions/windows/embedded/ms898294(v=msdn.10)) uses 1,584 bytes. Results are presence hints. HID* may belong to another device. No service open, registry access, optional DLL load, private data output or logging by this application. Actual P/Invoke behavior is untested on CE.
- **UsbLabOnly.exe**, CF 3.5 IL, 28,672 bytes. Separate build with an explicit lab banner. Page 10 calls only the staged wrapper list, descriptor, active-value and cleanup functions. Requires a reviewed DLL pair already bound on a lab OS. Reads a single Apple record, checks the active value twice, parses configuration values, interfaces, alternates, Union and endpoint counts, then releases the list and handle. A candidate needs one mux bulk pair and one CDC data pair linked to adjacent control. The displayed alternate is advertised, not evidence of selection. Synchronous calls may block. The stock application has no wrapper reference.
- **AppleHubPC.exe**, desktop only. Uses the Windows hub [descriptor request](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/usbioctl/ns-usbioctl-_usb_descriptor_request) and the same [parser](../src/Diagnostic/UsbSnapshot.cs). No interface claim, device strings or configuration changes. One real PC hub enumerated, zero Apple devices and zero incomplete hubs. PnP also returned zero matches. VID 05AC alone does not establish iPhone identity. A PC result describes that host only.
- **Host tests passed.** CF references and IL, 9/10 report pages, six layouts, exit and pointer checks, separate Audio/HID and mux/NCM configurations, wrong union, all 86 truncated prefixes, zero length and duplicate configuration value. P02 CF and native sample regressions, eight ARMv4T objects, USB simulation, both mux packet sizes, TCP, lockdown XML, 1,028 NCM splits, 95 navigation checks, binary plist and 20,000 Annex B comparisons passed.
- **VP2NativeLab.exe**, 131,072 bytes, 9,437,184 mapped, SHA-256 `c607fd8c167a03bf6ed9281b0e3df07cc5d0a18b29d6bec1c5520c80c24eb7d2`. [Build](../tools/p03_arm.py) selects portable NBT sections from pinned sources. The eight QNX-oriented objects have unresolved platform dependencies. The linked image uses ARMv4T soft float with a real Thumb plist decoder and ARM entry, verified via ELF symbols before PE generation. PE32 0x1c2, CE 6.0 subsystem 9, 21 CoreDLL imports resolved. GNU libgcc reports four numeric helpers built with 4-byte wchar_t versus the application's 2-byte type. No wide strings cross those helper calls. Fixed-base packaging and interworking require CE loader and ABI validation.
- **ARM926 emulation passed.** Independent mux setup, iAP2 parameter/checksum and AirPlay TLV checks. NBT NTB16 receive → lwIP Ethernet/IPv6/UDP → NBT binary plist → avcC → SPS/PPS and Annex B → Hyundai H.264/RGB565. UDP carries a generated setup fixture for this test. Video comes from a separate embedded stream checked by Mbed TLS SHA-256. Corrupting either input independently prevented window creation. Tap, focus loss during drag and Escape each produced six frames with checksum `43d31801`. Timeout exited after one frame. Each normal scenario destroyed one window. P02C replay also passed all four. GDI and CoreDLL were simulated.
- **Still absent.** Live USB, lockdown trust, TLS handshake, OEM authorization, active NCM, TCP sockets, negotiated AirPlay, touch delivery, audio and microphone. The one-shot allocator, synchronous decoder and generated inputs are restricted to offline use. No BMW DSP code or OEM binaries are linked.

## First test and recovery · conditional procedure

[Enhance's launcher description](https://github.com/moppeeer/enhance-uconnect-5/blob/71313886697011e7e798bfbb3edc43f553097cda/usb-autolaunch/README.md) covers a different revision. It describes a removable command list with executable validation, wait selection and arguments. Its plugin installer copies files into the application tree and requires a restart. That installation is excluded. No launcher command, helper, validation substitute or update medium was generated.

In **13.00.80.01**, default.hv registers ALA1 with order 4280. SSW_AUTOLAUNCHER.EXE imports library and driver loading. Its DLL references Hard Disk, Storage Card, AutoLaunch, Autolaunch.txt and COUNT. Reviewed ARM calls include device notifications at 0x1344, ReadFile at 0x8a4/0x159c, WriteFile at 0x900, CreateProcessW at 0xd9c and wait/exit queries at 0xdf0/0xdfc. Treat counter handling as a potential media write. These findings do not establish launcher permission, activation, validation equivalence or a safe eject point.

1. **Stop here today.** Obtain owner approval, exact-build OEM one-shot launch and documented restart/recovery independent of USB. Rehearse failed launch, unresponsive UI, disconnect and normal exit on an isolated matching unit. Record the verified service procedure and responsible operator before vehicle use. Park safely with stable power. Check stock audio, controls, camera and iPod baseline.
2. **Stock phone baseline.** With no launch medium or candidate code, use the normal OEM USB function and one iPhone. Record only attachment, stock iPod behavior and disconnect recovery. Stop at unexpected prompts, update UI, resets or service loss. Do not accept new trust or change settings. Compare privately with the optional PC snapshot.
3. **Passive trial.** Via the verified one-shot route, launch only VP2Services.exe. Verify red EXIT immediately and confirm stock UI. On a second launch use Prev, note listed/unseen by hand. If launch media occupies the only port, end the run. Never pull a running executable's volume. A concurrent phone observation requires an OEM-supported volatile launch independent of that port. No hub, installer, autorun workaround or persistent copy.
4. **Only after that prerequisite**, connect the phone, leave and revisit Device Manager to resample, disconnect and resample again. A change in IHD visibility supports attachment only. Stop on unexpected writes, delays, camera, call or audio interference. Do not load UsbLabOnly or VP2NativeLab on the vehicle.
5. **Exit and recovery.** Use EXIT, delivered Back/Escape or deactivation. The 90-second inactivity limit requires a responsive UI. Confirm process exit before approved media removal. If launch fails, avoid retries. If stuck, use only the preverified independent OEM recovery, then verify normal HMI, camera, controls, audio and iPod attach/detach against baseline. If recovery fails, stop and refer to authorized service. No blind power removal, arbitrary key combination, flash or deletion. A specific restart sequence remains unverified.

## Reproduction and notices

Use the private [P02C setup](P02C-results.md#reproduction), P01 inventory, [CF references](../docs/diagnostic.md) and approved ZIP. Run from the repository root in PowerShell. No hardware is required for builds.

```powershell
$py = '.\local\py\python.exe'
$env:VP2_ARM = 'C:/devkitPro/devkitARM'
& $py -B tools/p02.py --test
& $py -B tools/p02_arm.py --test
& $py -B tools/p02c_factory.py
& $py -B tools/p02c_nbt.py
& $py -B tools/p02c_replay.py
& $py -B tools/p03_cf.py
& $py -B tools/p03_arm.py
& $py -B tools/p03_factory.py local/p03/VP2NativeLab.exe
& $py -B tools/p03_wrapper.py
pnputil.exe /enum-devices /connected | Select-String 'USB\\VID_05AC&PID_' | Measure-Object
.\local\p03\AppleHubPC.exe --apple-pc
```

Only in the licensed isolated PB shell run `& $py -B tools/p03_wrapper.py --build`. With both fresh private DLL paths assigned to `$driver` and `$library`, run `& $py -B tools/p03_factory.py $driver $library`. A successful static check cannot authorize installation.

Remote HEADs rechecked for NBT, RealVNC, Enhance, Santa Fe, Grandeur, xcertplay and CIC matched [P02C pins and terms](P02C-results.md#sources-and-terms) and [Hyundai notices](../NOTICE-P02B.md). Required Notice: Copyright (c) 2026 the NBT Android Auto contributors. Only Valentin Radu and contributors' [GPLv3 CarPlay subset](https://github.com/valinet/nbt-aacp/blob/6a31987b6458e061ff2603c204d737553919c083/NOTICE.md) is staged. Preserve [GPLv3](../src/Direct/COPYING), RealVNC LGPL-2.1-or-later and all source notices. Enhance AGPL-3.0-only remains a design reference and local parser source. The linked lab build uses [lwIP 2.2.1 BSD-3-Clause](https://github.com/lwip-tcpip/lwip/blob/77dcd25a72509eb83f72b033d219b1d40cd8eb95/COPYING), Swedish Institute of Computer Science, and [Mbed TLS 3.6.7 Apache-2.0 option](https://github.com/Mbed-TLS/mbedtls/blob/068ff080b369adfac81509f9b57b2afabaf82dc5/LICENSE), The Mbed TLS Contributors. These pins differ from current development HEADs. Retain their complete licenses, disclaimers and corresponding source for any future distribution review. No binaries, vendor files or private logs are published.
