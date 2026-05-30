# Neewer Studio — Independent Light Control

Control your Neewer TL21C, SL90, and other BLE-enabled Neewer lights without the official app.

## Setup

```bash
pip install -r requirements.txt
```

Requires Python 3.10+ and a Bluetooth adapter.

## Usage

### Scan for lights

```bash
python neewer_control.py scan
```

### Send a single command

```bash
# Turn on
python neewer_control.py cmd <ADDRESS> on

# Turn off
python neewer_control.py cmd <ADDRESS> off

# Set CCT: 80% brightness, 4500K
python neewer_control.py cmd <ADDRESS> cct 80 4500

# Set HSI: hue=240 (blue), saturation=100%, intensity=50%
python neewer_control.py cmd <ADDRESS> hsi 240 100 50

# Set RGB: purple at full intensity
python neewer_control.py cmd <ADDRESS> rgb 128 0 255

# Set scene: candle effect at 60% brightness
python neewer_control.py cmd <ADDRESS> scene 6 60
```

### Interactive mode

```bash
python neewer_control.py connect <ADDRESS>
```

Opens a REPL where you can type commands: `on`, `off`, `cct`, `hsi`, `rgb`, `scene`, `quit`.

## Use as a library

```python
import asyncio
from neewer_control import NeewerLight, scan_neewer_lights

async def main():
    lights = await scan_neewer_lights()
    print(lights)  # [('AA:BB:CC:DD:EE:FF', 'NEEWER-TL21C')]

    light = NeewerLight(address=lights[0][0], name=lights[0][1])
    await light.connect()
    await light.power_on()
    await light.set_cct(brightness=80, temperature_k=4500)
    await light.set_rgb(255, 0, 0, intensity=50)  # dim red
    await light.disconnect()

asyncio.run(main())
```

## Protocol

See [PROTOCOL.md](PROTOCOL.md) for the full reverse-engineered BLE protocol documentation.
