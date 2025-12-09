# Android Mirroring via Bluetooth/Wi‑Fi/USB (Windows)

This project provides a Python script that launches screen mirroring using scrcpy. It can work over:
- USB (plug-and-play)
- Wi‑Fi (ADB over TCP/IP)
- Bluetooth PAN tethering (ADB over TCP/IP routed through Bluetooth)

Note: Pure Bluetooth without a network link is not feasible for real-time mirroring. Use Bluetooth tethering to create a network path, then ADB over TCP/IP.

The improved version now provides better error handling, clearer user feedback, and ensures the mirroring interface opens properly.

## Prerequisites
- Windows 10/11
- Python 3.9+
- Android device with Developer options enabled and USB debugging on
- For Bluetooth: enable Bluetooth tethering on the phone and pair it with Windows

The script can auto-download a portable scrcpy build, so you don’t need to install anything system-wide.

## Quick start
1) First run (downloads scrcpy):
   - PowerShell: `py mirror.py --setup`
   - Or double-click `setup.bat`
2) With phone connected over USB once (to enable TCP mode):
   - `py mirror.py --tcpip`
   - You may now unplug USB. Ensure Bluetooth tethering (or Wi‑Fi) is ON.
3) Start mirroring:
   - Double-click `run_mirror.bat` (recommended)
   - Or run: `py mirror.py`

If you already have `adb`/`scrcpy` in PATH, you can skip `--setup`.

## Tips for Bluetooth
- On Android: Settings → Hotspot & tethering → Bluetooth tethering → ON
- Pair the phone in Windows Bluetooth settings
- After `--tcpip`, the script will try common gateway IPs and also query the device for interface IPs to connect ADB over TCP.

## Examples
- Launch with higher bit-rate and 30 fps:
  `py mirror.py -- --bit-rate 8M --max-fps 30`
- Keep phone screen off while mirroring:
  `py mirror.py -- --turn-screen-off --stay-awake`
- Show scrcpy help options:
  `py mirror.py --help-scrcpy`

## Troubleshooting
- If no devices appear, run: `py mirror.py --tcpip` with USB attached once.
- If Bluetooth PAN is up but connect fails, manually try: `adb connect 192.168.44.1:5555` then `py mirror.py --no-connect` and it will just launch scrcpy.
- To check ADB devices: `adb devices -l`

## License
MIT

