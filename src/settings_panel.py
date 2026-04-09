"""
Crosshair Settings Panel
========================
The main UI window where users configure the crosshair.
Communicates with CrosshairOverlay via apply_settings().
"""

import json
import os
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QSlider, QComboBox, QPushButton, QColorDialog,
    QCheckBox, QLineEdit, QGroupBox, QGridLayout,
    QInputDialog, QMessageBox, QSystemTrayIcon, QMenu
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor, QIcon, QPixmap, QPainter, QAction, QPen

PRESETS_FILE = os.path.join(os.path.dirname(__file__), "presets.json")

DEFAULT_SETTINGS = {
    "enabled": True,
    "shape": "cross",
    "color": "#00ff88",
    "thickness": 2,
    "size": 10,
    "opacity": 1.0,
    "shotgun_enabled": False,
    "shotgun_color": "#00ff88",
    "shotgun_size": 30,
    "shotgun_thickness": 1,
}


def _color_swatch(hex_color: str, size=24) -> QPixmap:
    """Create a small colored square pixmap for color buttons."""
    px = QPixmap(size, size)
    px.fill(QColor(hex_color))
    painter = QPainter(px)
    painter.setPen(QColor("#888888"))
    painter.drawRect(0, 0, size - 1, size - 1)
    painter.end()
    return px


class SettingsPanel(QMainWindow):
    def __init__(self, overlay):
        super().__init__()
        self.overlay = overlay
        self.settings = dict(DEFAULT_SETTINGS)
        self.presets = {}
        self._load_presets()
        self._build_ui()
        self._setup_tray()
        self._push_settings()

    # ------------------------------------------------------------------ #
    #  UI Construction                                                     #
    # ------------------------------------------------------------------ #

    def _build_ui(self):
        self.setWindowTitle("Crosshair Overlay — Settings")
        self.setMinimumWidth(400)
        self.setMaximumWidth(500)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setSpacing(10)
        root.setContentsMargins(14, 14, 14, 14)

        # ── Enable toggle ──────────────────────────────────────────────
        top_row = QHBoxLayout()
        self.chk_enabled = QCheckBox("Overlay enabled")
        self.chk_enabled.setChecked(True)
        self.chk_enabled.toggled.connect(self._on_change)
        top_row.addWidget(self.chk_enabled)
        top_row.addStretch()
        lbl_hotkey = QLabel("Hotkey: Alt+X")
        lbl_hotkey.setStyleSheet("color: gray; font-size: 11px;")
        top_row.addWidget(lbl_hotkey)
        root.addLayout(top_row)

        # ── Live preview ───────────────────────────────────────────────
        preview_group = QGroupBox("Live preview")
        preview_layout = QVBoxLayout(preview_group)
        self.preview = CrosshairPreview()
        self.preview.setFixedHeight(120)
        preview_layout.addWidget(self.preview)
        root.addWidget(preview_group)

        # ── Crosshair style ────────────────────────────────────────────
        style_group = QGroupBox("Crosshair style")
        grid = QGridLayout(style_group)
        grid.setVerticalSpacing(8)

        # Shape
        grid.addWidget(QLabel("Shape"), 0, 0)
        self.cmb_shape = QComboBox()
        self.cmb_shape.addItems(["cross", "dot", "circle", "cross+dot"])
        self.cmb_shape.currentTextChanged.connect(self._on_change)
        grid.addWidget(self.cmb_shape, 0, 1, 1, 2)

        # Color
        grid.addWidget(QLabel("Color"), 1, 0)
        self.btn_color = QPushButton()
        self.btn_color.setFixedSize(32, 24)
        self.btn_color.clicked.connect(lambda: self._pick_color("color", self.btn_color))
        grid.addWidget(self.btn_color, 1, 1)
        self.lbl_color_hex = QLineEdit(self.settings["color"])
        self.lbl_color_hex.setMaximumWidth(90)
        self.lbl_color_hex.editingFinished.connect(self._on_hex_edit)
        grid.addWidget(self.lbl_color_hex, 1, 2)

        # Thickness
        grid.addWidget(QLabel("Thickness"), 2, 0)
        self.sld_thickness, lbl_t = self._slider(1, 10, self.settings["thickness"])
        self.sld_thickness.valueChanged.connect(lambda v: (lbl_t.setText(str(v)), self._on_change()))
        grid.addWidget(self.sld_thickness, 2, 1)
        grid.addWidget(lbl_t, 2, 2)

        # Size
        grid.addWidget(QLabel("Size"), 3, 0)
        self.sld_size, lbl_s = self._slider(2, 50, self.settings["size"])
        self.sld_size.valueChanged.connect(lambda v: (lbl_s.setText(str(v)), self._on_change()))
        grid.addWidget(self.sld_size, 3, 1)
        grid.addWidget(lbl_s, 3, 2)

        # Opacity
        grid.addWidget(QLabel("Opacity"), 4, 0)
        self.sld_opacity, lbl_o = self._slider(0, 100, int(self.settings["opacity"] * 100))
        self.sld_opacity.valueChanged.connect(lambda v: (lbl_o.setText(f"{v}%"), self._on_change()))
        grid.addWidget(self.sld_opacity, 4, 1)
        grid.addWidget(lbl_o, 4, 2)

        root.addWidget(style_group)

        # ── Shotgun spread indicator ───────────────────────────────────
        shotgun_group = QGroupBox("Shotgun spread indicator")
        sg = QGridLayout(shotgun_group)

        self.chk_shotgun = QCheckBox("Enable outer crosshair")
        self.chk_shotgun.setChecked(False)
        self.chk_shotgun.toggled.connect(self._on_change)
        sg.addWidget(self.chk_shotgun, 0, 0, 1, 3)

        sg.addWidget(QLabel("Color"), 1, 0)
        self.btn_shotgun_color = QPushButton()
        self.btn_shotgun_color.setFixedSize(32, 24)
        self.btn_shotgun_color.clicked.connect(
            lambda: self._pick_color("shotgun_color", self.btn_shotgun_color))
        sg.addWidget(self.btn_shotgun_color, 1, 1)

        sg.addWidget(QLabel("Size"), 2, 0)
        self.sld_sg_size, lbl_ss = self._slider(10, 100, self.settings["shotgun_size"])
        self.sld_sg_size.valueChanged.connect(lambda v: (lbl_ss.setText(str(v)), self._on_change()))
        sg.addWidget(self.sld_sg_size, 2, 1)
        sg.addWidget(lbl_ss, 2, 2)

        sg.addWidget(QLabel("Thickness"), 3, 0)
        self.sld_sg_thick, lbl_st = self._slider(1, 8, self.settings["shotgun_thickness"])
        self.sld_sg_thick.valueChanged.connect(lambda v: (lbl_st.setText(str(v)), self._on_change()))
        sg.addWidget(self.sld_sg_thick, 3, 1)
        sg.addWidget(lbl_st, 3, 2)

        root.addWidget(shotgun_group)

        # ── Presets ────────────────────────────────────────────────────
        preset_group = QGroupBox("Presets")
        pl = QHBoxLayout(preset_group)

        self.cmb_presets = QComboBox()
        self.cmb_presets.addItem("— select preset —")
        for name in self.presets:
            self.cmb_presets.addItem(name)
        pl.addWidget(self.cmb_presets, stretch=2)

        btn_load = QPushButton("Load")
        btn_load.clicked.connect(self._load_preset)
        pl.addWidget(btn_load)

        btn_save = QPushButton("Save as…")
        btn_save.clicked.connect(self._save_preset)
        pl.addWidget(btn_save)

        btn_reset = QPushButton("Reset")
        btn_reset.clicked.connect(self._reset)
        pl.addWidget(btn_reset)

        root.addWidget(preset_group)

        # Initial color swatches
        self._refresh_color_btn(self.btn_color, self.settings["color"])
        self._refresh_color_btn(self.btn_shotgun_color, self.settings["shotgun_color"])

    # ------------------------------------------------------------------ #
    #  System Tray                                                         #
    # ------------------------------------------------------------------ #

    def _setup_tray(self):
        """Minimize to system tray instead of closing."""
        px = QPixmap(16, 16)
        px.fill(QColor("#7F77DD"))
        icon = QIcon(px)

        self.tray = QSystemTrayIcon(icon, self)
        self.tray.setToolTip("Crosshair Overlay")

        menu = QMenu()
        act_toggle = QAction("Toggle overlay", self)
        act_toggle.triggered.connect(self._toggle_overlay)
        menu.addAction(act_toggle)

        act_show = QAction("Open settings", self)
        act_show.triggered.connect(self.show)
        menu.addAction(act_show)

        menu.addSeparator()
        act_quit = QAction("Quit", self)
        act_quit.triggered.connect(self._quit)
        menu.addAction(act_quit)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda r: self.show()
            if r == QSystemTrayIcon.ActivationReason.DoubleClick else None)
        self.tray.show()

    def closeEvent(self, event):
        """Hide to tray instead of quitting."""
        event.ignore()
        self.hide()
        self.tray.showMessage(
            "Crosshair Overlay",
            "Running in system tray. Double-click to reopen.",
            QSystemTrayIcon.MessageIcon.Information, 2000
        )

    # ------------------------------------------------------------------ #
    #  Helpers                                                             #
    # ------------------------------------------------------------------ #

    def _slider(self, min_val, max_val, value):
        sld = QSlider(Qt.Orientation.Horizontal)
        sld.setRange(min_val, max_val)
        sld.setValue(value)
        lbl = QLabel(str(value))
        lbl.setFixedWidth(36)
        lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return sld, lbl

    def _pick_color(self, key, button):
        initial = QColor(self.settings[key])
        color = QColorDialog.getColor(initial, self, "Pick color",
                                      QColorDialog.ColorDialogOption.ShowAlphaChannel)
        if color.isValid():
            self.settings[key] = color.name()
            self._refresh_color_btn(button, color.name())
            if key == "color":
                self.lbl_color_hex.setText(color.name())
            self._push_settings()

    def _refresh_color_btn(self, button, hex_color):
        button.setIcon(QIcon(_color_swatch(hex_color)))
        button.setIconSize(button.size())

    def _on_hex_edit(self):
        text = self.lbl_color_hex.text().strip()
        if QColor(text).isValid():
            self.settings["color"] = text
            self._refresh_color_btn(self.btn_color, text)
            self._push_settings()

    def _on_change(self):
        self._push_settings()

    def _push_settings(self):
        """Collect all widget values → send to overlay → update preview."""
        s = self.settings
        s["enabled"] = self.chk_enabled.isChecked()
        s["shape"] = self.cmb_shape.currentText()
        s["thickness"] = self.sld_thickness.value()
        s["size"] = self.sld_size.value()
        s["opacity"] = self.sld_opacity.value() / 100.0
        s["shotgun_enabled"] = self.chk_shotgun.isChecked()
        s["shotgun_size"] = self.sld_sg_size.value()
        s["shotgun_thickness"] = self.sld_sg_thick.value()
        self.overlay.apply_settings(s)
        self.preview.apply_settings(s)

    def _toggle_overlay(self):
        self.settings["enabled"] = not self.settings["enabled"]
        self.chk_enabled.setChecked(self.settings["enabled"])
        self._push_settings()

    def _quit(self):
        self.tray.hide()
        import sys; sys.exit(0)

    # ------------------------------------------------------------------ #
    #  Presets                                                             #
    # ------------------------------------------------------------------ #

    def _load_presets(self):
        if os.path.exists(PRESETS_FILE):
            try:
                with open(PRESETS_FILE) as f:
                    self.presets = json.load(f)
            except Exception:
                self.presets = {}
        else:
            self.presets = {}

    def _save_presets_file(self):
        with open(PRESETS_FILE, "w") as f:
            json.dump(self.presets, f, indent=2)

    def _save_preset(self):
        name, ok = QInputDialog.getText(self, "Save preset", "Preset name:")
        if ok and name.strip():
            self.presets[name.strip()] = dict(self.settings)
            self._save_presets_file()
            if self.cmb_presets.findText(name.strip()) == -1:
                self.cmb_presets.addItem(name.strip())
            QMessageBox.information(self, "Saved", f'Preset "{name.strip()}" saved.')

    def _load_preset(self):
        name = self.cmb_presets.currentText()
        if name in self.presets:
            self.settings = dict(self.presets[name])
            self._apply_settings_to_widgets()
            self._push_settings()

    def _reset(self):
        self.settings = dict(DEFAULT_SETTINGS)
        self._apply_settings_to_widgets()
        self._push_settings()

    def _apply_settings_to_widgets(self):
        """Push self.settings back into all UI widgets."""
        s = self.settings
        self.chk_enabled.setChecked(s["enabled"])
        idx = self.cmb_shape.findText(s["shape"])
        if idx >= 0:
            self.cmb_shape.setCurrentIndex(idx)
        self.lbl_color_hex.setText(s["color"])
        self._refresh_color_btn(self.btn_color, s["color"])
        self.sld_thickness.setValue(s["thickness"])
        self.sld_size.setValue(s["size"])
        self.sld_opacity.setValue(int(s["opacity"] * 100))
        self.chk_shotgun.setChecked(s["shotgun_enabled"])
        self._refresh_color_btn(self.btn_shotgun_color, s["shotgun_color"])
        self.sld_sg_size.setValue(s["shotgun_size"])
        self.sld_sg_thick.setValue(s["shotgun_thickness"])


# ------------------------------------------------------------------ #
#  Inline preview widget                                               #
# ------------------------------------------------------------------ #

class CrosshairPreview(QWidget):
    """Small dark canvas that mirrors what the overlay will look like."""

    def __init__(self):
        super().__init__()
        self.settings = dict(DEFAULT_SETTINGS)

    def apply_settings(self, settings):
        self.settings = dict(settings)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Dark game-like background
        painter.fillRect(self.rect(), QColor("#1a1a2e"))

        if not self.settings["enabled"]:
            painter.setPen(QColor("#555"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Overlay disabled")
            painter.end()
            return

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

        if self.settings["shotgun_enabled"]:
            sc = QColor(self.settings["shotgun_color"])
            sc.setAlphaF(self.settings["opacity"] * 0.7)
            sp = QPen(sc, self.settings["shotgun_thickness"])
            painter.setPen(sp)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            r = self.settings["shotgun_size"]
            painter.drawEllipse(cx - r, cy - r, r * 2, r * 2)
            painter.setPen(pen)
            painter.setBrush(color)

        if shape == "cross":
            gap = max(2, th * 2)
            painter.drawLine(cx - sz, cy, cx - gap, cy)
            painter.drawLine(cx + gap, cy, cx + sz, cy)
            painter.drawLine(cx, cy - sz, cx, cy - gap)
            painter.drawLine(cx, cy + gap, cx, cy + sz)
        elif shape == "dot":
            dot_r = max(2, th + 1)
            painter.drawEllipse(cx - dot_r, cy - dot_r, dot_r * 2, dot_r * 2)
        elif shape == "circle":
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(cx - sz, cy - sz, sz * 2, sz * 2)
        elif shape == "cross+dot":
            gap = max(2, th * 2)
            painter.drawLine(cx - sz, cy, cx - gap, cy)
            painter.drawLine(cx + gap, cy, cx + sz, cy)
            painter.drawLine(cx, cy - sz, cx, cy - gap)
            painter.drawLine(cx, cy + gap, cx, cy + sz)
            dot_r = max(2, th + 1)
            painter.setBrush(color)
            painter.drawEllipse(cx - dot_r, cy - dot_r, dot_r * 2, dot_r * 2)

        painter.end()
