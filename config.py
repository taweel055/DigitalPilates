"""
Configuration file for the Pilates Reformer Synchronization System.
Update these settings to match your network and video server setup.
"""

# MQTT Broker Configuration
BROKER_IP = "192.168.1.100"  # IP address of the MQTT broker (usually the master device)
BROKER_PORT = 1883           # Default MQTT port
TOPIC = "pilates/command"    # MQTT topic for commands

# Video Library - Update with your video titles and URLs
# Format: (Title, URL)
VIDEOS = [
    ("The Hundred", "http://192.168.1.100/videos/hundred.mp4"),
    ("Footwork Series", "http://192.168.1.100/videos/footwork.mp4"),
    ("Teaser Flow", "http://192.168.1.100/videos/teaser.mp4"),
    ("Leg Circles", "http://192.168.1.100/videos/leg_circles.mp4"),
    ("Roll Up", "http://192.168.1.100/videos/roll_up.mp4"),
    ("Spine Twist", "http://192.168.1.100/videos/spine_twist.mp4"),
    ("Side Kick", "http://192.168.1.100/videos/side_kick.mp4"),
    ("Swan Dive", "http://192.168.1.100/videos/swan_dive.mp4"),
    ("Full Class 45min", "http://192.168.1.100/videos/full_class.mp4"),
]

# UI Configuration
MASTER_WINDOW_SIZE = "500x500"
MASTER_TITLE = "Pilates Master Control"
SLAVE_TITLE = "Pilates Reformer"

# Colors (Dark Theme)
BG_COLOR = "#1A1A1A"
FG_COLOR = "#FFFFFF"
BUTTON_BG_PRIMARY = "#0066FF"
BUTTON_BG_SUCCESS = "#00AA00"
BUTTON_BG_DANGER = "#FF3300"
BUTTON_BG_GRID = "#222222"
VIDEO_BG = "#000000"

# Grid Configuration for Slave Freeplay Mode
GRID_COLUMNS = 3
BUTTON_FONT = ("Arial", 18)
LABEL_FONT = ("Arial", 14)
CONTROL_FONT = ("Arial", 12)
