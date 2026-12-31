# VP2 Diagnostic Tool v0.2

**P05C.** See the [current ARM and CF laboratory instructions](P05C-diagnostic.md). No vehicle launch is cleared. Earlier builds and procedures below are historical.

**P03B hold.** Use the [current package and recovery checklist](P03B-proba.md) for 13.00.80.01. Build with `local\py\python.exe -B tools/p03b_kit.py` and compare with `local\py\python.exe -B tools/p03b_kit.py --verify`. The PC tool models configuration value 2. Only VP2Services.exe is a potential future vehicle candidate. The older P02 launch section below is historical.

[P03](../research/P03-results.md) adds a ninth Device Manager page. **Prev** from System lists visibility of IPD1, ICI1, IHD*, HID* and UKW0 using FindFirstDevice and FindClose. “Listed” establishes a matching registration only. “Unseen / ?” includes denied or unsupported searches. This build never opens a stream. UsbLabOnly is a separate laboratory build with a tenth page and a native dependency. Keep it off the radio.

## Reproduce on Windows

Use a clean checkout and a private working directory on Windows x64. Run commands from the repository root. P02 used Windows PowerShell 5.1, [CPython 3.12.10 x64](https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip) and Microsoft C# 8.00.50727.9149 at `%WINDIR%\Microsoft.NET\Framework\v2.0.50727\csc.exe`. The Windows .NET Framework 3.5 feature provides the v2 compiler. Use an authorized development machine with this prerequisite already present. No policy changes or package installation by the build script.

The examples use the embedded Python archive unpacked in `local/py/`. Alternatively set `$py = 'python'` for an existing 64-bit CPython 3.11+.

```powershell
$py = '.\local\py\python.exe'
& $py tools/p02.py --host
```

This builds and runs a desktop harness against shared drawing, coordinate and data formatting code. It writes synthetic PNGs to `local/p02/`. It does not open a device or call CE APIs.

### Managed CE application

Use only a lawfully held archive you are authorized to analyze and use for local compilation. Never request or upload it here. Place the original file at `firmware/VP2_CO_13.00.80.01.zip`. The build checks SHA-256 `d9bd83950b88b70c20271f49d9db2e8eb23eda1305ffa4f4789eee0440606ea8` before reading the four P01 ranges in 4010107. Each reference has an independent SHA-256 pin in [the build script](../tools/p02.py). A mismatch stops compilation. Keep `local/p02/refs/` private.

```powershell
& $py tools/p02.py --test
if ($LASTEXITCODE) { throw 'CE build or host check failed' }
```

Omit `--test` to build only. Output is `local/p02/VP2Diagnostic.exe` plus the independently compiled `Projection.dll` contracts. Only the EXE belongs to the diagnostic. The script passes absolute paths, `/noconfig /nostdlib+ /optimize+ /warnaserror+` and only the CF 3.5 versions of mscorlib, System, System.Drawing and System.Windows.Forms. This follows the reference isolation used by [Enhance](https://github.com/moppeeer/enhance-uconnect-5/blob/71313886697011e7e798bfbb3edc43f553097cda/apps/headunit-wince/build.ps1).

The EXE is IL-only. The CE Compact Framework runtime supplies the ARM implementation. Do not force x86 or replace Compact Framework references with desktop assemblies. The desktop harness checks the image metadata without executing the CE entry point. Builds reproduce the configuration and checks. Legacy compilers can change timestamps and module IDs between builds.

### Optional native cross-build

```powershell
& $py tools/p02_arm.py --prepare --test
if ($LASTEXITCODE) { throw 'Native build or emulation failed' }
# Subsequent offline runs
& $py tools/p02_arm.py --test
```

`--prepare` fetches three pinned archives over HTTPS, verifies SHA-256 before extraction, and unpacks them in `local/p02/arm/`. Review the URLs and hashes in [p02_arm.py](../tools/p02_arm.py). [innoextract 1.9](https://constexpr.org/innoextract/) unpacks the [Free Pascal 3.2.2 Windows to ARM WinCE cross-kit](https://downloads.freepascal.org/fpc/dist/3.2.2/i386-win32/) without running its installer. [Unicorn 2.1.4](https://pypi.org/project/unicorn/2.1.4/) provides the optional CPU test. These are local development tools. Keep all downloads and outputs private.

The sample compiles `native/Pixel.pas` with `-Twince -Cparmv4t -CTthumbinterworking -CfSOFT` and links its object directly with GNU arm-wince-ld for subsystem 9 version 6.0. It demonstrates fixed-width arguments and an RGB565 conversion. It has no runtime or device imports. The host reads the entry point and export from the linked image and tests both return modes on an emulated ARM926.

**Limit** — The GNU linker emits ARM machine `0x1c0`. VP2 modules generally use `0x1c2`. Interworking tests cannot certify the OEM loader, private ABI or a matching ARMV4I SDK. No header rewriting is performed. Do not deploy `Pixel.dll`. A licensed CE 6.0 ARMV4I platform SDK and vendor confirmation are still needed for native OEM integration.

## Read the report

- **Prev / Next** cycle through nine pages. Reopening a page samples it again. Windows CE version, SYSTEM_INFO architecture and processor type, free and total physical RAM, display DC size, bits per pixel per plane and plane count come from CoreDLL.
- **GDI levels** counts channel changes across a 256-step grey ramp using GetNearestColor. A result of 32 / 64 / 32 is consistent with 5/6/5 quantization. Driver mapping can differ from panel or framebuffer layout. Channel order, stride and actual LCD resolution remain unknown.
- **mapped** means GetModuleHandleW returned a handle. **file** means an entry is visible under `\Windows`. **unseen** means neither check succeeded. ROM layout, permissions or a different path can hide a module. Only listed candidates are checked.
- **export** and **unresolved** describe symbol lookup in the already mapped CoreDLL. **?** indicates a failed or unavailable probe. These checks never load optional libraries, open devices, start COM filters or call Apple, USB, DSP or audio services.
- **Test** shows eight color bars, a checkerboard bitmap and a moving bar. Tap and drag across the pattern. Compare the crosshair, Down / Move / Up and logical coordinates. The counter measures UI paints per second with a requested 50 ms timer. It cannot measure panel refresh or video decoding speed. **Report** returns to the current page.
- The 400 × 240 surface is centered and scaled uniformly to the client area. Margins ignore taps. The app displays no overlay over other applications and requests no hard-key ownership.

## Future supervised launch and exit

**Blocked in P02.** No radio execution is authorized. The following is a checklist for a future review. The presence of AutoLauncher in the image supplies no permission or proven launch path.

1. Require explicit owner approval, a stationary vehicle or bench, stable power, a verified firmware match, a supported one-shot launcher and a separately verified recovery method. Stop here if any condition is missing. Keep the factory UI, camera and calls available.
2. Under that approved procedure, use a clean removable volume with only the locally built `VP2Diagnostic.exe`. Launch once directly from the approved removable path with no arguments. Never use update media, AutoLaunch scripts, system folders, plugin installation, registration or bundled DLLs. If CE refuses to launch, stop.
3. Verify **EXIT** first, before testing anything else. Tap the red upper-right target once. It closes on pointer down. Escape or Back closes if delivered as a key event. There is no assumption that factory HardBack is routed to this process. Deactivation also requests close. The 90-second inactivity fallback requires a responsive UI loop.
4. Confirm that the process has exited and the factory screen and controls respond before removing media using the approved procedure. If focus, input, camera or audio behaves unexpectedly, stop immediately. If the UI hangs, use only the previously verified recovery procedure. Do not improvise a power interruption or change settings.
5. Record observations by hand without identifiers. The program holds results in RAM and has no file logging, registry, driver installation or firmware write path. OS and launcher behavior still need independent validation.
