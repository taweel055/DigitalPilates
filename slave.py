"""
Pilates Slave Application

This application runs on slave devices (mini-PCs/tablets connected to
touchscreens mounted on Pilates reformers). It receives commands from
the master application and plays videos accordingly.

Features:
- Listen for master commands via MQTT
- Play synchronized videos during group classes
- Display touch-friendly grid for freeplay mode
- Fullscreen video playback with touch controls

Usage:
    python slave.py
    python slave.py --slave-id REFORMER-01
    python slave.py --windowed  # Run in windowed mode for testing
"""

import tkinter as tk
import paho.mqtt.client as mqtt
import json
import vlc
import threading
import logging
import argparse
import uuid
import sys
from config import (
    BROKER_IP, BROKER_PORT, TOPIC, VIDEOS,
    SLAVE_TITLE, BG_COLOR, FG_COLOR, BUTTON_BG_GRID, VIDEO_BG,
    GRID_COLUMNS, BUTTON_FONT
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SlaveController:
    """Main controller for the Pilates slave application."""

    def __init__(self, slave_id=None, fullscreen=True):
        self.slave_id = slave_id or f"REFORMER-{uuid.uuid4().hex[:8].upper()}"
        self.fullscreen = fullscreen
        self.client = None
        self.connected = False
        self.current_mode = "freeplay"  # Default to freeplay
        self.is_playing = False

        # Initialize VLC
        self.vlc_instance = vlc.Instance('--no-xlib', '--quiet')
        self.player = self.vlc_instance.media_player_new()

        # Initialize UI
        self.root = tk.Tk()
        self.root.title(f"{SLAVE_TITLE} - {self.slave_id}")
        self.root.configure(bg=BG_COLOR)

        if self.fullscreen:
            self.root.attributes('-fullscreen', True)
        else:
            self.root.geometry("800x600")

        self._setup_mqtt()
        self._create_ui()
        self._setup_player()

        # Periodic status update
        self._send_status()

    def _setup_mqtt(self):
        """Initialize and connect to the MQTT broker."""
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

        try:
            self.client.connect(BROKER_IP, BROKER_PORT, 60)
            self.client.subscribe(TOPIC)
            self.client.loop_start()
            logger.info(f"Slave {self.slave_id} connecting to MQTT broker at {BROKER_IP}:{BROKER_PORT}")
        except Exception as e:
            logger.error(f"Failed to connect to MQTT broker: {e}")
            # Continue running in standalone mode

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        """Callback when connected to MQTT broker."""
        if reason_code == 0:
            self.connected = True
            logger.info(f"Slave {self.slave_id} connected to MQTT broker")
            self._send_status()
        else:
            logger.error(f"Connection failed with code: {reason_code}")

    def _on_disconnect(self, client, userdata, flags, reason_code, properties=None):
        """Callback when disconnected from MQTT broker."""
        self.connected = False
        logger.warning(f"Slave {self.slave_id} disconnected from MQTT broker")

    def _on_message(self, client, userdata, msg):
        """Handle incoming commands from master."""
        try:
            payload = json.loads(msg.payload.decode())
            action = payload.get("action")
            logger.info(f"Received command: {action}")

            if action == "group_play":
                url = payload.get("url")
                if url:
                    self.current_mode = "group"
                    # Run on main thread
                    self.root.after(0, lambda: self._play_video(url))

            elif action == "freeplay":
                self.current_mode = "freeplay"
                self.root.after(0, self._show_freeplay)

            elif action == "stop":
                self.root.after(0, self._stop_video)

        except json.JSONDecodeError:
            logger.warning(f"Invalid message received: {msg.payload}")

    def _create_ui(self):
        """Create the user interface."""
        # Video canvas (for video playback)
        self.video_frame = tk.Frame(self.root, bg=VIDEO_BG)
        self.video_canvas = tk.Canvas(self.video_frame, bg=VIDEO_BG, highlightthickness=0)
        self.video_canvas.pack(fill=tk.BOTH, expand=True)

        # Back button overlay (visible during video playback in freeplay mode)
        self.back_button = tk.Button(
            self.video_frame,
            text="← Back",
            bg="#333333",
            fg=FG_COLOR,
            font=("Arial", 14),
            relief=tk.FLAT,
            cursor="hand2",
            command=self._on_back_pressed
        )

        # Grid frame (for freeplay selection)
        self.grid_frame = tk.Frame(self.root, bg=BG_COLOR)
        self._create_grid()

        # Waiting overlay (shown during group class waiting)
        self.waiting_frame = tk.Frame(self.root, bg=BG_COLOR)
        waiting_label = tk.Label(
            self.waiting_frame,
            text="Waiting for instructor...",
            bg=BG_COLOR,
            fg="#666666",
            font=("Arial", 24)
        )
        waiting_label.pack(expand=True)

        # Exit hint (for fullscreen mode)
        if self.fullscreen:
            exit_hint = tk.Label(
                self.grid_frame,
                text="Press Escape to exit fullscreen",
                bg=BG_COLOR,
                fg="#444444",
                font=("Arial", 10)
            )
            exit_hint.pack(side=tk.BOTTOM, pady=10)

        # Bind escape key
        self.root.bind('<Escape>', self._toggle_fullscreen)

        # Bind click on video to show/hide back button
        self.video_canvas.bind('<Button-1>', self._on_video_click)

        # Show freeplay grid by default
        self._show_freeplay()

    def _create_grid(self):
        """Create the freeplay video selection grid."""
        # Title
        title_label = tk.Label(
            self.grid_frame,
            text="Select an Exercise",
            bg=BG_COLOR,
            fg=FG_COLOR,
            font=("Arial", 24, "bold")
        )
        title_label.pack(pady=20)

        # Button container
        button_container = tk.Frame(self.grid_frame, bg=BG_COLOR)
        button_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # Configure grid
        for i in range(GRID_COLUMNS):
            button_container.columnconfigure(i, weight=1, uniform="col")

        rows_needed = (len(VIDEOS) + GRID_COLUMNS - 1) // GRID_COLUMNS
        for i in range(rows_needed):
            button_container.rowconfigure(i, weight=1, uniform="row")

        # Create buttons
        for i, (title, url) in enumerate(VIDEOS):
            row = i // GRID_COLUMNS
            col = i % GRID_COLUMNS

            btn = tk.Button(
                button_container,
                text=title,
                bg=BUTTON_BG_GRID,
                fg=FG_COLOR,
                font=BUTTON_FONT,
                relief=tk.FLAT,
                cursor="hand2",
                activebackground="#333333",
                activeforeground=FG_COLOR,
                command=lambda u=url: self._play_video(u)
            )
            btn.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")

    def _setup_player(self):
        """Configure the VLC player with the video canvas."""
        # Wait for canvas to be ready
        self.root.update_idletasks()

        # Set video output to canvas
        if sys.platform == "win32":
            self.player.set_hwnd(self.video_canvas.winfo_id())
        else:
            self.player.set_xwindow(self.video_canvas.winfo_id())

        # Disable keyboard/mouse input handling by VLC
        self.player.video_set_key_input(False)
        self.player.video_set_mouse_input(False)

        # Set up end event handler
        events = self.player.event_manager()
        events.event_attach(vlc.EventType.MediaPlayerEndReached, self._on_video_end)

    def _play_video(self, url):
        """Play a video from the given URL."""
        logger.info(f"Playing video: {url}")

        try:
            # Create and set media
            media = self.vlc_instance.media_new(url)
            self.player.set_media(media)

            # Switch to video view
            self.grid_frame.pack_forget()
            self.waiting_frame.pack_forget()
            self.video_frame.pack(fill=tk.BOTH, expand=True)

            # Show back button only in freeplay mode
            if self.current_mode == "freeplay":
                self.back_button.place(x=20, y=20)
            else:
                self.back_button.place_forget()

            # Start playback
            self.player.play()
            self.is_playing = True
            self._send_status()

        except Exception as e:
            logger.error(f"Error playing video: {e}")
            self._show_freeplay()

    def _stop_video(self):
        """Stop video playback."""
        logger.info("Stopping video")
        self.player.stop()
        self.is_playing = False
        self._show_freeplay()
        self._send_status()

    def _show_freeplay(self):
        """Show the freeplay selection grid."""
        self.player.stop()
        self.is_playing = False
        self.video_frame.pack_forget()
        self.waiting_frame.pack_forget()
        self.back_button.place_forget()
        self.grid_frame.pack(fill=tk.BOTH, expand=True)
        self._send_status()

    def _on_back_pressed(self):
        """Handle back button press during freeplay video."""
        if self.current_mode == "freeplay":
            self._stop_video()

    def _on_video_click(self, event):
        """Handle click on video canvas."""
        # Toggle back button visibility in freeplay mode
        if self.current_mode == "freeplay":
            if self.back_button.winfo_viewable():
                self.back_button.place_forget()
            else:
                self.back_button.place(x=20, y=20)

    def _on_video_end(self, event):
        """Handle video end event."""
        logger.info("Video ended")
        self.is_playing = False

        # In freeplay mode, return to grid
        if self.current_mode == "freeplay":
            self.root.after(0, self._show_freeplay)

        self._send_status()

    def _toggle_fullscreen(self, event=None):
        """Toggle fullscreen mode."""
        self.fullscreen = not self.fullscreen
        self.root.attributes('-fullscreen', self.fullscreen)

    def _send_status(self):
        """Send status update to master."""
        if self.connected and self.client:
            status = {
                "slave_id": self.slave_id,
                "status": "playing" if self.is_playing else "idle",
                "mode": self.current_mode
            }
            try:
                self.client.publish("pilates/status", json.dumps(status))
            except Exception as e:
                logger.error(f"Error sending status: {e}")

        # Schedule next status update
        self.root.after(5000, self._send_status)

    def _on_closing(self):
        """Handle window close event."""
        self.player.stop()
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
        self.root.destroy()

    def run(self):
        """Start the main application loop."""
        logger.info(f"Starting Pilates Slave: {self.slave_id}")
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        self.root.mainloop()


def main():
    """Entry point for the slave application."""
    parser = argparse.ArgumentParser(description="Pilates Slave Application")
    parser.add_argument(
        "--slave-id",
        type=str,
        default=None,
        help="Unique identifier for this slave (e.g., REFORMER-01)"
    )
    parser.add_argument(
        "--windowed",
        action="store_true",
        help="Run in windowed mode (for testing)"
    )

    args = parser.parse_args()

    app = SlaveController(
        slave_id=args.slave_id,
        fullscreen=not args.windowed
    )
    app.run()


if __name__ == "__main__":
    main()
