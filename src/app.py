"""
Main application controller for Clipboard History Manager.
Coordinates between database, clipboard monitor, and GUI.
"""

import sys
import signal
from typing import Optional
from .database import ClipboardDatabase
from .clipboard_monitor import ClipboardMonitor, SimpleClipboardMonitor
from .gui import ClipboardGUI


class ClipboardHistoryApp:
    """Main application class that coordinates all components."""

    def __init__(self, db_path: str = "clipboard_history.db",
                 use_simple_monitor: bool = False):
        """
        Initialize the application.

        Args:
            db_path: Path to SQLite database file
            use_simple_monitor: If True, use text-only clipboard monitor
        """
        self.db_path = db_path
        self.use_simple_monitor = use_simple_monitor

        # Initialize components
        print("Initializing Clipboard History Manager...")

        # Database
        self.db = ClipboardDatabase(db_path)
        print(f"Database initialized: {db_path}")

        # Clipboard monitor
        self._init_monitor()

        # GUI
        self.gui = ClipboardGUI(self.db, on_copy_callback=self._on_entry_copied)
        print("GUI initialized")

        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _init_monitor(self):
        """Initialize clipboard monitor."""
        try:
            if self.use_simple_monitor:
                self.monitor = SimpleClipboardMonitor(
                    callback=self._on_clipboard_change,
                    poll_interval=0.5
                )
            else:
                self.monitor = ClipboardMonitor(
                    callback=self._on_clipboard_change,
                    poll_interval=0.5
                )

            print("Clipboard monitor initialized")

        except Exception as e:
            print(f"Error initializing clipboard monitor: {e}")
            print("Falling back to simple text-only monitor...")
            self.monitor = SimpleClipboardMonitor(
                callback=self._on_clipboard_change,
                poll_interval=0.5
            )

    def _on_clipboard_change(self, content_type: str,
                             content_text: Optional[str],
                             content_image: Optional[bytes]):
        """
        Callback when clipboard content changes.

        Args:
            content_type: Type of content ('text' or 'image')
            content_text: Text content if applicable
            content_image: Image bytes if applicable
        """
        try:
            # Add to database
            entry_id = self.db.add_entry(
                content_type=content_type,
                content_text=content_text,
                content_image=content_image
            )

            print(f"New clipboard entry saved (ID: {entry_id}, Type: {content_type})")

        except Exception as e:
            print(f"Error saving clipboard entry: {e}")

    def _on_entry_copied(self, entry_id: int):
        """
        Callback when user re-copies an entry from history.

        Args:
            entry_id: ID of the entry that was copied
        """
        print(f"Entry {entry_id} re-copied from history")

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        print("\nShutting down gracefully...")
        self.shutdown()
        sys.exit(0)

    def run(self):
        """Start the application."""
        print("\nStarting Clipboard History Manager...")
        print("The application will now monitor your clipboard.")
        print("Close the GUI window to exit.\n")

        # Start monitoring
        self.monitor.start()

        # Run GUI (blocking)
        try:
            self.gui.run()
        except KeyboardInterrupt:
            print("\nKeyboard interrupt received")
        finally:
            self.shutdown()

    def shutdown(self):
        """Clean shutdown of all components."""
        print("Shutting down...")

        # Stop monitor
        if hasattr(self, 'monitor'):
            self.monitor.cleanup()

        # Close database
        if hasattr(self, 'db'):
            self.db.close()

        print("Shutdown complete")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Clipboard History Manager - Track and reuse clipboard history"
    )

    parser.add_argument(
        '--db',
        default='clipboard_history.db',
        help='Path to database file (default: clipboard_history.db)'
    )

    parser.add_argument(
        '--simple',
        action='store_true',
        help='Use simple text-only clipboard monitor'
    )

    args = parser.parse_args()

    # Create and run application
    app = ClipboardHistoryApp(
        db_path=args.db,
        use_simple_monitor=args.simple
    )

    app.run()


if __name__ == '__main__':
    main()
