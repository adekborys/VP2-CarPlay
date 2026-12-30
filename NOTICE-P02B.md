# Third-party notices for P02B

## Components used by the replay build

- [Suoliman, WindowsCE-car-mod](https://github.com/Suoliman/WindowsCE-car-mod/tree/fd9702c9453d69aafa13ae3b087ea8d6b9f07f53), MIT. `tools/p02b_arm.py` adapts `tools/mkpe.py`. Changes include GNU ARM cross-compilation, separate executable and writable sections, zero initialization, import thunks and target export checks. No Hyundai artwork, fonts, remote access tools or installer are included.
- [cluth17, window-ce-mips-carplay-starter contributors](https://github.com/cluth17/window-ce-mips-carplay-starter/tree/6f0e70cb85fe35aa6162fbc992d2629c2f98cfee), MIT. The build reads `carplay/cpproto.c`, `decoder/h264sw.c`, `decoder/yuv565.c` and headers directly from the pinned local tree. `src/Replay/ce.c` adapts the window and play264 examples. The comparison uses the upstream test patterns. The upstream README credits node-CarPlay and pycarplay for protocol observations and identifies FFmpeg as the source used to read standard initialization values. No upstream decoder table is copied into this repository. Review all dependencies again before any binary distribution.

Retain the following notices in copies or substantial portions of the respective works, including any authorized distribution containing the linked components.

```text
MIT License

Copyright (c) 2026 Suoliman

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

MIT License

Copyright (c) 2026 the window-ce-mips-carplay-starter contributors

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
```

## Local comparisons and references

- The optional offline binding check reads [KodaSec/wince-decompr](https://github.com/KodaSec/wince-decompr/tree/d08163aeda0dec22dbcc363dabf80606413d119c), MIT, Copyright (c) 2020 Artificial, and `tools/hive.py` from the MIT Santa Fe tree credited above. Both Python sources stay in the local checkouts. The P01 reader uses the local Enhance FRG parser. No external parser code or hive contents are distributed here.

- [CIC](https://github.com/wdijahah/bmw-cic-mmi/tree/0c9c3b160d7c8b5ddc32083ad2b8d2b08844048f), CPL-CIC_Plugin contributors. The separate local comparator links the GPLv3 `com/c64avc` C sources. See its LICENSE and root NOTICE. No BMW code is linked into the CE replay. No DSP loader or images are used.
- [Enhance](https://github.com/moppeeer/enhance-uconnect-5/tree/71313886697011e7e798bfbb3edc43f553097cda), original material AGPL-3.0-only with separate notices. [NBT](https://github.com/valinet/nbt-aacp/tree/f623ed305e539487b89e45d9303f68cb08422cdd), PolyForm Noncommercial 1.0.0 with GPLv3 exceptions including `src/carplay`. Both are design references. No source imported.
- [AutoKitMIPS-LAN2100](https://github.com/debeliakvitalii-ux/AutoKitMIPS-LAN2100/tree/de43a7f64f2f0bce3b536023558fbdea9c58d9e7) declares no project-wide open-source license. Only a separate local host check used its example. The narrow Windows test adapter here is original. No LAN2100 source or executable is distributed.
- AutoKit is proprietary. No license to redistribute its binaries is assumed. Do not add its archive, drivers, registry data or extracted assets. No local toolchains, FFmpeg, libx264, Unicorn, device libraries, firmware or generated executables are included.
