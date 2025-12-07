# Windows-Based Pilates Reformer Synchronization System

A Python-based master-slave video synchronization system for Pilates studios. The master application runs on an instructor's device and controls video playback across multiple slave devices (mini-PCs/tablets) connected to touchscreens mounted on Pilates reformers.

## Features

- **Master Control**: Graphical interface to select and broadcast videos for group classes
- **Freeplay Mode**: Touch-friendly grid for individual exercise selection on each reformer
- **Synchronized Playback**: All slaves play the same video during group classes
- **MQTT Communication**: Low-latency, reliable messaging over local network
- **Scalability**: Supports up to 10+ slave devices
- **Dark Theme**: Modern, professional dark UI

## System Requirements

### Hardware
- **Master Device**: Windows PC/laptop (instructor station)
- **Slave Devices**: Windows mini-PCs (e.g., Intel NUC) or tablets (e.g., Surface) with touchscreens
- **Network**: All devices on the same local WiFi or Ethernet network

### Software
- Python 3.10 or later
- VLC Media Player (for video playback backend)
- Mosquitto MQTT Broker

## Installation

### 1. Install Python

Download and install Python from https://www.python.org/downloads

**Important**: During installation, check "Add Python to PATH"

### 2. Install VLC Media Player

Download and install VLC from https://www.videolan.org/vlc

### 3. Install MQTT Broker (Mosquitto)

Download Mosquitto from https://mosquitto.org/download

After installation, start the broker:
```cmd
mosquitto -v
```

Note the IP address of the machine running Mosquitto (use `ipconfig` in Command Prompt).

### 4. Install Python Dependencies

Open Command Prompt and run:
```cmd
pip install -r requirements.txt
```

Or install individually:
```cmd
pip install paho-mqtt python-vlc
```

### 5. Configure the System

Edit `config.py` and update:
- `BROKER_IP`: IP address of the machine running Mosquitto
- `VIDEOS`: List of video titles and URLs

## Video Hosting

### Option 1: Python HTTP Server (Simple)

In a folder containing your videos:
```cmd
python -m http.server 80
```

Videos will be accessible at `http://<your-ip>/video-name.mp4`

### Option 2: Shared Network Drive

Place videos on a network drive and use file paths:
```python
VIDEOS = [
    ("The Hundred", "\\\\server\\videos\\hundred.mp4"),
    # ...
]
```

## Usage

### Starting the System

1. **Start Mosquitto** (on master or dedicated PC):
   ```cmd
   mosquitto -v
   ```

2. **Start the Master Application** (on instructor's device):
   ```cmd
   python master.py
   ```

3. **Start Slave Applications** (on each reformer device):
   ```cmd
   python slave.py
   ```

   With custom ID:
   ```cmd
   python slave.py --slave-id REFORMER-01
   ```

   In windowed mode (for testing):
   ```cmd
   python slave.py --windowed
   ```

### Master Controls

- **Start Group Class**: Select a video from dropdown and click to broadcast to all slaves
- **Enable Freeplay**: Switch all slaves to individual selection mode
- **Stop All**: Stop playback on all slaves and return to freeplay

### Slave Interface

- **Freeplay Mode**: Touch-friendly grid to select individual exercises
- **Group Mode**: Displays synchronized video from master
- Press **Escape** to toggle fullscreen

## Auto-Start on Boot (Windows)

### Using Task Scheduler

1. Open Task Scheduler
2. Create Basic Task → Name: "Pilates Slave"
3. Trigger: "When the computer starts"
4. Action: "Start a program"
5. Program: `python.exe`
6. Arguments: `C:\path\to\slave.py --slave-id REFORMER-01`
7. Check "Open Properties dialog" → Configure for Windows 10/11

### Using Startup Folder

1. Press `Win + R`, type `shell:startup`
2. Create a shortcut to `slave.py` or create a batch file:
   ```batch
   @echo off
   cd C:\path\to\DigitalPilates
   python slave.py --slave-id REFORMER-01
   ```

## Project Structure

```
DigitalPilates/
├── config.py        # Configuration settings
├── master.py        # Master control application
├── slave.py         # Slave application
├── requirements.txt # Python dependencies
└── README.md        # This file
```

## Troubleshooting

### Connection Issues
- Ensure all devices are on the same network
- Check firewall allows port 1883 (MQTT)
- Verify Mosquitto is running: `netstat -an | findstr 1883`

### Video Playback Issues
- Verify VLC is installed correctly
- Test video URLs in a web browser
- Check video codec compatibility (MP4/H.264 recommended)

### Python Issues
- Ensure Python is in PATH: `python --version`
- Reinstall dependencies: `pip install --upgrade paho-mqtt python-vlc`

## Firewall Configuration

Allow these ports through Windows Firewall:
- **1883**: MQTT (master and all slaves)
- **80/8080**: HTTP video server (if using Python HTTP server)

```cmd
netsh advfirewall firewall add rule name="MQTT" dir=in action=allow protocol=TCP localport=1883
netsh advfirewall firewall add rule name="HTTP Video" dir=in action=allow protocol=TCP localport=80
```

## Security Notes

- This system is designed for **local network use only**
- MQTT communication is unencrypted by default
- For production use, consider:
  - Enabling MQTT authentication in Mosquitto
  - Using TLS/SSL for MQTT connections
  - Restricting network access to authorized devices

## License

This project is provided as-is for educational and commercial use in Pilates studio environments.
