"""
Crosshair Overlay App — Entry Point
=====================================
Run this file to start the app:
    python main.py

Requirements:
    pip install PyQt6 keyboard

ANTI-CHEAT SAFETY:
    This app ONLY renders a transparent visual overlay.
    It does NOT touch game memory, processes, or files.
"""

import sys
import threading
import keyboard  # global hotkey support

from PyQt6.QtWidgets import QApplication
from overlay import CrosshairOverlay
from settings_panel import SettingsPanel


def register_hotkeys(panel: SettingsPanel):
    """Register global hotkeys in a background thread."""

    def _toggle():
        # Qt UI must be updated from the main thread — use a timer trick
        from PyQt6.QtCore import QMetaObject, Qt
        QMetaObject.invokeMethod(panel, "_toggle_overlay",
                                 Qt.ConnectionType.QueuedConnection)

    # Alt+X  → toggle overlay on/off
    keyboard.add_hotkey("alt+x", _toggle, suppress=False)

    # Keep the hotkey listener alive in background
    keyboard.wait()  # blocks this thread forever


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # keep running when panel is hidden

    # Create overlay (transparent fullscreen window)
    overlay = CrosshairOverlay()

    # Create settings panel
    panel = SettingsPanel(overlay)
    panel.show()

    # Start global hotkey listener in a daemon thread
    hotkey_thread = threading.Thread(target=register_hotkeys, args=(panel,), daemon=True)
    hotkey_thread.start()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
