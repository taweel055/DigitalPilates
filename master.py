"""
Pilates Master Control Application

This application runs on the master device (e.g., instructor's laptop) and
controls video playback across all connected slave devices (Pilates reformers).

Features:
- Select and broadcast videos for group classes
- Enable freeplay mode for individual exercise selection
- Stop playback across all slaves
- Real-time status display of connected slaves

Usage:
    python master.py
"""

import tkinter as tk
from tkinter import ttk, messagebox
import paho.mqtt.client as mqtt
import json
import logging
from config import (
    BROKER_IP, BROKER_PORT, TOPIC, VIDEOS,
    MASTER_WINDOW_SIZE, MASTER_TITLE,
    BG_COLOR, FG_COLOR, BUTTON_BG_PRIMARY, BUTTON_BG_SUCCESS, BUTTON_BG_DANGER,
    LABEL_FONT, CONTROL_FONT
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MasterController:
    """Main controller for the Pilates master application."""

    def __init__(self):
        self.client = None
        self.connected = False
        self.slave_count = 0
        self.slaves = {}

        self.root = tk.Tk()
        self.root.title(MASTER_TITLE)
        self.root.geometry(MASTER_WINDOW_SIZE)
        self.root.configure(bg=BG_COLOR)
        self.root.resizable(True, True)

        self._setup_mqtt()
        self._create_ui()

    def _setup_mqtt(self):
        """Initialize and connect to the MQTT broker."""
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

        try:
            self.client.connect(BROKER_IP, BROKER_PORT, 60)
            self.client.subscribe("pilates/status")  # Listen for slave status
            self.client.loop_start()
            logger.info(f"Connecting to MQTT broker at {BROKER_IP}:{BROKER_PORT}")
        except Exception as e:
            logger.error(f"Failed to connect to MQTT broker: {e}")
            messagebox.showerror(
                "Connection Error",
                f"Could not connect to MQTT broker at {BROKER_IP}:{BROKER_PORT}\n\n"
                f"Error: {e}\n\n"
                "Please ensure Mosquitto is running and the IP is correct."
            )

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        """Callback when connected to MQTT broker."""
        if reason_code == 0:
            self.connected = True
            logger.info("Connected to MQTT broker")
            self._update_status("Connected to broker")
        else:
            logger.error(f"Connection failed with code: {reason_code}")
            self._update_status(f"Connection failed: {reason_code}")

    def _on_disconnect(self, client, userdata, flags, reason_code, properties=None):
        """Callback when disconnected from MQTT broker."""
        self.connected = False
        logger.warning("Disconnected from MQTT broker")
        self._update_status("Disconnected from broker")

    def _on_message(self, client, userdata, msg):
        """Handle incoming messages from slaves."""
        try:
            payload = json.loads(msg.payload.decode())
            if msg.topic == "pilates/status":
                slave_id = payload.get("slave_id")
                status = payload.get("status")
                if slave_id:
                    self.slaves[slave_id] = status
                    self._update_slave_count()
        except json.JSONDecodeError:
            logger.warning(f"Invalid message received: {msg.payload}")

    def _create_ui(self):
        """Create the user interface."""
        # Main container with padding
        main_frame = tk.Frame(self.root, bg=BG_COLOR, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Title
        title_label = tk.Label(
            main_frame,
            text="Pilates Reformer Control",
            bg=BG_COLOR,
            fg=FG_COLOR,
            font=("Arial", 18, "bold")
        )
        title_label.pack(pady=(0, 20))

        # Status frame
        status_frame = tk.Frame(main_frame, bg=BG_COLOR)
        status_frame.pack(fill=tk.X, pady=(0, 20))

        self.status_label = tk.Label(
            status_frame,
            text="Status: Connecting...",
            bg=BG_COLOR,
            fg="#888888",
            font=LABEL_FONT
        )
        self.status_label.pack(side=tk.LEFT)

        self.slave_count_label = tk.Label(
            status_frame,
            text="Slaves: 0",
            bg=BG_COLOR,
            fg="#888888",
            font=LABEL_FONT
        )
        self.slave_count_label.pack(side=tk.RIGHT)

        # Video selection
        video_label = tk.Label(
            main_frame,
            text="Select Video for Group Class:",
            bg=BG_COLOR,
            fg=FG_COLOR,
            font=LABEL_FONT
        )
        video_label.pack(pady=(0, 5))

        self.video_var = tk.StringVar()
        style = ttk.Style()
        style.configure("Custom.TCombobox", font=CONTROL_FONT)

        self.video_dropdown = ttk.Combobox(
            main_frame,
            textvariable=self.video_var,
            values=[v[0] for v in VIDEOS],
            state="readonly",
            width=35,
            font=CONTROL_FONT
        )
        self.video_dropdown.pack(pady=(0, 20))
        if VIDEOS:
            self.video_dropdown.current(0)

        # Control buttons
        button_frame = tk.Frame(main_frame, bg=BG_COLOR)
        button_frame.pack(fill=tk.X, pady=10)

        # Start Group Class button
        self.start_button = tk.Button(
            button_frame,
            text="▶  Start Group Class",
            bg=BUTTON_BG_PRIMARY,
            fg=FG_COLOR,
            font=CONTROL_FONT,
            width=20,
            height=2,
            relief=tk.FLAT,
            cursor="hand2",
            command=self._start_group_class
        )
        self.start_button.pack(fill=tk.X, pady=5)

        # Enable Freeplay button
        self.freeplay_button = tk.Button(
            button_frame,
            text="🎮  Enable Freeplay",
            bg=BUTTON_BG_SUCCESS,
            fg=FG_COLOR,
            font=CONTROL_FONT,
            width=20,
            height=2,
            relief=tk.FLAT,
            cursor="hand2",
            command=self._enable_freeplay
        )
        self.freeplay_button.pack(fill=tk.X, pady=5)

        # Stop All button
        self.stop_button = tk.Button(
            button_frame,
            text="⏹  Stop All",
            bg=BUTTON_BG_DANGER,
            fg=FG_COLOR,
            font=CONTROL_FONT,
            width=20,
            height=2,
            relief=tk.FLAT,
            cursor="hand2",
            command=self._stop_all
        )
        self.stop_button.pack(fill=tk.X, pady=5)

        # Current mode indicator
        self.mode_label = tk.Label(
            main_frame,
            text="Mode: Idle",
            bg=BG_COLOR,
            fg="#AAAAAA",
            font=LABEL_FONT
        )
        self.mode_label.pack(pady=(20, 0))

        # Bind window close event
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

    def _publish_command(self, action, url=None):
        """Publish a command to all slaves via MQTT."""
        if not self.connected:
            messagebox.showwarning(
                "Not Connected",
                "Cannot send command: Not connected to MQTT broker."
            )
            return False

        payload = {"action": action}
        if url:
            payload["url"] = url

        try:
            result = self.client.publish(TOPIC, json.dumps(payload), qos=1)
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                logger.info(f"Published command: {action}")
                return True
            else:
                logger.error(f"Failed to publish command: {result.rc}")
                return False
        except Exception as e:
            logger.error(f"Error publishing command: {e}")
            return False

    def _start_group_class(self):
        """Start synchronized video playback on all slaves."""
        selected_title = self.video_var.get()
        if not selected_title:
            messagebox.showwarning("No Video Selected", "Please select a video first.")
            return

        # Find the URL for the selected video
        url = None
        for title, video_url in VIDEOS:
            if title == selected_title:
                url = video_url
                break

        if url:
            if self._publish_command("group_play", url):
                self.mode_label.config(text=f"Mode: Group Class - {selected_title}")
                logger.info(f"Started group class: {selected_title}")

    def _enable_freeplay(self):
        """Enable freeplay mode on all slaves."""
        if self._publish_command("freeplay"):
            self.mode_label.config(text="Mode: Freeplay")
            logger.info("Enabled freeplay mode")

    def _stop_all(self):
        """Stop playback on all slaves."""
        if self._publish_command("stop"):
            self.mode_label.config(text="Mode: Idle")
            logger.info("Stopped all playback")

    def _update_status(self, status):
        """Update the status label in the UI."""
        if hasattr(self, 'status_label'):
            self.status_label.config(text=f"Status: {status}")

    def _update_slave_count(self):
        """Update the slave count display."""
        count = len(self.slaves)
        if hasattr(self, 'slave_count_label'):
            self.slave_count_label.config(text=f"Slaves: {count}")

    def _on_closing(self):
        """Handle window close event."""
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
        self.root.destroy()

    def run(self):
        """Start the main application loop."""
        logger.info("Starting Pilates Master Control")
        self.root.mainloop()


def main():
    """Entry point for the master application."""
    app = MasterController()
    app.run()


if __name__ == "__main__":
    main()
