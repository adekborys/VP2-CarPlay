"""Check P01 evidence and compile the two Enhance sources on Windows, without staging."""
import json
from pathlib import Path
import os
import subprocess


def check(report):
    modules = {k.lower(): v for x in report["xip"] for k, v in x["modules"].items()}
    records = report["records"]
    pe = [r for r in records if "machine" in r]
    launcher = next(r for r in pe if r["name"].endswith("/SSW_AUTOLAUNCHER.DLL"))
    core = modules["coredll.dll"]["exports"]
    names = {core[str(n)] for n in launcher["imports"]["COREDLL.dll"]}
    checks = {
        "archive": len(report["zip"]) == 693 and len(records) == 7922,
        "PE": len(pe) == 364 and sum(r["cli"] for r in pe) == 43,
        "XIP": len(modules) == 221 and all(x["cpu"] == "0x1c2" for x in report["xip"]),
        "launcher": {"CreateProcessW", "RequestDeviceNotifications"} <= names,
        "host": "HCD_Init" in modules["usbh_jacinto.dll"]["exports"].values(),
        "USB": "RegisterClientSettings" in modules["usbd.dll"]["exports"].values(),
        "audio": {"waveInOpen", "waveOutOpen"} <= set(core.values()),
    }
    for label, ok in checks.items():
        if not ok:
            raise ValueError(label)
        print(label, "OK")


def compile_probe(out):
    windows = Path(os.environ["WINDIR"])
    cab = out / "cab"
    cab.mkdir(exist_ok=True)
    subprocess.run([windows / "System32/expand.exe", "-F:UCONNE~4.007",
                    out / "UConnectApp.CAB", cab], check=True)
    refs = sorted(out.glob("GAC_*.DLL"))
    if len(refs) != 10:
        raise ValueError("Expected 10 local GAC references")
    refs.append(cab / "UCONNE~4.007")
    src = Path("upstream/enhance-uconnect-5/apps/headunit-wince/src").resolve()
    target = out / "Probe.dll"
    subprocess.run([windows / "Microsoft.NET/Framework/v2.0.50727/csc.exe",
                    "/noconfig", "/nostdlib+", "/target:library", "/optimize+",
                    f"/out:{target}", *[f"/reference:{p}" for p in refs],
                    src / "PhoneMirrorApp.cs", src / "VehicleTelemetry.cs"], check=True)
    print(target.name, target.stat().st_size)


if __name__ == "__main__":
    out = Path("local/p01").resolve()
    check(json.loads((out / "inventory.json").read_text("utf8")))
    compile_probe(out)
