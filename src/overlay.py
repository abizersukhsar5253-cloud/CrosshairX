"""
Crosshair Overlay Window
========================
ANTI-CHEAT SAFETY:
  - This app does NOT inject into game memory
  - This app does NOT modify any game files
  - It only renders a transparent visual overlay on top of all windows
  - Use at your own risk in competitive games (some anti-cheats may flag overlays)
"""

from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QRect
from PyQt6.QtGui import QPainter, QColor, QPen, QScreen
import sys


class CrosshairOverlay(QWidget):
    """
    Transparent, always-on-top, click-through overlay window.
    Renders the crosshair centered on the primary screen.
    """

    def __init__(self):
        super().__init__()

        # Default crosshair settings
        self.settings = {
            "enabled": True,
            "shape": "cross",          # cross | dot | circle | cross+dot
            "color": "#00ff88",
            "thickness": 2,
            "size": 10,
            "opacity": 1.0,
            # Shotgun spread indicator
            "shotgun_enabled": False,
            "shotgun_color": "#00ff88",
            "shotgun_size": 30,
            "shotgun_thickness": 1,
        }

        self._setup_window()

    def _setup_window(self):
        """Configure the overlay window properties."""
        # Remove all window decorations
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |             # hides from taskbar
            Qt.WindowType.WindowTransparentForInput  # click-through
        )

        # Transparent background
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        # Cover the entire primary screen
        self._fit_to_screen()
        self.show()

    def _fit_to_screen(self):
        """Resize overlay to match primary screen resolution."""
        screen: QScreen = self.screen() or self.primaryScreen()
        if screen:
            geo = screen.geometry()
        else:
            geo = QRect(0, 0, 1920, 1080)
        self.setGeometry(geo)

    def apply_settings(self, settings: dict):
        """Receive updated settings from the control panel and repaint."""
        self.settings.update(settings)
        self._fit_to_screen()   # re-center if resolution changed
        self.update()           # trigger repaint

    # ------------------------------------------------------------------ #
    #  Painting                                                            #
    # ------------------------------------------------------------------ #

    def paintEvent(self, event):
        if not self.settings["enabled"]:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Center of screen
        cx = self.width() // 2
        cy = self.height() // 2

        color = QColor(self.settings["color"])
        color.setAlphaF(self.settings["opacity"])
        pen = QPen(color, self.settings["thickness"])
        pen.setCapStyle(Qt.PenCapStyle.FlatCap)
        painter.setPen(pen)
        painter.setBrush(color)

        shape = self.settings["shape"]
        sz = self.settings["size"]
        th = self.settings["thickness"]

        # Draw shotgun spread indicator first (behind main crosshair)
        if self.settings["shotgun_enabled"]:
            sc = QColor(self.settings["shotgun_color"])
            sc.setAlphaF(self.settings["opacity"] * 0.7)
            sp = QPen(sc, self.settings["shotgun_thickness"])
            painter.setPen(sp)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            r = self.settings["shotgun_size"]
            painter.drawEllipse(cx - r, cy - r, r * 2, r * 2)

        # Restore main crosshair pen
        painter.setPen(pen)
        painter.setBrush(color)

        if shape == "cross":
            self._draw_cross(painter, cx, cy, sz, th)

        elif shape == "dot":
            dot_r = max(2, th + 1)
            painter.drawEllipse(cx - dot_r, cy - dot_r, dot_r * 2, dot_r * 2)

        elif shape == "circle":
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(cx - sz, cy - sz, sz * 2, sz * 2)

        elif shape == "cross+dot":
            self._draw_cross(painter, cx, cy, sz, th)
            dot_r = max(2, th + 1)
            painter.setBrush(color)
            painter.drawEllipse(cx - dot_r, cy - dot_r, dot_r * 2, dot_r * 2)

        painter.end()

    def _draw_cross(self, painter, cx, cy, sz, th):
        """Draw a classic + crosshair with a center gap."""
        gap = max(2, th * 2)  # small gap in the center
        # Horizontal arms
        painter.drawLine(cx - sz, cy, cx - gap, cy)
        painter.drawLine(cx + gap, cy, cx + sz, cy)
        # Vertical arms
        painter.drawLine(cx, cy - sz, cx, cy - gap)
        painter.drawLine(cx, cy + gap, cx, cy + sz)
