# P02B bench and exit checklist

**Status — blocked for vehicle use.** This checklist does not authorize radio execution. P02B used synthetic input and an emulated CPU only. [Build instructions and evidence](../research/P02B-results.md).

## First, prove the receiver on a PC

1. Choose a returnable **Carlinkit CPC200-CCPA AutoKit** receiver for aftermarket Android head units. Ask for the hardware and software revision. The closest published Santa Fe observation used dongle software 2025.10.15. Do not flash a device to match it. A wired-to-wireless converter intended for an existing CarPlay radio cannot provide the missing receiver.
2. Use a bench PC, an appropriate power supply, a known data cable and an inline current meter. Start without a phone. Record VID, PID, active configuration, interface class, bulk directions, maximum packet size and power demand. Record no serial numbers. IDs alone cannot identify a revision. Stop for unstable power or if a driver replacement would be needed.
3. On the PC only, use an existing authorized USB backend. The default command runs a simulation with the local build prerequisites. For a physically verified CCPA use a Python environment with PyUSB and libusb already available. Run the second command separately to inspect the active configuration. It requires no project toolchain or interface claim. Stop if the device is ambiguous, the configuration is inaccessible or the vendor-specific bulk pair is missing. The raw power field is a descriptor value. Measure actual current separately. No driver installation, resetting or detaching a kernel driver.

```powershell
python tools/p02b_usb.py
python tools/p02b_usb.py --descriptors-pc
```

Only after reviewing the descriptors, optionally run the active probe on that same verified bench device with the build prerequisites available.

```powershell
python tools/p02b_usb.py --verified-ccpa-pc
```

The active mode sends only Open and heartbeats over eight seconds, discards payloads, reports counts, releases the interface and disposes resources. It skips the Santa Fe file transfers, Wi-Fi, pairing and other settings. A timeout does not prove incompatibility. Unplug after the command returns. Never direct this probe at the radio.

4. In a separate PC session, validate **actual CarPlay** using an authorized, compatible full client. Check the phone locks while the projected map stays interactive. Distinguish Android Auto and mirror modes. Confirm gestures, prompts over music, microphone, Siri, calls, reconnect, and phone charging load. Do not post USB captures. A reply to Open alone is insufficient.

## Conditions before any VP2 execution

Require owner approval, an exact 13.00.80.01 match, a stationary bench or parked vehicle with stable power and independently confirmed OEM recovery. Confirm a supported one-shot launcher, expected CE process entry and permitted ABI. Check the approved method for sharing a port between removable media and the adapter. Never unplug a volume backing a running executable, assume a hub is supported, or copy the program to internal storage to free a port.

Use the [P02 diagnostic](diagnostic.md) first only after authorization. Confirm exit and factory UI recovery immediately. Record free memory and display characteristics. Arrange independent observation of camera and call priority. A fresh boot after an interruption has not been validated as a recovery method.

## Separate offline replay from a future live trial

1. Review the locally built ARM PE and its hash. Confirm the loader accepts ARM `0x1c0`, fixed base `0x10000` and an approximately 9.3 MB mapped image plus stack, GDI and system headroom. Do not relabel headers. Require a separate go-ahead before the replay.
2. Use a clean, approved removable path and launch only `VP2Replay.exe` once, without arguments. It contains synthetic test pictures and no USB or audio backend. No plugins, AutoLaunch files, registry imports, system updates, radio service changes, drivers, vendor software or scripts.
3. Tap **EXIT** at the top right before any extended run. Expect the window to close and the original UI to be usable. Escape or Back if delivered, deactivation, WM_CLOSE and a 30-second deadline also request exit. The timeout requires a responsive message loop. A real HardBack event is unverified. A hung decoder can delay shutdown.
4. If authorized to repeat, measure playback, RAM pressure and touch response. Confirm the factory UI wins focus. Stop immediately for a stalled frame, interference with calls or camera, loss of input or excessive current. Use only the previously approved recovery procedure. Confirm termination before safe media removal. No uninstaller is needed.
5. **A live test requires a different, reviewed build.** First establish an authorized bulk provider already available on VP2 or obtain a vendor-supported non-persistent client. Validate negotiation, packet boundaries, cancellation, unplug handling, bounded decoder inputs, focus handoff, audio and microphone on the bench. Neither the AutoKit package nor the replay meets these gates today.
