# EncoBuds

Control OPPO, OnePlus, and realme Enco earbuds over Bluetooth Classic RFCOMM
using the reverse-engineered HeyMelody/OPOv1 protocol. No phone or Windows app
is required.

Tested with the **OPPO Enco Air5 Pro** (product ID `06C410`) on Arch Linux with
BlueZ 5.88.

## Features

- Battery for the left earbud, right earbud, and charging case
- Noise cancellation, transparency, and their available levels
- Low-latency game mode
- Prompt-tone volume
- Find my earbuds
- Multipoint device list plus connect/disconnect controls
- Human-readable and JSON output
- No third-party Python dependencies

## Requirements

- Linux with BlueZ RFCOMM support
- A **distribution Python** 3.10 or newer
- Earbuds paired and connected to the machine
- Optional: `zenity` for `encobuds menu`
- Optional: Noctalia for the companion plugin and desktop notifications

> Use the system Python, not python-build-standalone. Standalone builds are
> compiled without Bluetooth socket support, so `socket.AF_BLUETOOTH` is
> missing. On Arch Linux, `/usr/bin/python3` works.

## Installation

```sh
git clone https://github.com/imfiiish/encobuds.git
cd encobuds
chmod +x encobuds enco
./encobuds status
```

`encobuds` is the primary launcher. `enco` is kept as a compatibility alias.

Optional editable install:

```sh
python3 -m venv .venv
.venv/bin/pip install -e .
ln -sf "$PWD/.venv/bin/encobuds" ~/.local/bin/encobuds
```

Make sure `~/.local/bin` is on `PATH`.

## Quick start

```sh
./encobuds status
./encobuds anc smart
./encobuds trans
./encobuds game on
./encobuds volume 6
```

## Commands

Run these from the project directory. `./encobuds` can be replaced with
`python3 src/enco/cli.py`; `./enco` is the compatibility alias.

| Command | Description |
| --- | --- |
| `encobuds` or `encobuds status` | Show mode, battery, game mode, firmware, and model |
| `encobuds off` | Turn noise control off |
| `encobuds anc` | Noise cancellation using the last ANC level |
| `encobuds anc deep\|mid\|light\|smart` | Select a specific ANC level |
| `encobuds trans` | Transparency mode |
| `encobuds cycle` | Off → smart ANC → transparency → off |
| `encobuds game on\|off\|toggle` | Set game mode |
| `encobuds volume [2-10]` | Read or set prompt volume; 2–10 maps to 20%–100% |
| `encobuds find on\|off` | Ring the earbuds or stop ringing |
| `encobuds devices` | List remembered devices |
| `encobuds connect <name\|mac>` | Switch the secondary multipoint link |
| `encobuds disconnect <name\|mac>` | Disconnect a device |
| `encobuds remove <name\|mac> --yes` | Make the earbuds forget a device |
| `encobuds menu` | Open the zenity mode picker |
| `encobuds battery` | Print battery JSON |

`find on` keeps the RFCOMM link open for 15 seconds because the tone stops when
the link closes. Press `Ctrl+C` to stop early. `find off` cannot run at the same
time as `find on`; the earbuds accept only one control connection.

### Global options

```sh
encobuds --mac AA:BB:CC:DD:EE:FF status
encobuds --channel 5 status
encobuds --json status
```

| Option | Description |
| --- | --- |
| `--mac <address>` | Override the earbuds address for one call |
| `--channel <n>` | Force an RFCOMM channel instead of discovering it over SDP |
| `--json` | Print one machine-readable JSON object per command |

## Configuration

The CLI looks for an address in this order:

1. `--mac`
2. `ENCOBUDS_MAC`
3. `~/.config/encobuds/config.json`
4. Legacy `~/.config/enco/config.json`
5. Bluetooth devices whose names contain Enco/OPPO, or Buds with
   OnePlus/realme

Example config:

```json
{
  "mac": "AA:BB:CC:DD:EE:FF"
}
```

Environment variables:

| Variable | Description |
| --- | --- |
| `ENCOBUDS_MAC` | Earbuds Bluetooth address |
| `ENCOBUDS_CHANNEL` | Force an RFCOMM channel |
| `ENCO_MAC` | Legacy alias for `ENCOBUDS_MAC` |
| `ENCO_CHANNEL` | Legacy alias for `ENCOBUDS_CHANNEL` |
| `ENCO_NO_NOTIFY` | Disable desktop notifications from the CLI |

## JSON output

`--json` is intended for GUI front ends. Every command prints one JSON object to
stdout. Failures set `ok` to `false` and include an `error` string.

```json
{
  "ok": true,
  "mac": "60:16:F3:00:59:D4",
  "channel": 5,
  "mode": 7,
  "mode_name": "Smart ANC",
  "battery": {
    "left": { "level": 100, "charging": false },
    "right": { "level": 100, "charging": false }
  },
  "features": { "40": 0, "6": 1 },
  "game": false,
  "volume": 8,
  "devices": [
    {
      "mac": "68:34:21:09:26:25",
      "name": "MateBook",
      "state": 2,
      "connected": true,
      "current": true,
      "primary_audio": true,
      "playing": true,
      "type": 2
    }
  ],
  "product": "06C410",
  "firmware": "1,2,161,2,2,161,3,1,01,3,2,105"
}
```

`status` reads the mode, battery, game mode, prompt volume, and remembered
device list in one pass. Battery, devices, mode changes, game mode, prompt
volume, find, and multipoint actions all have JSON forms.

## Noctalia integration

A companion Noctalia plugin runs `encobuds --json status` from a single service,
publishes an `encobuds.state` snapshot, and exposes a bar widget and panel. The
widget and panel never open Bluetooth connections themselves.

The CLI path can be configured in the plugin. With an empty setting, the plugin
checks the project checkout, `~/.local/bin`, `/usr/local/bin`, and `PATH`, then
falls back to running the source launcher with the system Python.

## Protocol notes

### Transport

- Bluetooth Classic **RFCOMM**, not BLE GATT
- Frame format:
  `AA <varint length> 00 00 <cmd LE16> <seq> <payload length LE16> <payload>`
- The control channel is not always 15. This machine discovers the vendor
  service `0000079a-d102-11e1-9b23-00025b00a5a5` over SDP, whose protocol
  descriptor points to RFCOMM channel **5**. Channel 15 is refused; channels
  1 and 4 connect but do not answer.
- The CLI tries SDP first, then falls back to 15, 5, 4, 12, and 1, validating
  each candidate with a battery query.

### Battery

`0x0106` returns `00 <count> (<device>, bit7 charging | level%)*`.

### Noise cancellation

- Query: `0x010C` payload `01 01` → `00 01 01 <bitmask LE16>`
- The bitmask uses `1 << level`.
- Set: `0x0404` payload `01 01 <bitmask LE16>`
- An `0x8404 00` acknowledgment does not prove the change; always read it back.

Measured levels on the Air5 Pro:

| Written | Reported | Meaning |
| --- | --- | --- |
| 0 / 3 | 3 | Off |
| 1 | previous level | Noise cancellation (parent) |
| 2 | 8 | Transparency (parent) |
| 4 | 4 | Deep ANC |
| 5 | 5 | Mid ANC |
| 6 | 6 | Light ANC |
| 7 | 7 | Smart ANC |
| 8 | 8 | Transparency |

### Feature queries

`0x010D` uses `[count][feature IDs...]`, for example `02 28 06`. Game mode is
feature `0x28`; `0x06` is low latency.

### Prompt volume

Read `0x0130`, write `0x0427 <2-10>`. This maps to the official app's
20%–100% range. The acknowledgment echoes the new value.

### Device list

`0x0112` also arrives as push event `0x0204 06`:

`[count] { MAC(6, little-endian) · entry length · state · flags · name length · name(UTF-8) }…`

Flags:

- bit 0: current host
- bit 1: primary audio
- bit 2: playing
- bits 3–5: device type

Observed states: `0` = disconnected, `2` = connected and active. The list
contains devices the earbuds **remember**, not only devices currently connected.

### Multipoint actions

`0x0429 <action> <MAC>` uses the MAC in display order. Only the `0x0112` list
stores it reversed.

| Action | Value | Notes |
| --- | --- | --- |
| Connect | `01` | Acknowledged with `00 01`; the other connected device is dropped |
| Disconnect | `02` | Acknowledged with `00 02` |
| Remove | `03` | Acknowledgment not verified; connected devices are refused |

Always re-read `0x0112` to confirm success. State `0`/`3` is disconnected,
`1` is connected, and `2` is connected and active. The firmware ignores another
multipoint action for 2–3 seconds, so the CLI retries up to three times.

### Not implemented

- ANC level capability query `0x010C payload 03 01` returns status `1`
- EQ catalog `0x0122` returns empty
- EQ readback `0x010F` always reports `00 01`; writes acknowledge but do not
  read back, so EQ is not exposed as a command
- Spatial audio `0x0422` is unverified; some models drop the link on write

## Troubleshooting

### Earbuds not connected

Connect them in the system Bluetooth settings first. `bluetoothctl info <MAC>`
must report `Connected: yes`.

### RFCOMM connection fails

The earbuds may be in the case or powered off. This is expected.

### Settings change unexpectedly

If the earbuds are also connected to a phone running HeyMelody, both clients can
overwrite each other. Avoid changing the same setting from both devices.

### Try another address or channel

```sh
./encobuds --mac AA:BB:CC:DD:EE:FF status
./encobuds --channel 5 status
```

### Debugging tools

| Tool | Purpose |
| --- | --- |
| `tools/probe.py` | Read-only protocol probe |
| `tools/anc_test.py` | Write ANC levels and read them back |
| `tools/dual.py` | Experiment with `0x0429` multipoint actions |
| `tools/sdp_channels.py` | List SDP records and find the vendor RFCOMM channel |

Run them with the same system Python:

```sh
python3 tools/probe.py
python3 tools/dual.py connect D8:CC:98:78:EB:E0
python3 tools/sdp_channels.py
```

## Disclaimer

This project is not affiliated with OPPO, OnePlus, realme, or HeyMelody. The
protocol is reverse-engineered and may change with firmware updates. Use it at
your own risk.
