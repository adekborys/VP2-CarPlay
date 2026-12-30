"""Compile isolated CF profiles and check their metadata without executing either on CE."""
from pathlib import Path
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import p02 as cf

out = cf.ROOT/"local/p03"
out.mkdir(parents=True, exist_ok=True)
cf.OUT.mkdir(parents=True, exist_ok=True)
sources = [cf.UI/n for n in ("Display.cs", "Probes.cs", "Program.cs")]
lab = cf.UI/"UsbSnapshot.cs"
options = ["/nostdlib+", *cf.references()]
for enabled in (False, True):
    target = out/("UsbLabOnly.exe" if enabled else "VP2Services.exe")
    extra = [lab] if enabled else []
    flags = ["/define:UKW_LAB"] if enabled else []
    cf.compile_cs(target, "winexe", sources+extra, options+flags)
    if (b"ceusbkwrapper.dll" in target.read_bytes()) != enabled:
        raise ValueError("Unexpected native dependency")
    host = out/"ReportCheck.exe"
    cf.compile_cs(host, "exe", sources[:2]+extra+[cf.ROOT/"tools/P02Host.cs"],
                  flags+["/r:System.Drawing.dll", "/r:System.dll"])
    subprocess.run([host, target], cwd=out, check=True)
host = out/"UsbCheck.exe"
cf.compile_cs(host, "exe", [lab, cf.ROOT/"tools/P03Host.cs"], [])
subprocess.run([host], cwd=out, check=True, timeout=10)
cf.compile_cs(out/"AppleHubPC.exe", "exe", [lab, cf.ROOT/"tools/P03Hub.cs"], ["/r:System.dll"])
