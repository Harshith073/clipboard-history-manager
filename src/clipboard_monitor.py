"""
Clipboard monitoring service that detects and captures clipboard changes.
Supports both text and image content.
"""

import threading
import time
from tkinter import Tk
from PIL import Image, ImageGrab
import io
from typing import Optional, Callable
import hashlib


class ClipboardMonitor:
    """Monitors system clipboard for changes and captures content."""

    def __init__(self, callback: Callable, poll_interval: float = 0.5):
        """
        Initialize clipboard monitor.

        Args:
            callback: Function to call when clipboard changes (receives content_type, content)
            poll_interval: Time in seconds between clipboard checks
        """
        self.callback = callback
        self.poll_interval = poll_interval
        self.running = False
        self.monitor_thread = None
        self.last_text_hash = None
        self.last_image_hash = None

        # Create hidden Tkinter root for clipboard access
        self.root = Tk()
        self.root.withdraw()

    def _get_text_from_clipboard(self) -> Optional[str]:
        """Get text content from clipboard."""
        try:
            # Clear any pending events
            self.root.update()
            text = self.root.clipboard_get()
            return text if text else None
        except Exception:
            return None

    def _get_image_from_clipboard(self) -> Optional[bytes]:
        """Get image content from clipboard."""
        try:
            # Try to grab image from clipboard
            image = ImageGrab.grabclipboard()

            if image is not None and isinstance(image, Image.Image):
                # Convert PIL Image to bytes
                img_byte_arr = io.BytesIO()
                image.save(img_byte_arr, format='PNG')
                return img_byte_arr.getvalue()

            return None
        except Exception:
            return None

    def _hash_content(self, content) -> str:
        """Generate hash of content for comparison."""
        if isinstance(content, str):
            return hashlib.md5(content.encode('utf-8')).hexdigest()
        elif isinstance(content, bytes):
            return hashlib.md5(content).hexdigest()
        return ""

    def _monitor_loop(self):
        """Main monitoring loop that runs in a separate thread."""
        while self.running:
            try:
                # Check for text content
                text_content = self._get_text_from_clipboard()
                if text_content:
                    text_hash = self._hash_content(text_content)
                    if text_hash != self.last_text_hash:
                        # New text content detected
                        self.last_text_hash = text_hash
                        self.last_image_hash = None  # Reset image hash
                        self.callback('text', text_content, None)

                # Check for image content (only if no text was found)
                else:
                    image_content = self._get_image_from_clipboard()
                    if image_content:
                        image_hash = self._hash_content(image_content)
                        if image_hash != self.last_image_hash:
                            # New image content detected
                            self.last_image_hash = image_hash
                            self.last_text_hash = None  # Reset text hash
                            self.callback('image', None, image_content)

            except Exception as e:
                # Log error but continue monitoring
                print(f"Error in clipboard monitor: {e}")

            time.sleep(self.poll_interval)

    def start(self):
        """Start monitoring clipboard."""
        if self.running:
            return

        self.running = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        print("Clipboard monitoring started")

    def stop(self):
        """Stop monitoring clipboard."""
        self.running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2)
        print("Clipboard monitoring stopped")

    def cleanup(self):
        """Clean up resources."""
        self.stop()
        if self.root:
            try:
                self.root.destroy()
            except Exception:
                pass


# Alternative implementation using pyperclip (text only, simpler)
class SimpleClipboardMonitor:
    """Simpler clipboard monitor for text-only monitoring using pyperclip."""

    def __init__(self, callback: Callable, poll_interval: float = 0.5):
        """
        Initialize simple clipboard monitor.

        Args:
            callback: Function to call when clipboard changes
            poll_interval: Time in seconds between checks
        """
        try:
            import pyperclip
            self.pyperclip = pyperclip
        except ImportError:
            raise ImportError("pyperclip not installed. Install with: pip install pyperclip")

        self.callback = callback
        self.poll_interval = poll_interval
        self.running = False
        self.monitor_thread = None
        self.last_content = ""

    def _monitor_loop(self):
        """Main monitoring loop."""
        while self.running:
            try:
                current_content = self.pyperclip.paste()

                if current_content and current_content != self.last_content:
                    self.last_content = current_content
                    self.callback('text', current_content, None)

            except Exception as e:
                print(f"Error in clipboard monitor: {e}")

            time.sleep(self.poll_interval)

    def start(self):
        """Start monitoring."""
        if self.running:
            return

        self.running = True
        # Initialize with current clipboard content
        try:
            self.last_content = self.pyperclip.paste()
        except Exception:
            self.last_content = ""

        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        print("Clipboard monitoring started (text-only mode)")

    def stop(self):
        """Stop monitoring."""
        self.running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2)
        print("Clipboard monitoring stopped")

    def cleanup(self):
        """Clean up resources."""
        self.stop()
