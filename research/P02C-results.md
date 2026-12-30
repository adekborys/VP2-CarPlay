# P02C · Wired iPhone on stock VP2 USB

30 December 2026 · Citroën Jumper 2017 · Continental VP2 13.00.80.01 only · base `8e6bceee4a283c68ba0be60b5af1b1b8245dba34`

**Decision.** Develop a native wired receiver on the original port. No extra hardware. Keep [P02B](P02B-results.md) frozen as a contingency only if the direct route proves technically impossible. No such proof exists. No live session or radio deployment has taken place. The actionable questions are who can select and own the phone's USB configuration and whether the factory authentication service can serve this receiver.

## Factory evidence

[Offline reader](../tools/p02c_factory.py) verifies the [P01](P01-results.md) ZIP SHA-256 `d9bd83950b88b70c20271f49d9db2e8eb23eda1305ffa4f4789eee0440606ea8`. It uses the reviewed P02B XIP and hive readers in memory and checks the individual PE modules in 4010107.FRG. No mounted hives, OEM execution, device calls or credential output.

In image 0019 of 4010102.FRG, boot.hv has zero USB DLL bindings and default.hv has 33. Three select Apple VID 1452 (0x05AC), all with default device class.

| Interface selector | DLL | Interpretation |
|---|---|---|
| 1 | IPDHID.dll | Audio class. Exports USBCheckConfiguration, USBDeviceAttach, HIDDeviceAttach and IHD stream operations. Investigate configuration selection here first. |
| 3 | USBHID.dll | HID class. IHDAPI exposes report I/O, sampling rate, audio streaming and charge control to the iPod stack. |
| 8 | NoOpDev.dll | Mass storage selector. No evidence for a generic pipe. |

None of the Apple or vendor-independent entries explicitly selects the multiplexor (FF/FE/02), NCM control (02/0D) or CDC data (0A). The fully generic MTP entry might see other interfaces. Runtime provisioning, priority, rejection and composite-device handling are unknown. IPDApi exports passthrough and A2A sessions. Their names establish neither raw bulk access nor a way to start lockdown. USBD exposes host callbacks and registration, with transfers supplied to clients via a function table. There is no verified application contract for the necessary control and bulk transfers. Keep the iPod, HID and MTP clients intact.

### Apple authentication

| Evidence | What it establishes |
|---|---|
| default.hv | entIPodDRM.dll has prefix ICI and index 1. IPDSvc.dll has prefix IPD and index 1. These distinguish the authentication stream from the iPod service. |
| IPDSvc.dll | CE 6.0, machine 0x1c2. Imports ICIRead, ICIWrite, ICIReset and ICIPower from IPDACPAPI.dll, plus IHDAPI report and audio routines. UTF-16 markers in 4010107 at 0x2768a88 (v2 chip), 0x2769342 (chip response), 0x276a016 (ICI1:) and 0x276d176 (AUTHENTICATEV2). [P02](P02-results.md) also found an authentication mutex. |
| IPDACPAPI.dll and entIPodDRM.dll | The wrapper exports those four ICI operations. The CE 6.0 ARM/Thumb driver has ten ICI exports including open, read, write, IOControl, power and close. I2CTransfer occurs at 0xa68db4. |

**Version finding.** The software supports a v2 authentication path. The installed part, device revision, protocol version, permitted operations and CarPlay authorization remain unknown. Neither inspected PE contains literal 2.0B, iAP2, usbmux, lockdown, CDC-NCM or CarPlay in ASCII or UTF-16LE. The driver's PE target 6.0 describes Windows CE. Strings and registrations cannot identify the fitted silicon or rule out other code paths.

[NBT's own measurement](https://github.com/valinet/nbt-aacp/blob/6a31987b6458e061ff2603c204d737553919c083/docs/CARPLAY.md) was a 2.0B device with protocol 2.0 in a BMW. Its [ACP implementation](https://github.com/valinet/nbt-aacp/blob/6a31987b6458e061ff2603c204d737553919c083/src/carplay/cp_acp.c) distinguishes device revision from protocol major. Both iAP2 and AirPlay call the certificate and signing provider. AirPlay also selects behavior by protocol generation. The BMW result makes a v2 path worth checking. It grants no rights or compatibility to VP2.

Require OEM documentation or approved, non-mutating diagnostics for actual revision and protocol, ownership and serialization, supported identity and signing services, and acceptance by the intended iOS version. Keep certificates and keys inside the authorized boundary. No guessed ICI ABI, raw bus operations, reset, key extraction, alternate identity or external signing service. Stop if the service is busy or unsupported. Check successful iAP2 identification, authentication, CarPlay availability and AirPlay session setup independently.

## Porting decisions

| Layer | Reused implementation and remaining work |
|---|---|
| USB Host | [NBT cp_usb.c](https://github.com/valinet/nbt-aacp/blob/6a31987b6458e061ff2603c204d737553919c083/src/carplay/cp_usb.c) looks for one configuration with mux, NCM control and adjacent data. Its mode request (0x52, index 4) can trigger re-enumeration. The stack must rediscover the phone, select the configuration, set the data alternate setting and open the right bulk pairs. No mode request was issued. The staged source uses memcpy instead of x86 SSE and removes BMW process termination. The USB declarations are NBT's test double. |
| usbmux and lockdown | [cp_lockdown.c](https://github.com/valinet/nbt-aacp/blob/6a31987b6458e061ff2603c204d737553919c083/src/carplay/cp_lockdown.c) provides mux sequencing, XML requests on port 62078, user trust, TLS and com.apple.carkit.service. The host uses the actual sender and request parser with memory I/O. The full object remains unlinked. Review upstream TLS peer authentication and state-file handling before live use. Require explicit trust, protected transient state and cleanup. |
| iAP2 | cp_iap2.c runs the wired link over CarKit, identifies the receiver and announces the session after availability. Only navigation handling was exercised. Replace BMW identity, display, knob, filesystem and cluster assumptions before integration. |
| Network | cp_ncm.c and cp_net_lwip.c supply NTB16 and IPv6 link-local sockets. Verify active endpoints, parameters, MAC, link state, interface lifetime and packet size. The host isolates the actual transmit queue and receive parser. No TCP/IP stack ran. |
| AirPlay | cp_airplay.c, cp_bplist.c and cp_screen.c supply negotiation, property lists and media processing. No real pairing, authenticated stream, clock sync, audio, microphone or event socket was tested. NBT advertises a knob by default. A matched display UUID, touch descriptor and event channel are still required. |

[CIC wired interface](https://github.com/wdijahah/bmw-cic-mmi/blob/0c9c3b160d7c8b5ddc32083ad2b8d2b08844048f/cpl/src/wired/cp_usb.h) separates platform USB from the session. Its full-packet writes use a terminating zero-length packet. NBT splits a mux payload and pads NTB16 blocks. Preserve NBT's tested framing when providing CE I/O. Do not add a second termination scheme, use QNX binaries or load BMW DSP code. [xcertplay](https://github.com/shilapi/xcertplay/tree/1298fb35e29ee30e7bd849cb0e751b52aa22a13f/shared/src/main/java/com/shilapi/xcertplay) separates NCM discovery, CarKit, authentication and input. Its Android framework, CH341, remote and file identities are outside this design.

### CEUSBKWrapper

[RealVNC](https://github.com/RealVNC/CEUSBKWrapper/blob/36d347bc2ecb702a265231483ff9bdce3ac212ca/README.txt) targets CE 6.0. Its user DLL opens UKW0: or activates a device. USBD must already associate the kernel client through LoadClients. No such factory provider was identified. Copying the DLLs cannot provide that association.

[The staging tool](../tools/p02c_wrapper.py) creates a fresh ignored Platform Builder source pair, keeps notices, empties image and registry inputs, checks CE 6/ARM and 32-bit pointers and removes user-library activation and deactivation. The [filter](../src/Direct/usb_profile.h) accepts only individual Apple mux or NCM interfaces in an already matching active configuration. It rejects a whole-device callback, duplicate interface numbers, ambiguous functions and more than 32 interfaces. Adjacent CDC data is NBT's heuristic. Check the union descriptor, alternate settings and endpoints before relying on it. The driver permits only enumeration, release and descriptor/configuration reads. USBD attachment itself may request descriptors.

**This is a diagnostic source profile.** It cannot bootstrap the mode switch or transfer session data. RealVNC's SetActiveConfigValue sends a request without showing a refresh of CE's active configuration. SetAltSetting does not rebuild the endpoint list copied by InterfaceClaimers::Init. OpenPipes uses the active configuration. Validate these lifetimes in an isolated OS design before attempting a data profile. Require single-interface ownership, completion before buffer reuse, cancellation on removal and reacquisition after re-enumeration. A persistent binding would violate this project's constraints.

### Display and input

[VP2DirectReplay](../src/Direct/direct.c) links the NBT Annex B converter directly with the shared [Hyundai path](../src/Replay/video.h). Its fixture is a local big-endian byte count followed by four-byte-length NALs, with SPS/PPS in the IDR access unit. The outer count is for offline playback. It bypasses AirPlay networking, decryption and codec configuration parsing. Reject partial conversion. Only generated 800 × 480 CABAC, one slice per frame, no B pictures or weighted prediction, 1 MiB cap and 4 KiB readable tail. Negotiate compatible video and isolate decoding from the UI before accepting external data.

The [window](../src/Replay/ce.c) shares the Enhance approach to scaling, pointer lifecycle and exit. The direct build excludes cpproto and adapter envelopes. It maps one contact into source pixels 0–799 and 0–479, clamps a drag, ignores initial touches in the margins and releases on exit. The 12-byte report follows xcertplay's two slots with slot 1 inactive. The maxima are a local assumption to match against the advertised HID descriptor. No event reached an iPhone.

## Measurements

- Windows x64, Python 3.12.10, Zig 0.13.0, devkitARM GCC 16.1.0, FFmpeg 7.1 and Unicorn 2.1.4 as in P02B. Eight separate ARMv4T objects plus a C++98 filter object. These use GNU headers, simulated usbdi and upstream dependency headers. They do not constitute a linked Windows CE receiver.
- Synthetic USB transfers passed for full and high speed, timeouts, completion and unplug. Mux lengths 0–2000 at both 64 and 512 bytes gave zero wrong or unterminated frames. TCP sequence tests passed. Lockdown XML covered service port, error and oversized reply. NTB16 covered 1,028 two-part splits with a subsequent block and out-of-range datagram rejection. No lwIP threads or physical device.
- Windows initially lacked POSIX clocks and compatible rename behavior. A host-only adapter uses Windows synchronization and tick time. The staged iAP2 test closes the binary file before replacement. All 95 navigation checks passed. NBT binary plist tests and 20,000 Annex B comparisons plus boundary cases passed.
- ARM926 emulation with simulated CoreDLL and GDI. VP2DirectReplay.exe is 93,696 bytes, mapped 9,277,440 bytes, 21 imports, PE machine 0x1c0, CE subsystem 9 version 6.0. SHA-256 `5a4e17abcc81935e77c88c0be34eee1bea85dc59986ac816e4cc71a55aa05e6f`. Tap 400 × 240, focus loss mid-drag 800 × 480 and Escape 480 × 272 each matched P02B RGB565 `43d31801` over six pictures. Timeout 400 × 300 exited after one picture before touch. Each destroyed one window. The original replay also passed all four regression scenarios after sharing the decoder. No loader, panel or fps claim.
- RealVNC staging passed. DLL compilation stopped before build.exe because the CE 6.0 ARMV4I Platform Builder environment, OS design and USB DDK were unavailable. The GNU ARM toolchain cannot validate that ABI. PC PnP listed zero connected Apple USB matches.

## Hardware hold

No driver, registry, firmware, bootloader or security changes. Before any radio trial, establish the exact OEM-supported one-shot launch, port availability after launch, owner consent, parked bench conditions and verified stock recovery procedure for this revision. Rehearse normal exit, focus loss, cable removal, a stuck worker and failed launch on an isolated equivalent setup. Verify return to stock HMI, camera, audio and iPod after each case and after the documented restart. Require a known-good recovery path independent of the candidate USB client. Stop on any unexpected write, ownership conflict or inability to return. No recovery sequence has been validated on this radio.

## Sources and terms

Remote HEADs of the four requested projects, Enhance and both Hyundai projects were checked on 30 December 2026. The NBT changes since P02B left src/carplay and docs/CARPLAY.md unchanged. The P02B checkout was retained.

- [NBT](https://github.com/valinet/nbt-aacp/blob/6a31987b6458e061ff2603c204d737553919c083/NOTICE.md) `6a31987b6458e061ff2603c204d737553919c083`. Valentin Radu and NBT contributors. Only the GPL-3.0-only CarPlay subset is used. Keep upstream attribution and notices. The additional BMW library permission does not establish a VP2 exception.
- [xcertplay](https://github.com/shilapi/xcertplay/blob/1298fb35e29ee30e7bd849cb0e751b52aa22a13f/LICENSE) `1298fb35e29ee30e7bd849cb0e751b52aa22a13f`, shilapi, GPLv3. AirPlayHid.touchReport adapted to a single VP2 pointer. [CIC](https://github.com/wdijahah/bmw-cic-mmi/tree/0c9c3b160d7c8b5ddc32083ad2b8d2b08844048f/cpl) `0c9c3b160d7c8b5ddc32083ad2b8d2b08844048f`, cpl GPLv3, reference only.
- [CEUSBKWrapper](https://github.com/RealVNC/CEUSBKWrapper/tree/36d347bc2ecb702a265231483ff9bdce3ac212ca) `36d347bc2ecb702a265231483ff9bdce3ac212ca`, RealVNC Ltd. 2012–2013, Simon Haggett and Toby Gray, LGPL-2.1-or-later. The staged driver incorporates a GPLv3 selector. Preserve both licenses and review the combined GPLv3 distribution obligations before any release.
- [P02B notices](../NOTICE-P02B.md) and [pins](P02B-results.md#source-review-and-adaptation) for the MIT Santa Fe decoder and Grandeur PE builder. Enhance's AGPL-3.0-only PhoneMirrorApp.cs is a design reference. The reviewed FRG parser, MIT hive and LZX readers run locally. Mbed TLS 3.6.7 (Apache-2.0) and lwIP 2.2.1 (BSD-3-Clause) supply headers only. [GPLv3 text](../src/Direct/COPYING) applies to the identified direct code. No new permissions for OEM assets or the entire repository are assumed.

## Reproduction

From the repository root use the private Windows setup from [P02B](P02B-results.md#reproduction), its pinned Hyundai, Enhance and decompressor sources, the P01 inventory and the P02 Unicorn environment. Keep the approved ZIP local. The object and host tests alone need no firmware. For fresh P02C source directories run the following.

```powershell
$py = '.\local\py\python.exe'
$env:VP2_ARM = 'C:/devkitPro/devkitARM'
git clone --no-checkout https://github.com/valinet/nbt-aacp.git upstream/nbt-p02c
git -C upstream/nbt-p02c checkout --detach 6a31987b6458e061ff2603c204d737553919c083
git clone --no-checkout https://github.com/RealVNC/CEUSBKWrapper.git upstream/CEUSBKWrapper
git -C upstream/CEUSBKWrapper checkout --detach 36d347bc2ecb702a265231483ff9bdce3ac212ca
git clone --depth 1 -b STABLE-2_2_1_RELEASE https://github.com/lwip-tcpip/lwip.git upstream/lwip
git clone --depth 1 -b mbedtls-3.6.7 https://github.com/Mbed-TLS/mbedtls.git upstream/mbedtls
& $py -B tools/p02c_factory.py
& $py -B tools/p02c_nbt.py
& $py -B tools/p02c_replay.py
& $py -B tools/p02c_wrapper.py
pnputil.exe /enum-devices /connected | Select-String 'USB\\VID_05AC&PID_' | Measure-Object
```

The NBT tool checks lwIP `77dcd25a72509eb83f72b033d219b1d40cd8eb95` and Mbed TLS `068ff080b369adfac81509f9b57b2afabaf82dc5`. The wrapper stages into a fresh local/p02c/CE6-ARMV4I-* directory. To reproduce the DLL prerequisite check use `& $py -B tools/p02c_wrapper.py --build` in an isolated CE 6.0 ARMV4I Platform Builder shell with USB support. It invokes the driver and library subproject builds only when prerequisites are present. Do not integrate the outputs into a vehicle image. For the earlier offline regression run `& $py -B tools/p02b_emulate.py` with the P02B host comparator already built. Keep all local artifacts private.
