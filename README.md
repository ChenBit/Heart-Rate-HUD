
<div align="center">
  <a href="README_zh.md" style="display:inline-block; background-color:#f0f2f5; color:#333333; padding:8px 22px; border-radius:30px; text-decoration:none; font-weight:500; margin:0 6px; border:1px solid #d0d7de;">🇨🇳 中文</a>
  <a href="README.md" style="display:inline-block; background-color:#1a73e8; color:#ffffff; padding:8px 22px; border-radius:30px; text-decoration:none; font-weight:500; margin:0 6px; border:1px solid #1a73e8;">🇬🇧 English</a>
</div>

---

# Heart Rate HUD

A lightweight Windows desktop app that displays live heart rate and stress index as a floating, always-on-top overlay. It connects to Bluetooth Low Energy (BLE) heart-rate devices such as smart bracelets or chest straps and shows the data in a compact HUD window that can be dragged anywhere on screen.

## If you want to see some future functions, visit:
<a href="https://github.com/ChenBit/Heart-Rate-HUD_zh-CN/" target="_blank">Heart Rate HUD Chinese Version</a> to learn more about new features!

Note: The author is a Chinese student, so the update of the English version will be a little bit later~ Sorry~


## Features

- BLE device scanning and connection management
- Live heart-rate updates from supported heart-rate monitors
- Stress index estimation based on recent heart-rate data
- Always-on-top floating HUD window
- Drag-to-move overlay position
- Customizable display content, scale, font, colors, and border
- Auto-reconnect to the last device after disconnects
- System tray support for showing/hiding the overlay and quitting the app
- Windows-friendly startup via a no-console launcher

## Supported Use Cases

This project is designed for:

- monitoring heart rate while gaming, streaming, or working
- keeping a minimal head-up display visible without leaving the app
- using a BLE heart-rate sensor as a personal health indicator

## Project Structure

- `main.py` — application bootstrap and startup initialization
- `main_window.py` — main device control window and system tray logic
- `ble_manager.py` — BLE discovery, connection, and heart-rate monitoring
- `hud_window.py` — floating overlay rendering and drag behavior
- `settings_window.py` — style customization settings panel
- `stress_calculator.py` — local stress estimation logic
- `config_manager.py` — configuration save/load management
- `run.pyw` — Windows launcher without a visible console window
- `requirements.txt` — Python dependencies

## Requirements

- Windows 10 or later
- Python 3.10+
- A Bluetooth Low Energy heart-rate device compatible with the standard heart-rate service

## Installation

1. Clone or download the project.
2. Open a terminal in the project folder.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Make sure your Bluetooth adapter is enabled and the target heart-rate device is in pairing/discovery mode.

## Running the App

### Option 1: Start from Python

```bash
python main.py
```

### Option 2: Double-click launcher on Windows

```text
run.pyw
```

This launcher hides the console window on Windows and starts the app in background mode.

## How to Use

1. Launch the app.
2. Click Search Device.
3. Select a nearby BLE heart-rate device from the list.
4. Click Connect.
5. The HUD window will begin showing the current heart rate.
6. Use the settings window to customize:
   - which values to show
   - size and scale
   - font and text style
   - text, background, and border colors
   - HUD window dimensions
7. Drag the floating window to the desired screen position.

## Settings and Configuration

The application stores settings in a JSON file under the user's home directory:

```text
~/.heart_rate_hud/config.json
```

This includes:

- display toggles
- HUD scale
- window size and aspect ratio
- font settings
- foreground/background colors
- border settings
- last connected device

## Bluetooth Notes

The app uses the `bleak` library and expects a standard BLE heart-rate profile.

The app checks for the standard heart-rate service UUID:

```text
0000180d-0000-1000-8000-00805f9b34fb
```

and the heart-rate measurement characteristic:

```text
00002a37-0000-1000-8000-00805f9b34fb
```

If a device does not support the heart-rate service, the app reports that the device is not compatible.

## Stress Index Logic

The stress value is calculated locally on the device and does not require sending data to a remote server.

The estimator combines:

- average heart-rate deviation from a resting baseline
- variability of recent heart-rate samples
- additional weighting for very high heart rates

The result is an integer from 0 to 100, where higher values indicate higher stress.

## Troubleshooting

### No devices found

- Ensure Bluetooth is enabled.
- Confirm the device is powered on and broadcasting.
- Put the device into pairing or advertise mode.
- Try restarting the app and searching again.

### Connection fails

- Check whether the target device is already connected elsewhere.
- Ensure the device supports the standard heart-rate BLE profile.
- Re-run the app and reconnect.

### App does not start

- Install dependencies again:

```bash
pip install -r requirements.txt
```

- If using the launcher, make sure the script can access the same project folder.
- Review the generated debug log if the app crashes.

## Notes

- The app is optimized for Windows and uses several Windows-specific behaviors such as console hiding and high-DPI handling.
- The floating overlay is intentionally minimal, lightweight, and designed to remain visible above other windows.
- The project is distributed as source code without a formal package release; installation is done directly via Python.

## Disclaimer

This project is intended for personal monitoring and lightweight visual feedback. It is not a medical diagnostic device, and heart-rate or stress values should not be treated as medical advice.

## Contributing

If you want to improve the app, you can:

- add support for more BLE device profiles
- refine the stress estimation logic
- improve the HUD visuals and themes
- add localization or additional settings

Pull requests and improvements are welcome.
