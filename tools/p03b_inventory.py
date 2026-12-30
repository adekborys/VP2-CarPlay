"""Read GitHub tree metadata only. No BetterTools content or tool execution."""
import collections
import json
from pathlib import Path
import sys
import urllib.request

PIN = "3e9c58f8e79fb12511a79c519f46cb52e3fd2e8e"
URL = "https://api.github.com/repos/MelonameDaBlueKid/WindowsCE-BetterTools/git/trees/"+PIN+"?recursive=1"


def main():
    if len(sys.argv) == 1:
        with urllib.request.urlopen(URL, timeout=45) as response:
            data = json.load(response)
    else:
        data = json.loads(Path(sys.argv[1]).read_bytes())
    if data["truncated"] or data["sha"] != PIN:
        raise ValueError("Incomplete or unexpected snapshot")
    files = {item["path"].lower():item for item in data["tree"] if item["type"] == "blob"}
    print(PIN, len(data["tree"]), "entries")
    for root in ("bin/", "ce6-oak/", "ce6-ddk/", "ce5-standard/"):
        subset = [p for p in files if p.startswith(root)]
        libs = collections.Counter(p.rsplit("/",1)[0] for p in subset if p.endswith(".lib") and "armv4i" in p)
        print(root, len(subset), "files", dict(libs),
              [p for p in subset if "license" in p or "eula" in p])
    for path in ("bin/i386/arm/cl.exe", "bin/i386/link.exe", "ce6-ddk/inc/usbdi.h",
                 "ce6-ddk/inc/usbtypes.h", "ce6-ddk/inc/devload.h"):
        item = files[path]
        print(item["path"], item["size"], item["sha"])
    for name in ("windows.h", "coredll.lib", "ceddk.lib", "ws2.lib"):
        paths = [p for p in files if p.endswith("/"+name) and
                 (p.startswith("ce6-") or (p.startswith("ce5-standard/") and "/armv4i/" in p))]
        print(name, paths)
    print("Inventory only. No rights, authenticity or ABI inferred.")


if __name__ == "__main__":
    main()
