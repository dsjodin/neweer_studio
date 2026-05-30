# Neewer Light BLE Protocol

Reverse-engineered protocol for controlling Neewer LED lights over Bluetooth Low Energy.
Applies to: **TL21C**, **SL90**, RGB660, SL80, and most BLE-enabled Neewer lights.

## BLE Service & Characteristics

| Name   | UUID                                   |
|--------|----------------------------------------|
| Service | `69400001-B5A3-F393-E0A9-E50E24DCCA99` |
| Write   | `69400002-B5A3-F393-E0A9-E50E24DCCA99` |
| Notify  | `69400003-B5A3-F393-E0A9-E50E24DCCA99` |

All commands are written to the **Write** characteristic using WRITE or WRITE_NO_RESPONSE.

## Command Format

All commands share a common structure:

```
[0x78] [TAG] [LENGTH] [PAYLOAD...] [CHECKSUM]
```

- **0x78** — fixed prefix byte
- **TAG** — identifies the command type
- **LENGTH** — number of payload bytes
- **PAYLOAD** — variable, depends on command
- **CHECKSUM** — `(sum of all preceding bytes) & 0xFF`

## Commands

### Power On/Off (TAG = 0x81)

```
78 81 01 [STATE] [CHECKSUM]
```

| State | Value |
|-------|-------|
| On    | 0x01  |
| Off   | 0x02  |

Examples:
- Power ON:  `78 81 01 01 FB`
- Power OFF: `78 81 01 02 FC`

### CCT Mode (TAG = 0x87)

Set brightness and color temperature (warm/cool white).

```
78 87 02 [BRIGHTNESS] [TEMP] [CHECKSUM]
```

- **BRIGHTNESS**: 0x00–0x64 (0–100%)
- **TEMP**: 0x20–0x38 (maps to 3200K–5600K; value = kelvin / 100)

Example — 50% brightness, 4500K:
```
78 87 02 32 2D C0
```

### HSI Mode (TAG = 0x86)

Set hue, saturation, and intensity (full color control).

```
78 86 04 [HUE_LOW] [HUE_HIGH] [SAT] [INTENSITY] [CHECKSUM]
```

- **HUE_LOW**: Hue value. If hue < 256, this is the hue directly. If hue >= 256, this is `hue - 256`.
- **HUE_HIGH**: `0x00` if hue < 256, `0x01` if hue >= 256.
- **SAT**: 0x00–0x64 (0–100%)
- **INTENSITY**: 0x00–0x64 (0–100%)

Example — Red (hue=0, sat=100%, intensity=100%):
```
78 86 04 00 00 64 64 50
```

Example — Hue=300, sat=50%, intensity=80%:
```
78 86 04 2C 01 32 50 69
```

### Scene/Effect Mode (TAG = 0x88)

```
78 88 02 [BRIGHTNESS] [SCENE_ID] [CHECKSUM]
```

- **BRIGHTNESS**: 0x00–0x64 (0–100%)
- **SCENE_ID**: 0x01–0x09

Known scene IDs:
| ID | Effect |
|----|--------|
| 1  | Police car (red/blue) |
| 2  | Ambulance |
| 3  | Fire engine |
| 4  | Fireworks |
| 5  | Party |
| 6  | Candle |
| 7  | Lightning |
| 8  | Paparazzi |
| 9  | Screen simulation |

## Light Discovery

Neewer lights advertise with BLE names starting with:
- `NEEWER-` (e.g., `NEEWER-RGB660`)
- `NEEWER` (e.g., `NEEWER SL90`)
- `NW-` (some newer models)

## References

- [NeewerLite (macOS, Swift)](https://github.com/keefo/NeewerLite)
- [NeewerLite-Python](https://github.com/taburineagle/NeewerLite-Python)
- [JDogHerman's RGB660 PRO protocol notes](https://gist.github.com/JDogHerman/483b4e56537892cb2089a63cc12e5631)
- [neewer-controller (ESP32)](https://github.com/DanielBaulig/neewer-controller)
