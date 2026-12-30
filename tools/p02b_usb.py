"""PC-only CCPA transport smoke test. Default to in-memory endpoints, no device access."""
import argparse
from collections import Counter
from pathlib import Path
import struct
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p02b as lab


def choose(config):
    pairs = []
    for interface in config:
        if interface.bInterfaceClass != 255 or interface.bAlternateSetting != 0:
            continue
        bulk = [e for e in interface if e.bmAttributes & 3 == 2]
        rx = [e for e in bulk if e.bEndpointAddress & 128]
        tx = [e for e in bulk if not e.bEndpointAddress & 128]
        if len(rx) == len(tx) == 1:
            if any(not (e.bEndpointAddress & 15) or e.bEndpointAddress & 0x70
                   or not e.wMaxPacketSize for e in bulk):
                raise ValueError("Invalid bulk endpoint")
            pairs.append((interface.bInterfaceNumber, rx[0], tx[0]))
    if len(pairs) != 1:
        raise ValueError("Expected one vendor-specific bulk pair")
    return pairs[0]


def describe(dev, config):
    # Numeric USB descriptors only. Avoid strings, serials, paths and payloads.
    print("USB %04x:%04x bcdDevice %04x" % (dev.idVendor, dev.idProduct, dev.bcdDevice),
          "device class", dev.bDeviceClass, "configuration", config.bConfigurationValue,
          "bMaxPower (raw)", config.bMaxPower)
    for interface in config:
        print("interface", interface.bInterfaceNumber, "alternate", interface.bAlternateSetting,
              "class/subclass/protocol", interface.bInterfaceClass,
              interface.bInterfaceSubClass, interface.bInterfaceProtocol)
        for ep in interface:
            print("endpoint", hex(ep.bEndpointAddress), "type", ep.bmAttributes & 3,
                  "max packet", ep.wMaxPacketSize)


class Counts:
    def __init__(self):
        self.header = bytearray()
        self.left = 0
        self.types = Counter()

    def read(self, block):
        # Discard payloads, including media and device identifiers.
        data = memoryview(block)
        while data:
            if self.left:
                step = min(len(data), self.left)
                self.left -= step
                data = data[step:]
                if not self.left:
                    self.types[self.kind] += 1
                continue
            step = min(len(data), 16-len(self.header))
            self.header.extend(data[:step])
            data = data[step:]
            if len(self.header) == 16:
                magic, size, self.kind, check = struct.unpack("<4I", self.header)
                self.header.clear()
                if magic != 0x55aa55aa or check ^ self.kind != 0xffffffff or size > 1048576:
                    raise ValueError("Unexpected CCPA framing")
                self.left = size
                if not size:
                    self.types[self.kind] += 1


def exchange(rx, tx, timeout, clock=time.monotonic):
    wire = (lab.OUT/"probe.dat").read_bytes()
    expected = lab.packet(1, struct.pack("<7I", 800,480,30,5,49152,2,2)) + lab.packet(170)
    if wire != expected:
        raise ValueError("Unexpected probe bytes")
    def send(data):
        if tx.write(data, timeout=500) != len(data):
            raise OSError("Short USB write")
    counts = Counts()
    send(wire[:44])
    start = clock()
    beat = start + 2
    while (now := clock()) - start < 8:
        if now >= beat:
            send(wire[44:])
            beat = now+2
        try:
            block = rx.read(65536, timeout=200)
        except timeout:
            continue
        counts.read(block)
    return counts.types


def mock():
    class Endpoint:
        bmAttributes = 2
        wMaxPacketSize = 512
        def __init__(self, address):
            self.bEndpointAddress = address
            self.sent = []
            self.t = 0
        def write(self, data, timeout):
            self.sent.append(len(data))
            return len(data)
        def read(self, n, timeout):
            self.t += 1
            if self.t == 1:
                return lab.packet(1)[:5]
            if self.t == 2:
                return lab.packet(1)[5:] + lab.packet(6, bytes(23)) + lab.packet(7, bytes(16))
            raise TimeoutError
    class Interface(list):
        bAlternateSetting, bInterfaceClass, bInterfaceNumber = 0, 255, 2
        bInterfaceSubClass, bInterfaceProtocol = 0, 0
    class Config(list):
        bConfigurationValue, bMaxPower = 1, 250
    class Device:
        idVendor, idProduct, bcdDevice, bDeviceClass = 0x1314, 0x1520, 0x100, 0
        def get_active_configuration(self):
            return cfg
    class DescriptorBackend:
        disposed = 0
        def dispose_resources(self, dev):
            self.disposed += 1
    backend = DescriptorBackend()  # no claim method
    cfg = Config([Interface([Endpoint(0x85), Endpoint(0x04)])])
    print("Simulated descriptors")
    inspect_device(Device(), backend, TimeoutError, True)
    _, rx, tx = choose(cfg)
    cfg.clear()
    try:
        inspect_device(Device(), backend, TimeoutError, True)
    except ValueError as error:
        if str(error) != "Expected one vendor-specific bulk pair":
            raise
    else:
        raise ValueError("Accepted empty configuration")
    if backend.disposed != 2 or rx.t or tx.t or rx.sent or tx.sent:
        raise ValueError("Descriptor inspection leaked resources or performed bulk I/O")
    cfg.append(Interface([rx, tx]))
    print("PASS descriptor-only inspection, cleanup on success and rejection")
    result = exchange(rx, tx, TimeoutError, lambda: rx.t)
    if result != {1:1, 6:1, 7:1} or tx.sent != [44,16,16,16]:
        raise ValueError("USB simulation failed")
    for invalid in ([], cfg+cfg, [Interface([rx])], [Interface([rx, Endpoint(0)])]):
        try:
            choose(invalid)
        except ValueError:
            continue
        raise ValueError("Unsafe interface selection")
    print("PASS simulated PC bulk pair, fragmented RX, Open, three heartbeats, ambiguous device rejection")


def live(descriptors_only):
    try:
        import usb.core
        import usb.util
    except ImportError as error:
        raise SystemExit("Requires a bench PC with PyUSB and an authorized USB backend") from error
    devices = [d for d in usb.core.find(find_all=True, idVendor=0x1314)
               if d.idProduct in (0x1520,0x1521)]
    if len(devices) != 1:
        raise ValueError("Connect exactly one verified CCPA on the test PC")
    inspect_device(devices[0], usb.util, usb.core.USBTimeoutError, descriptors_only)


def inspect_device(dev, backend, timeout, descriptors_only):
    try:
        config = dev.get_active_configuration()
        describe(dev, config)
        interface, rx, tx = choose(config)
        if descriptors_only:
            print("Candidate bulk pair on interface", interface, "protocol unverified")
            return
        backend.claim_interface(dev, interface)
        try:
            counts = exchange(rx, tx, timeout)
        finally:
            backend.release_interface(dev, interface)
    finally:
        backend.dispose_resources(dev)
    print("Complete messages by type", dict(counts))
    if not counts:
        raise RuntimeError("No complete response in 8 s. Inconclusive.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--descriptors-pc", action="store_true",
                      help="read numeric descriptors only, without claiming an interface")
    mode.add_argument("--verified-ccpa-pc", action="store_true",
                      help="send Open and heartbeats on a separately verified PC adapter")
    args = parser.parse_args()
    if args.descriptors_pc:
        live(True)
    else:
        lab.OUT.mkdir(parents=True, exist_ok=True)
        lab.build()
        lab.run(lab.OUT/"santa.exe", "pc")
        mock()
        if args.verified_ccpa_pc:
            live(False)
