"""
Neewer Light BLE Controller

Controls Neewer lights (TL21C, SL90, and others) over Bluetooth Low Energy.
Based on the reverse-engineered protocol from NeewerLite / NeewerLite-Python.

Protocol reference:
  Service UUID:         69400001-B5A3-F393-E0A9-E50E24DCCA99
  Write Characteristic: 69400002-B5A3-F393-E0A9-E50E24DCCA99
  Notify Characteristic:69400003-B5A3-F393-E0A9-E50E24DCCA99

Command structure:
  All commands start with 0x78, followed by a command tag, length byte,
  payload bytes, and a checksum (sum of all preceding bytes, masked to 0xFF).
"""

import asyncio
import argparse
import sys
from dataclasses import dataclass

try:
    from bleak import BleakClient, BleakScanner
except ImportError:
    print("Install bleak: pip install bleak")
    sys.exit(1)

WRITE_UUID = "69400002-B5A3-F393-E0A9-E50E24DCCA99"
NOTIFY_UUID = "69400003-B5A3-F393-E0A9-E50E24DCCA99"

NEEWER_PREFIXES = ("NEEWER", "NW", "NEEWER-")


def _checksum(data: list[int]) -> int:
    return sum(data) & 0xFF


def _build_cmd(tag: int, payload: list[int]) -> bytearray:
    header = [0x78, tag, len(payload)]
    cmd = header + payload
    cmd.append(_checksum(cmd))
    return bytearray(cmd)


# --- Command builders ---

def cmd_power_on() -> bytearray:
    return _build_cmd(0x81, [0x01])


def cmd_power_off() -> bytearray:
    return _build_cmd(0x81, [0x02])


def cmd_cct(brightness: int, temperature_k: int) -> bytearray:
    """Set CCT mode. brightness: 0-100, temperature_k: 3200-5600."""
    brightness = max(0, min(100, brightness))
    temp_byte = max(32, min(56, temperature_k // 100))
    return _build_cmd(0x87, [brightness, temp_byte])


def cmd_hsi(hue: int, saturation: int, intensity: int) -> bytearray:
    """Set HSI mode. hue: 0-360, saturation: 0-100, intensity: 0-100."""
    hue = max(0, min(360, hue))
    saturation = max(0, min(100, saturation))
    intensity = max(0, min(100, intensity))
    hue_low = hue if hue < 256 else hue - 256
    hue_high = 0x00 if hue < 256 else 0x01
    return _build_cmd(0x86, [hue_low, hue_high, saturation, intensity])


def cmd_scene(scene_id: int, brightness: int) -> bytearray:
    """Set scene/effect mode. scene_id: 1-9, brightness: 0-100."""
    scene_id = max(1, min(9, scene_id))
    brightness = max(0, min(100, brightness))
    return _build_cmd(0x88, [brightness, scene_id])


# --- Scanner ---

async def scan_neewer_lights(timeout: float = 5.0) -> list:
    """Scan for Neewer lights and return a list of (address, name) tuples."""
    lights = []
    devices = await BleakScanner.discover(timeout=timeout)
    for d in devices:
        name = d.name or ""
        if any(name.upper().startswith(p) for p in NEEWER_PREFIXES):
            lights.append((d.address, name))
    return lights


# --- Light controller ---

@dataclass
class NeewerLight:
    address: str
    name: str = ""
    _client: BleakClient | None = None

    async def connect(self):
        self._client = BleakClient(self.address)
        await self._client.connect()
        print(f"Connected to {self.name or self.address}")

    async def disconnect(self):
        if self._client and self._client.is_connected:
            await self._client.disconnect()
            print(f"Disconnected from {self.name or self.address}")

    async def _send(self, data: bytearray):
        if not self._client or not self._client.is_connected:
            raise RuntimeError("Not connected")
        await self._client.write_gatt_char(WRITE_UUID, data)

    async def power_on(self):
        await self._send(cmd_power_on())

    async def power_off(self):
        await self._send(cmd_power_off())

    async def set_cct(self, brightness: int, temperature_k: int):
        await self._send(cmd_cct(brightness, temperature_k))

    async def set_hsi(self, hue: int, saturation: int, intensity: int):
        await self._send(cmd_hsi(hue, saturation, intensity))

    async def set_scene(self, scene_id: int, brightness: int = 100):
        await self._send(cmd_scene(scene_id, brightness))

    async def set_rgb(self, r: int, g: int, b: int, intensity: int = 100):
        """Convenience: convert RGB to HSI and send."""
        r, g, b = r / 255.0, g / 255.0, b / 255.0
        max_c = max(r, g, b)
        min_c = min(r, g, b)
        diff = max_c - min_c

        if diff == 0:
            hue = 0
        elif max_c == r:
            hue = 60 * (((g - b) / diff) % 6)
        elif max_c == g:
            hue = 60 * (((b - r) / diff) + 2)
        else:
            hue = 60 * (((r - g) / diff) + 4)

        saturation = 0 if max_c == 0 else int((diff / max_c) * 100)
        hue = int(hue) % 360

        await self.set_hsi(hue, saturation, intensity)


# --- CLI ---

async def interactive(address: str):
    light = NeewerLight(address=address)
    await light.connect()

    print("\nCommands:")
    print("  on / off")
    print("  cct <brightness 0-100> <temp 3200-5600>")
    print("  hsi <hue 0-360> <sat 0-100> <intensity 0-100>")
    print("  rgb <r 0-255> <g 0-255> <b 0-255> [intensity 0-100]")
    print("  scene <id 1-9> [brightness 0-100]")
    print("  quit")

    try:
        while True:
            try:
                line = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: input("\n> ")
                )
            except EOFError:
                break

            parts = line.strip().split()
            if not parts:
                continue
            cmd = parts[0].lower()

            try:
                if cmd == "on":
                    await light.power_on()
                    print("Light ON")
                elif cmd == "off":
                    await light.power_off()
                    print("Light OFF")
                elif cmd == "cct" and len(parts) >= 3:
                    await light.set_cct(int(parts[1]), int(parts[2]))
                    print(f"CCT: brightness={parts[1]}%, temp={parts[2]}K")
                elif cmd == "hsi" and len(parts) >= 4:
                    await light.set_hsi(int(parts[1]), int(parts[2]), int(parts[3]))
                    print(f"HSI: hue={parts[1]}, sat={parts[2]}%, int={parts[3]}%")
                elif cmd == "rgb" and len(parts) >= 4:
                    intensity = int(parts[4]) if len(parts) >= 5 else 100
                    await light.set_rgb(int(parts[1]), int(parts[2]), int(parts[3]), intensity)
                    print(f"RGB: ({parts[1]},{parts[2]},{parts[3]}) int={intensity}%")
                elif cmd == "scene" and len(parts) >= 2:
                    bright = int(parts[2]) if len(parts) >= 3 else 100
                    await light.set_scene(int(parts[1]), bright)
                    print(f"Scene: id={parts[1]}, brightness={bright}%")
                elif cmd in ("quit", "exit", "q"):
                    break
                else:
                    print("Unknown command or missing arguments")
            except Exception as e:
                print(f"Error: {e}")
    finally:
        await light.disconnect()


async def main():
    parser = argparse.ArgumentParser(description="Control Neewer lights over BLE")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("scan", help="Scan for Neewer lights")

    connect = sub.add_parser("connect", help="Connect to a light interactively")
    connect.add_argument("address", help="BLE address of the light")

    cmd_parser = sub.add_parser("cmd", help="Send a single command")
    cmd_parser.add_argument("address", help="BLE address of the light")
    cmd_parser.add_argument("action", choices=["on", "off", "cct", "hsi", "rgb", "scene"])
    cmd_parser.add_argument("args", nargs="*", type=int, help="Command arguments")

    args = parser.parse_args()

    if args.command == "scan":
        print("Scanning for Neewer lights...")
        lights = await scan_neewer_lights()
        if not lights:
            print("No Neewer lights found. Make sure your light is on and in BLE range.")
        else:
            for addr, name in lights:
                print(f"  {name:30s}  {addr}")

    elif args.command == "connect":
        await interactive(args.address)

    elif args.command == "cmd":
        light = NeewerLight(address=args.address)
        await light.connect()
        try:
            a = args.args
            if args.action == "on":
                await light.power_on()
            elif args.action == "off":
                await light.power_off()
            elif args.action == "cct" and len(a) >= 2:
                await light.set_cct(a[0], a[1])
            elif args.action == "hsi" and len(a) >= 3:
                await light.set_hsi(a[0], a[1], a[2])
            elif args.action == "rgb" and len(a) >= 3:
                intensity = a[3] if len(a) >= 4 else 100
                await light.set_rgb(a[0], a[1], a[2], intensity)
            elif args.action == "scene" and len(a) >= 1:
                bright = a[1] if len(a) >= 2 else 100
                await light.set_scene(a[0], bright)
            else:
                print("Missing arguments for command")
        finally:
            await light.disconnect()

    else:
        parser.print_help()


if __name__ == "__main__":
    asyncio.run(main())
