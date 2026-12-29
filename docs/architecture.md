# Projection module boundaries

[Contracts.cs](../src/Projection/Contracts.cs) builds separately for .NET CF 3.5. It defines integration points. P02 does not start a receiver, driver or media session.

| Boundary | Responsibility |
|---|---|
| IUsbTransport | A backend owns one approved device configuration, resolves endpoint addresses and implements cancellable partial reads and writes off the UI thread. |
| ICarPlaySession | A direct receiver would manage the authorized iPhone session and media framing. An adapter implementation would speak its host protocol and verify that the adapter negotiated CarPlay. |
| IH264Decoder | Consume complete Annex B access units with timestamps. Accept configuration before picture data. Reset after discontinuity and resume from parameter sets and a suitable IDR. |
| IRenderer | Present NV12 or RGB565 surfaces using explicit geometry, stride and time. Select the newest decoded surface for the viewport. |
| ITouchSource / ITouchSink | Invert the displayed viewport, filter margins, forward one active contact, and release on loss of focus. Convert to the selected session's input format there. |
| IAudio / IMicrophoneSink | Play signed 16-bit little-endian PCM with per-channel routing for media, navigation and voice. Enable mono capture only with permission. A null sink stops capture. |
| IFactoryUi | Request focus and yield to factory functions including camera and calls. Return to the menu without modifying the installed HMI. |

The future coordinator first acquires factory focus, configures the renderer and decoder, then starts a selected session with its matching USB backend. A direct implementation still needs evidence for the USB role, interface control, networking and authorized authentication. A CPC200-CCPA backend would use its own descriptors, framing and control messages. No adapter constants enter the shared interfaces.

Buffers are borrowed for the duration of each call. Copy into a bounded pool before asynchronous use. Timestamps are monotonic microseconds in one session. Keep decoder reference pictures until released by the decoder. Discard late presentation frames first. Handle partial I/O, reject oversized messages before allocation and treat disconnect as a session boundary.

On focus loss, exit or disconnect, stop accepting contacts, release the active touch, disable microphone capture, cancel pending USB I/O, stop the session, drain workers with a bounded wait and dispose resources in reverse order. Return focus promptly even if a worker fails. Test this sequence with synthetic devices before proposing hardware integration.

[Enhance's VP2 widget](https://github.com/moppeeer/enhance-uconnect-5/blob/71313886697011e7e798bfbb3edc43f553097cda/apps/headunit-wince/src/PhoneMirrorApp.cs) informed the 400 × 240 canvas, tap exclusion for close, coordinate endpoints, bitmap reuse and focus lifecycle. The diagnostic uses a standalone Form. It has no plugin registration, RFB transport, telemetry or vehicle bus dependency.
