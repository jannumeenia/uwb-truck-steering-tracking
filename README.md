# UWB Truck Steering & Turning-Radius Tracking

Real-time ultra-wideband (UWB) positioning system for measuring truck steering geometry and turning radius. Developed in the context of MAN truck validation using DW1000 modules and ESP32 anchors.

## What It Does

- **3-anchor RTLS**: Three fixed UWB anchors and one mobile tag on the vehicle perform two-way ranging.
- **WiFi gateway**: The main anchor aggregates range data and streams it to a PC over TCP.
- **Live visualization**: Python server trilaterates (x, y) position, applies a Kalman filter, and plots the track in real time.
- **Turning-radius analysis**: Offline replay tool fits a circle to logged trajectories and reports radius error against a target path.

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| Firmware | Arduino C++, ESP32, DW1000Ng library |
| Host | Python 3, NumPy, Matplotlib |
| Hardware | DW1000 UWB modules, 3 anchors + 1 tag |

## Project Structure

```
uwb-truck-steering-tracking/
├── main_anchor/          # WiFi gateway anchor (sends ranges to PC)
├── anchor_b/             # Slave anchor B
├── anchor_c/             # Slave anchor C
├── tag_uwb/              # Mobile tag on vehicle
├── data_share.py         # Live TCP server + visualization + CSV logging
├── player.py             # Offline CSV replay and radius analysis
├── requirements.txt
└── DW1000Ng_config_settings.pdf
```

## Prerequisites

- Arduino IDE with ESP32 board support
- [DW1000Ng](https://github.com/FilipPuerta/DW1000-ng) Arduino library
- Python 3.8+
- USB drivers for ESP32 (CP210x / CH340)

## Hardware Setup

Anchor layout (meters):

| Node | Position |
|------|----------|
| Anchor A | (0, 0) |
| Anchor B | (0, 1.8) |
| Anchor C | (1.8, 0) |
| Target circle | center (0.8, 0.8), radius 1.0 m |

## How to Run

### 1. Flash firmware

1. Install ESP32 support and DW1000Ng in Arduino IDE.
2. Flash `tag_uwb/tag_uwb.ino` to the mobile tag.
3. Flash `anchor_b/anchor_b.ino` and `anchor_c/anchor_c.ino` to slave anchors.
4. Flash `main_anchor/main_anchor.ino` to the gateway anchor.
5. Edit WiFi SSID, password, and `serverHost` in `main_anchor.ino` to point to your PC's IP.

### 2. Live tracking (Python)

```bash
pip install -r requirements.txt
python data_share.py
```

The server listens on `0.0.0.0:5000`. Use the **START** / **STOP** buttons in the Matplotlib window to record CSV logs.

### 3. Offline replay

```bash
python player.py
```

Open a CSV file with `x,y` columns to visualize the path and analyze turning radius.

## Configuration

Key settings in `data_share.py`:

- `HOST` / `PORT` — TCP listen address (default `0.0.0.0:5000`)
- `A`, `B`, `C` — anchor coordinates
- `TARGET_CX`, `TARGET_CY`, `TARGET_R` — reference circle for error analysis

## License

Academic / portfolio use.
