# P03B · Stock configuration 2 and wired transport

30 December 2026 · Citroën Jumper 2017 · Continental Uconnect VP2 **13.00.80.01 only** · base `20080cf25a255273d2fe7961caf5541e10ba6c13`

**The next measurement is the contents of configuration value 2 on this iPhone and the actual selection on VP2.** The factory image explicitly requests that value for Apple. The static evidence below changes the [P03 interpretation](P03-results.md#factory-usb-path). A live USB session, Apple authorization and independent recovery remain unverified. No radio execution, adapter work, driver installation or registry changes.

## Factory selection and coexistence

[Read-only audit](../tools/p03b_factory.py) checks the P01 ZIP SHA-256 `d9bd83950b88b70c20271f49d9db2e8eb23eda1305ffa4f4789eee0440606ea8`. Offsets refer to the first code section or decoded section data in 4010102.FRG image 0019. No OEM code ran.

1. **default.hv** contains exactly one value named `bConfigurationValue`, DWORD **2**, at `Drivers\USB\LoadClients\1452\Default\Default`. boot.hv contains none. The previous inventory enumerated keys containing DLL names and missed this separate value.
2. **usbh_jacinto.dll** has the UTF-16 name HcdSelectConfiguration at +0xc08. The lookup at +0x8d30–0x8d48 stores its result at object offset 0x9c. At +0xd1a4–0xd1fc the code starts with index zero, calls through this slot for more than one configuration, accepts a successful in-range index and otherwise uses zero. Subsequent power checks and enumeration can still fail.
3. **usbd.dll** exports HcdSelectConfiguration at +0xf10. The value name at +0x5c is referenced through decoded data +0xc8. Three registry lookup paths precede +0x1124–0x1160, where the low byte is matched against each configuration's value at +9 with stride 32. The function returns the matching **array index**. Only the IPDHID export name was found as ASCII in this XIP image, with no UTF-16 USBCheckConfiguration reference. Its Audio/HID heuristic alone cannot predict selection. Dynamic calls elsewhere and runtime registry differences remain possible.
4. The [descriptor parser](../src/Diagnostic/UsbSnapshot.cs) models the Apple entry with fallback to the first descriptor if 2 is absent. It reports the first Audio/HID configuration, unique or multiple link candidates, and what the observed active value offers separately. This assumes the stock key is consulted and descriptors arrive in array order. The model does not observe the controller.

| Observation | Consequence |
|---|---|
| Active value lacks mux or NCM | Stop. A different advertised configuration does not allow a live switch. Require a supported OEM selection path. |
| Both functions present, different interface numbers and distinct endpoint addresses from Audio/HID | Potential coexistence only. Confirm ownership including generic MTP, EP0 serialization, CDC Union, packet sizes, current alternate, notifications and teardown with the OEM. |
| Duplicate address across interfaces, wrong Union, ambiguous bulk pairs, unavailable ownership or busy service | Reject or hold. Never claim Audio/HID, change the configuration, issue 0x52, reset the port, disconnect a client or stop IPDSvc. |

An advertised nonzero data alternate may require SET_INTERFACE even with the correct configuration. Neither the PC tool nor the lab profile sends it. Apple VID alone cannot identify a phone. The PC saw one hub, zero Apple devices and zero incomplete hubs.

## BetterTools and the build decision

Reviewed [README and provenance](https://github.com/MelonameDaBlueKid/WindowsCE-BetterTools/blob/3e9c58f8e79fb12511a79c519f46cb52e3fd2e8e/README.md) and [complete tree](https://api.github.com/repos/MelonameDaBlueKid/WindowsCE-BetterTools/git/trees/3e9c58f8e79fb12511a79c519f46cb52e3fd2e8e?recursive=1) at `3e9c58f8e79fb12511a79c519f46cb52e3fd2e8e`. The [metadata reader](../tools/p03b_inventory.py) counted 35,262 entries. Git blob IDs identify the files in this repository only. No independently authenticated Microsoft tool chain was established.

| Location | Actual inventory |
|---|---|
| bin | 103 files. Author attributes the x86 host tools to CE **5.0** Platform Builder. ARM cl.exe 65,536 B, link.exe 610,304 B. |
| [ce6-ddk/INC](https://github.com/MelonameDaBlueKid/WindowsCE-BetterTools/tree/3e9c58f8e79fb12511a79c519f46cb52e3fd2e8e/ce6-ddk/INC) | 49 files in ce6-ddk. usbdi.h 14,719 B, usbtypes.h 7,065 B, devload.h 11,163 B, usb100.h, usb200.h and usbclient.h present. |
| [ce6-oak](https://github.com/MelonameDaBlueKid/WindowsCE-BetterTools/tree/3e9c58f8e79fb12511a79c519f46cb52e3fd2e8e/ce6-oak) | 386 files. ARMV4I debug and retail each contain 13 graphics libraries. Neither CE6 subtree supplies windows.h, coredll.lib, ceddk.lib or ws2.lib. |
| ce5-standard | 75 direct Lib/ARMV4I libraries, including all three names. README recommends these and CE5 includes for later targets. A subsystem stamp cannot establish CE6 kernel ABI or compiler runtime compatibility. |

The author attributes OAK/DDK to Microsoft PB installations and grants no independent rights. Contrary to the general EULA statement in the README, there is no license or EULA file under bin, ce6-oak or ce6-ddk. The headers refer to the underlying Microsoft agreement. The [CE5 SDK terms](https://github.com/MelonameDaBlueKid/WindowsCE-BetterTools/blob/3e9c58f8e79fb12511a79c519f46cb52e3fd2e8e/ce5-standard/MSFT_SDK_EULA_1033.rtf) scope development and testing to the supplied SDK. Its [MSManifest](https://github.com/MelonameDaBlueKid/WindowsCE-BetterTools/blob/3e9c58f8e79fb12511a79c519f46cb52e3fd2e8e/ce5-standard/MSManifest.txt) lists ARMV4I coredll and ws2. Searches for ceddk.lib, cl.exe, link.exe and ce6-ddk yielded no entries. No entitlement to use this combined distribution was established. No terms accepted, bundle installed, Microsoft files imported into the project or BetterTools executables run.

**Wrapper build blocked before compilation.** The existing authorized CE6 PB shell check reported missing ARMV4I target, OS design, SDK, USB and device headers and build/cl/link tools. A PB-free build would require an authorized tool export including the CE6 SDK/DDK, ARMV4I libraries, C++ runtime and exception support, matching build flags and trusted provenance. The [RealVNC driver recipe](https://github.com/RealVNC/CEUSBKWrapper/blob/36d347bc2ecb702a265231483ff9bdce3ac212ca/drv/sources) uses generated SDK libraries and C++ exceptions with SEH. No driver or user DLL was produced. No conclusion of technical impossibility follows.

## USB layout and binary evidence

The [CE6 type inventory](https://github.com/MelonameDaBlueKid/WindowsCE-BetterTools/blob/3e9c58f8e79fb12511a79c519f46cb52e3fd2e8e/ce6-ddk/INC/usbtypes.h) and [function order](https://github.com/MelonameDaBlueKid/WindowsCE-BetterTools/blob/3e9c58f8e79fb12511a79c519f46cb52e3fd2e8e/ce6-ddk/INC/usbdi.h) were inspected as references. The expected CE32 layout combines 32-bit pointers, DWORD alignment and packed wire descriptors. [P03B staging](../tools/p03b_wrapper.py) extends the P03 compiler checks. These checks still need compilation against authorized headers.

| Object | Expected bytes and offsets | Independent evidence |
|---|---|---|
| USB_DEVICE | 32, count of configurations +21, array +24, active pointer +28 | Jacinto and USBD use +21 and +24 |
| USB_CONFIGURATION | 32, value +9, interface row count +20, array +24 | USBD uses stride 32 and +9. IPDHID uses +24 |
| USB_INTERFACE | 28, alternate +7, class +9, endpoints +20 | P03 selector supports the stride, alternate and class |
| USB_FUNCS | 172, 42 pointers after size | Compressed USBD data decoded in memory. At +0xf0 size 172 precedes 42 distinct aligned targets within USBD text. Slots +4, +8 and +168 match GetUSBDVersion, OpenClientRegistryKey and GetClientRegistryPath exactly |

By table order, GetDeviceInfo +52 → text +0x3088, GetDescriptor +68 → +0x3758, IssueBulkTransfer +116 → +0x2650, GetTransferStatus +132 → +0x2f60, CloseTransfer +144 → +0x39f4. The three export matches support the interpretation. Remaining slot identities, signatures, buffer lifetime and calling convention require independent validation. CoreDLL exports the caller-buffer open/close and asynchronous allocate/free/flush routines at ordinals 2569, 2570, 2571, 2572 and 2607. WS2 exports htonl and htons at 64 and 65.

The [lab filter](../src/Direct/usb_mux.h) accepts only an individual mux alt-zero callback, validates alternate rows separately and excludes ambiguous mux alternates. Staging retains the descriptor IOCTL allowlist and skips allocation of interface claimers. The upstream attachment still accepts control, registers notifications and may read descriptors synchronously. Deployment requires a client association. No such binding was created. This source profile is excluded from the vehicle package.

| PE32, subsystem 9 version 6.0 | Machine | Sections | Relocation directory bytes | Named / ordinal imports | Exports |
|---|---|---:|---:|---:|---:|
| USBHID.dll | 0x1c2 | 4 | 540 | 7 / 44 | 10 |
| IPDSvc.dll | 0x1c2 | 4 | 5,288 | 16 / 130 | 5 |
| entIPodDRM.dll | 0x1c2 | 4 | 340 | 0 / 29 | 10 |
| GNU Pixel.dll | 0x1c0 | 3 | 0 | 0 / 0 | 1 |
| GNU VP2NativeLab.exe | 0x1c2 | 2 | 0 | 21 / 0 | 0 |

All direct imports of the three factory PEs resolved against XIP plus HIDPARSE and BTPairAPI in 4010107. GNU lab imports resolved against CoreDLL. Matching machine and subsystem leave relocation, runtime and loader differences. The RealVNC .def files declare 15 driver and 24 library exports. The optional pair audit checks both DLL flags, relocation directories, expected exports and static imports against known providers. Unknown providers require review. No claim about actual wrapper exports or runtime compatibility.

## Transport results

- **Windows host, PASS.** [TLS harness](../tools/p03b_tls.c) uses NBT mux_send, mux_frame, tcp_send/poll, BIO, stream and lockdown code over an in-memory USB pipe with 13-byte reads. For each 64 and 512 byte packet model, two Mbed TLS 1.2 handshakes completed with fresh random lab PSKs. The local server decrypted StartService and returned a synthetic port. The second stream delivered a wired NBT iAP2 SYN with both checksums verified. Simulated removal propagated a receive failure. Each case took 38 writes and 188 reads. The harness starts with connected TCP state and a shared mux loop. The PSKs exercise transport only. No iPhone trust, real pairing, certificate policy, signing or iAP2 identification was tested.
- **Windows host, PASS.** [Network harness](../tools/p03b_tcp.c) exchanged six NTB16 frames using NBT's transmit queue and fragmented receive path, lwIP Ethernet and TCP over two IPv6 link-local addresses. NBT's RTSP parser waited for the separate binary plist body, decoded 800 × 480 and returned 200 with CSeq 7. One memory netif, fixed Ethernet addresses, no live timers, no OS sockets. This independent fixture does not negotiate AirPlay or establish a session between the two harnesses.
- **Test correction.** Zig 0.13.0 at -O2 defined NDEBUG and disabled C assertions. The first TLS attempt timed out. The new harnesses and P02C host builds now use -UNDEBUG with compile guards on the local assertion-based fixtures. Rebuilt eight ARM objects and the C++98 selector. USB, mux at both packet sizes, TCP sequencing, 1,028 NCM splits, 95 navigation checks, plist and 20,000 Annex B cases passed. The mux filter accepted only interface 2 in a synthetic five-interface configuration with six rows. That interface number is fixture-specific.
- **GNU ARM, partial link.** [Builder](../tools/p03b_session.py) generated relocatable ARMv4T soft-float objects p03b_tls.o (88,912 B) and p03b_tcp.o (92,928 B) including the fixtures. Runtime, libc and compiler helpers remain unresolved. TLS also needs mbedtls_platform_entropy_poll. No fallback randomness. These objects were not executed on ARM.
- **ARM926 emulation, PASS.** Rebuilt P03's separate UDP replay after isolating the new TCP options. Identical SHA-256 `c607fd8c167a03bf6ed9281b0e3df07cc5d0a18b29d6bec1c5520c80c24eb7d2`, same libgcc wchar_t warnings, both corruptions rejected, three six-frame runs at RGB565 43d31801, one-frame timeout and one close per run. CoreDLL and GDI simulated.

## Board identification

The [Continental VP2 FCC exhibit 1763749](https://fccid.io/m/7eb3ab20b014c8dbf913a10646dc939251444881cab3e81c9bfc21929c22f134.pdf#page=2) identifies main-board bottom and top in figures 11–12 and the Bluetooth module in figure 13. [VP2Refresh exhibit 3144652](https://fccid.io/m/369de850b818fca92d3ee26ef3b7d00e01d0ccb9307670cd7682d3fc521a0bb8.pdf#page=4) identifies the bottom Bluetooth area and shielded top in figures 7–8, then the unshielded top in figure 9. The [Refresh block diagram, figure 4](https://fccid.io/m/a8d7c214786dc3a8cd616fbeb32274871e9de64c88cd04968e18629fe329d643.pdf#page=5) associates USB and I²C with a power protection block. That label cannot identify an authentication IC.

Only indexed captions and diagram information were accessible. Direct exhibit downloads returned HTTP 403 and the document viewer did not return usable image pixels. No marking was read. Neither exhibit establishes the Jumper's board revision. Require a matching authorized board record and readable component marking tied to its reference designator, then OEM confirmation of protocol and permitted iAP2/AirPlay operations. The [P03 v2 clues](P03-results.md#authentication-evidence) remain software evidence. No opening the unit, bus probing, resets or credential access.

## Private diagnostics and recovery

[Build and verify](../tools/p03b_kit.py) produces `local/p03b/P03B-HOLD-13.00.80.01.zip` privately. Only PC/AppleHubPC.exe (8,704 B), HOLD/VP2Services.exe (14,848 B), [Polish checklist and observation card](../docs/P03B-proba.md) and SHA256SUMS are allowed. CF references, IL, 9/10 pages, six viewports, exit, descriptor truncation, value versus index, fallback, combined Audio/HID and mux/NCM, conflicting HID interrupt and NCM bulk addresses and a distinct-address control passed. UsbLabOnly.exe (28,672 B) stays outside the archive. The archive and manifest checks passed. Compiler IDs and ZIP timestamps can change.

**Keep the archive off vehicle media.** Only the PC step is available today. Owner permission, validated one-shot OEM launch, equivalent bench rehearsal and recovery independent of USB are mandatory before a vehicle trial. The card covers the occupied port, exit, timeouts, refused launch and stalled UI. No specific restart sequence has been verified. A new driver and an installed launcher are outside scope.

## Reproduction and notices

Use the [P03 private setup](P03-results.md#reproduction) including P01 inventory and authorized firmware, P02 ARM Pixel build, CF references and [pinned P02C host sources](P02C-results.md#reproduction). From the project root in PowerShell, stop on unexpected nonzero exit.

~~~powershell
$py = '.\local\py\python.exe'
$env:VP2_ARM = 'C:/devkitPro/devkitARM'
& $py -B tools/p03b_inventory.py
& $py -B tools/p02c_nbt.py
& $py -B tools/p03b_session.py --arm
& $py -B tools/p03_arm.py
& $py -B tools/p03b_factory.py
& $py -B tools/p03b_wrapper.py
& $py -B tools/p03b_kit.py
& $py -B tools/p03b_kit.py --verify
.\local\p03\AppleHubPC.exe --apple-pc
~~~

An optional local tree JSON argument avoids a network fetch. Omitting --arm runs only the new Windows transports. In an authorized isolated PB shell, `& $py -B tools/p03b_wrapper.py --build` attempts the lab build. Here it stopped at prerequisites. With both fresh DLL paths assigned, use `& $py -B tools/p03b_factory.py $driver $library`. Never install the outputs on VP2.

Required Notice: Copyright (c) 2026 the NBT Android Auto contributors. Valentin Radu and contributors, [GPL-3.0-only CarPlay subset](https://github.com/valinet/nbt-aacp/blob/6a31987b6458e061ff2603c204d737553919c083/NOTICE.md). Compared HEAD `8335a3a701dc3208a65b350b2723714e38d8bf9a` with retained `6a31987b6458e061ff2603c204d737553919c083`. Changes to iAP2 navigation and AirPlay requestUI are outside the selected transport sections. [RealVNC](https://github.com/RealVNC/CEUSBKWrapper/tree/36d347bc2ecb702a265231483ff9bdce3ac212ca) HEAD unchanged, LGPL-2.1-or-later, RealVNC Ltd., Simon Haggett and Toby Gray. Preserve notices and review GPLv3 combination obligations before distribution. [P03 dependency terms](P03-results.md#reproduction-and-notices) apply to lwIP 2.2.1 BSD-3-Clause and Mbed TLS 3.6.7 Apache-2.0 option. [Hyundai and Grandeur notices](../NOTICE-P02B.md). No vendor components, third-party binaries, photographs or private data published.
