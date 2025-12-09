#!/usr/bin/env python3
"""
Android Mirroring via Bluetooth/Wi-Fi/USB (Windows)
Automatically downloads scrcpy and handles ADB connections over various transports.
"""

import os
import sys
import subprocess
import argparse
import time
import zipfile
import urllib.request
import json
from pathlib import Path
from typing import List, Optional, Dict, Any


class AndroidMirror:
    def __init__(self):
        self.script_dir = Path(__file__).parent.absolute()
        self.tools_dir = self.script_dir / "tools"
        self.adb_path = None
        self.scrcpy_path = None
        self.verbose = False

    def log(self, message: str, level: str = "INFO"):
        """Simple logging with levels"""
        if level == "DEBUG" and not self.verbose:
            return
        print(f"[{level}] {message}")

    def check_tools_in_path(self) -> bool:
        """Check if adb and scrcpy are available in PATH"""
        try:
            subprocess.run(["adb", "version"], capture_output=True, check=True)
            subprocess.run(["scrcpy", "--version"], capture_output=True, check=True)
            self.adb_path = "adb"
            self.scrcpy_path = "scrcpy"
            self.log("Found adb and scrcpy in PATH")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False

    def setup_portable_tools(self) -> bool:
        """Download and extract portable scrcpy with adb"""
        self.tools_dir.mkdir(exist_ok=True)
        
        # Check if already downloaded
        scrcpy_exe = self.tools_dir / "scrcpy-win64" / "scrcpy.exe"
        adb_exe = self.tools_dir / "scrcpy-win64" / "adb.exe"
        
        if scrcpy_exe.exists() and adb_exe.exists():
            self.log("Portable tools already exist")
            self.adb_path = str(adb_exe)
            self.scrcpy_path = str(scrcpy_exe)
            return True

        self.log("Downloading scrcpy (portable)...")
        
        try:
            # Get latest release info from GitHub API
            api_url = "https://api.github.com/repos/Genymobile/scrcpy/releases/latest"
            with urllib.request.urlopen(api_url) as response:
                data = json.loads(response.read().decode())
            
            # Find Windows zip asset
            win_asset = None
            for asset in data.get("assets", []):
                if "win64" in asset["name"] and asset["name"].endswith(".zip"):
                    win_asset = asset
                    break
            
            if not win_asset:
                self.log("Could not find Windows release asset", "ERROR")
                return False
            
            download_url = win_asset["browser_download_url"]
            zip_path = self.tools_dir / "scrcpy.zip"
            
            self.log(f"Downloading from: {download_url}")
            urllib.request.urlretrieve(download_url, zip_path)
            
            # Extract
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(self.tools_dir)
            
            zip_path.unlink()  # Delete zip file
            
            # Set paths
            self.adb_path = str(adb_exe)
            self.scrcpy_path = str(scrcpy_exe)
            
            self.log("Successfully downloaded and extracted scrcpy")
            return True
            
        except Exception as e:
            self.log(f"Failed to download scrcpy: {e}", "ERROR")
            return False

    def run_adb(self, args: List[str], capture_output: bool = True) -> subprocess.CompletedProcess:
        """Run adb command"""
        if not self.adb_path:
            raise RuntimeError("ADB not available")
        
        cmd = [self.adb_path] + args
        self.log(f"Running: {' '.join(cmd)}", "DEBUG")
        
        return subprocess.run(cmd, capture_output=capture_output, text=True)

    def get_connected_devices(self) -> List[Dict[str, str]]:
        """Get list of connected devices"""
        result = self.run_adb(["devices", "-l"])
        devices = []
        
        for line in result.stdout.strip().split('\n')[1:]:  # Skip header
            if line.strip() and not line.startswith('*'):
                parts = line.split()
                if len(parts) >= 2 and parts[1] == "device":
                    device_id = parts[0]
                    # Parse additional info
                    info = {"id": device_id}
                    for part in parts[2:]:
                        if ":" in part:
                            key, value = part.split(":", 1)
                            info[key] = value
                    devices.append(info)
        
        return devices

    def enable_tcpip_mode(self, port: int = 5555) -> bool:
        """Enable ADB TCP/IP mode on connected device"""
        devices = self.get_connected_devices()
        if not devices:
            self.log("No devices connected via USB", "ERROR")
            return False
        
        device = devices[0]
        self.log(f"Enabling TCP/IP mode on device: {device['id']}")
        
        result = self.run_adb(["-s", device["id"], "tcpip", str(port)])
        if result.returncode == 0:
            self.log(f"TCP/IP mode enabled on port {port}")
            time.sleep(2)  # Wait for mode switch
            return True
        else:
            self.log(f"Failed to enable TCP/IP mode: {result.stderr}", "ERROR")
            return False

    def get_device_ip_addresses(self, device_id: str) -> List[str]:
        """Get IP addresses of device interfaces"""
        result = self.run_adb(["-s", device_id, "shell", "ip", "route"])
        ips = []
        
        if result.returncode == 0:
            for line in result.stdout.split('\n'):
                # Look for default routes and extract gateway IPs
                if 'default' in line:
                    parts = line.split()
                    if 'via' in parts:
                        idx = parts.index('via')
                        if idx + 1 < len(parts):
                            gateway_ip = parts[idx + 1]
                            # Infer device IP from gateway (common patterns)
                            if gateway_ip.startswith('192.168.'):
                                base = '.'.join(gateway_ip.split('.')[:-1])
                                # Try common device IPs in range
                                for last_octet in [2, 3, 100, 101, 102]:
                                    ips.append(f"{base}.{last_octet}")
                            elif gateway_ip.startswith('10.'):
                                # Similar for 10.x networks
                                base = '.'.join(gateway_ip.split('.')[:-1])
                                for last_octet in [2, 3, 100, 101, 102]:
                                    ips.append(f"{base}.{last_octet}")
        
        # Also try to get interface IPs directly
        result = self.run_adb(["-s", device_id, "shell", "ip", "addr", "show"])
        if result.returncode == 0:
            for line in result.stdout.split('\n'):
                if 'inet ' in line and 'scope global' in line:
                    parts = line.strip().split()
                    for i, part in enumerate(parts):
                        if part == 'inet' and i + 1 < len(parts):
                            ip_with_mask = parts[i + 1]
                            ip = ip_with_mask.split('/')[0]
                            if not ip.startswith('127.') and ip not in ips:
                                ips.append(ip)
        
        return ips

    def try_connect_tcp(self, ip: str, port: int = 5555) -> bool:
        """Try to connect to device via TCP/IP"""
        address = f"{ip}:{port}"
        self.log(f"Attempting to connect to {address}")
        
        result = self.run_adb(["connect", address])
        if result.returncode == 0 and "connected" in result.stdout.lower():
            self.log(f"Successfully connected to {address}")
            return True
        else:
            self.log(f"Failed to connect to {address}: {result.stdout.strip()}", "DEBUG")
            return False

    def auto_connect_tcp(self) -> bool:
        """Try to auto-connect to device over TCP/IP"""
        # First, see if there are USB devices we can query for IPs
        usb_devices = [d for d in self.get_connected_devices() if ":" not in d["id"]]
        
        candidate_ips = []
        
        # Get IPs from USB-connected devices
        for device in usb_devices:
            device_ips = self.get_device_ip_addresses(device["id"])
            candidate_ips.extend(device_ips)
            self.log(f"Found device IPs: {device_ips}", "DEBUG")
        
        # Add common Bluetooth PAN and Wi-Fi hotspot IPs
        candidate_ips.extend([
            "192.168.44.1",    # Common Android Bluetooth PAN IP
            "192.168.43.1",    # Common Android Wi-Fi hotspot IP
            "192.168.42.129",  # Another common pattern
            "10.42.0.1",       # Alternative pattern
            "172.20.10.1",     # iOS-style but sometimes used
        ])
        
        # Remove duplicates while preserving order
        seen = set()
        unique_ips = []
        for ip in candidate_ips:
            if ip not in seen:
                seen.add(ip)
                unique_ips.append(ip)
        
        self.log(f"Trying to connect to: {unique_ips}")
        
        # Try connecting with a timeout
        for ip in unique_ips:
            if self.try_connect_tcp(ip):
                return True
        
        # If no connection was successful, show a helpful message
        self.log("Could not connect to any candidate IPs", "WARNING")
        self.log("Please ensure your device is connected via USB, Wi-Fi, or Bluetooth tethering", "INFO")
        return False

    def launch_scrcpy(self, extra_args: List[str] = None) -> bool:
        """Launch scrcpy"""
        if not self.scrcpy_path:
            raise RuntimeError("scrcpy not available")
        
        # Check if we have any devices
        devices = self.get_connected_devices()
        if not devices:
            self.log("No devices connected", "ERROR")
            self.log("Please connect your Android device via USB, Wi-Fi, or Bluetooth tethering", "INFO")
            return False
        
        cmd = [self.scrcpy_path]
        if extra_args:
            cmd.extend(extra_args)
        
        self.log(f"Launching: {' '.join(cmd)}")
        self.log("Opening Android screen mirroring interface...", "INFO")
        
        try:
            # Don't capture output for scrcpy - let it run interactively
            result = subprocess.run(cmd, capture_output=False)
            if result.returncode == 0:
                self.log("Screen mirroring session ended successfully", "INFO")
            else:
                self.log(f"Screen mirroring exited with code: {result.returncode}", "WARNING")
            return result.returncode == 0
        except KeyboardInterrupt:
            self.log("Mirroring stopped by user")
            return True
        except Exception as e:
            self.log(f"Failed to launch scrcpy: {e}", "ERROR")
            return False

    def list_devices(self):
        """List connected devices"""
        devices = self.get_connected_devices()
        if not devices:
            print("No devices connected")
        else:
            print("Connected devices:")
            for device in devices:
                transport = "TCP/IP" if ":" in device["id"] else "USB"
                model = device.get("model", "Unknown")
                print(f"  {device['id']} - {model} ({transport})")


def main():
    parser = argparse.ArgumentParser(description="Android screen mirroring via Bluetooth/Wi-Fi/USB")
    parser.add_argument("--setup", action="store_true", help="Download and setup portable tools")
    parser.add_argument("--tcpip", action="store_true", help="Enable TCP/IP mode on USB device")
    parser.add_argument("--connect", metavar="IP[:PORT]", help="Connect to specific IP address")
    parser.add_argument("--no-connect", action="store_true", help="Skip auto-connection, just launch scrcpy")
    parser.add_argument("--list", action="store_true", help="List connected devices")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    parser.add_argument("--help-scrcpy", action="store_true", help="Show scrcpy help")
    parser.add_argument("extra_args", nargs="*", help="Extra arguments to pass to scrcpy")
    
    args = parser.parse_args()
    
    mirror = AndroidMirror()
    mirror.verbose = args.verbose
    
    try:
        # Show scrcpy help if requested
        if args.help_scrcpy:
            if not mirror.check_tools_in_path():
                if not mirror.setup_portable_tools():
                    mirror.log("Failed to setup tools", "ERROR")
                    return 1
            subprocess.run([mirror.scrcpy_path, "--help"])
            return 0
        
        # Setup tools if needed
        if args.setup or not mirror.check_tools_in_path():
            if not mirror.setup_portable_tools():
                mirror.log("Failed to setup tools", "ERROR")
                return 1
        
        # Handle specific commands
        if args.list:
            mirror.list_devices()
            return 0
        
        if args.tcpip:
            if not mirror.enable_tcpip_mode():
                return 1
            # After enabling TCP/IP, try to connect
            if not args.no_connect:
                mirror.auto_connect_tcp()
            return 0
        
        if args.connect:
            ip_port = args.connect
            if ":" not in ip_port:
                ip_port += ":5555"
            ip, port = ip_port.split(":", 1)
            if not mirror.try_connect_tcp(ip, int(port)):
                return 1
        
        # Auto-connect if not disabled
        if not args.no_connect and not args.connect:
            # Check if we already have TCP devices
            devices = mirror.get_connected_devices()
            tcp_devices = [d for d in devices if ":" in d["id"]]
            
            if not tcp_devices:
                mirror.log("No TCP/IP devices found, attempting auto-connect...")
                if not mirror.auto_connect_tcp():
                    mirror.log("Auto-connect failed. You may need to connect manually.", "WARNING")
        
        # Launch scrcpy
        mirror.log("Starting Android screen mirroring...", "INFO")
        if not mirror.launch_scrcpy(args.extra_args):
            mirror.log("Failed to start screen mirroring. Please check device connection.", "ERROR")
            return 1
        
        mirror.log("Screen mirroring session completed successfully!", "INFO")
        return 0
        
    except KeyboardInterrupt:
        mirror.log("Interrupted by user")
        return 0
    except Exception as e:
        mirror.log(f"Unexpected error: {e}", "ERROR")
        return 1


if __name__ == "__main__":
    sys.exit(main())
