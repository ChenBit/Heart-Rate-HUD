import re
from typing import Dict, Optional, Tuple

from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import (
    QColor, QFont, QFontDatabase, QIcon, QPainter, QPixmap, QBrush, QPen, QPainterPath, QPalette
)
from PySide6.QtWidgets import (
    QWidget, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QCheckBox,
    QSlider, QLineEdit, QComboBox, QPushButton, QGroupBox, QGridLayout,
    QColorDialog, QFrame, QMessageBox, QSizePolicy, QGraphicsDropShadowEffect
)

from config_manager import ConfigManager
from hud_window import parse_color, color_to_hex


SCALE_MIN = 50
SCALE_MAX = 500

# Overlay window dimension ranges (pixels)
WIN_WIDTH_MIN = 120
WIN_WIDTH_MAX = 3000
WIN_HEIGHT_MIN = 60
WIN_HEIGHT_MAX = 2000


def _color_to_hex_with_alpha(color: QColor) -> str:
    """Return #AARRGGBB format (or a shorter format without alpha if alpha=255)"""
    if color.alpha() == 255:
        return "#{:02X}{:02X}{:02X}".format(color.red(), color.green(), color.blue())
    return "#{:02X}{:02X}{:02X}{:02X}".format(color.alpha(), color.red(), color.green(), color.blue())


class ColorPickerButton(QPushButton):
    """Color picker button that displays the current color swatch"""

    color_changed = Signal(str)

    def __init__(self, initial_color: str = "#FFFFFF", support_alpha: bool = False, parent=None):
        super().__init__(parent)
        self._support_alpha = support_alpha
        self._color: QColor = parse_color(initial_color)
        self.setMinimumSize(40, 28)
        self.setMaximumSize(60, 32)
        self.clicked.connect(self._pick_color)
        self.setText(_color_to_hex_with_alpha(self._color).upper())
        self._update_icon()
        self.setStyleSheet("text-align:left; padding-left: 4px;")

    def _update_icon(self):
        size = 18
        pix = QPixmap(size, size)
        pix.fill(Qt.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.Antialiasing, True)
        rect = pix.rect().adjusted(1, 1, -1, -1)
        painter.setPen(QPen(QColor("#888"), 1))
        painter.setBrush(QBrush(self._color))
        painter.drawRoundedRect(rect, 3, 3)
        painter.end()
        self.setIcon(QIcon(pix))
        self.setIconSize(QSize(size, size))

    def _pick_color(self):
        options = QColorDialog.ColorDialogOptions()
        if self._support_alpha:
            options |= QColorDialog.ShowAlphaChannel
        dialog = QColorDialog(self._color, self)
        dialog.setWindowTitle("Select Color")
        dialog.setOptions(options)
        if dialog.exec() == QDialog.Accepted:
            new_color = dialog.currentColor()
            if not self._support_alpha:
                new_color.setAlpha(255)
            self.set_color(new_color)

    def color(self) -> QColor:
        return QColor(self._color)

    def set_color(self, color: QColor):
        self._color = QColor(color)
        self.setText(_color_to_hex_with_alpha(self._color).upper())
        self._update_icon()
        self.color_changed.emit(_color_to_hex_with_alpha(self._color))


class SettingsWindow(QDialog):
    """Settings window: includes 7 customization options + validation + Apply button"""

    config_applied = Signal(dict)

    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self._config = config
        self.setWindowTitle("Overlay Customization")
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.setMinimumWidth(520)

        self._build_ui()
        self._aspect_ratio = None  # Aspect ratio (width/height); None means unlocked
        self._load_from_config()
        self._connect_signals()
        self._validate_all()

    # ---------------------- UI construction ----------------------
    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 18, 18, 18)
        main_layout.setSpacing(14)

        # 1. Display content group
        display_box = QGroupBox("1. Display Content")
        display_layout = QHBoxLayout(display_box)
        display_layout.setSpacing(20)
        self.cb_hr = QCheckBox("Heart Rate")
        self.cb_stress = QCheckBox("Stress Index")
        self.cb_icon = QCheckBox("Heart Icon")
        display_layout.addWidget(self.cb_hr)
        display_layout.addWidget(self.cb_stress)
        display_layout.addWidget(self.cb_icon)
        display_layout.addStretch(1)
        main_layout.addWidget(display_box)

        # 2. Size scale group
        size_box = QGroupBox("2. Content Scale (Overall Zoom)")
        size_box_layout = QVBoxLayout(size_box)
        size_box_layout.setSpacing(6)
        size_layout = QHBoxLayout()
        size_layout.setSpacing(10)
        self.slider_scale = QSlider(Qt.Horizontal)
        self.slider_scale.setRange(SCALE_MIN, SCALE_MAX)
        self.slider_scale.setTickPosition(QSlider.TicksBelow)
        self.slider_scale.setTickInterval(50)
        self.edit_scale = QLineEdit()
        self.edit_scale.setFixedWidth(80)
        self.edit_scale.setMaxLength(6)
        self.edit_scale.setAlignment(Qt.AlignCenter)
        size_layout.addWidget(QLabel(f"{SCALE_MIN}%"))
        size_layout.addWidget(self.slider_scale, 1)
        size_layout.addWidget(QLabel(f"{SCALE_MAX}%"))
        size_layout.addWidget(self.edit_scale)
        size_box_layout.addLayout(size_layout)
        self.lbl_scale_error = QLabel("")
        self.lbl_scale_error.setStyleSheet("color: #d93025; font-size: 11px;")
        size_box_layout.addWidget(self.lbl_scale_error)
        main_layout.addWidget(size_box)

        # Overlay size (window dimensions px), independent of the content scale
        win_size_box = QGroupBox("Overlay Size (Window Dimensions px)")
        win_size_layout = QGridLayout(win_size_box)
        win_size_layout.setHorizontalSpacing(10)
        win_size_layout.setVerticalSpacing(8)

        win_size_layout.addWidget(QLabel("Width:"), 0, 0)
        self.edit_win_width = QLineEdit()
        self.edit_win_width.setFixedWidth(90)
        self.edit_win_width.setMaxLength(5)
        self.edit_win_width.setAlignment(Qt.AlignCenter)
        win_size_layout.addWidget(self.edit_win_width, 0, 1)
        win_size_layout.addWidget(QLabel("px"), 0, 2)

        win_size_layout.addWidget(QLabel("Height:"), 0, 3)
        self.edit_win_height = QLineEdit()
        self.edit_win_height.setFixedWidth(90)
        self.edit_win_height.setMaxLength(5)
        self.edit_win_height.setAlignment(Qt.AlignCenter)
        win_size_layout.addWidget(self.edit_win_height, 0, 4)
        win_size_layout.addWidget(QLabel("px"), 0, 5)

        self.cb_lock_aspect = QCheckBox("🔒 Lock Aspect Ratio")
        win_size_layout.addWidget(self.cb_lock_aspect, 1, 0, 1, 3)
        self.lbl_ratio = QLabel("Aspect ratio unlocked")
        self.lbl_ratio.setStyleSheet("color: #666; font-size: 11px;")
        win_size_layout.addWidget(self.lbl_ratio, 1, 3, 1, 3)

        self.lbl_win_size_error = QLabel("")
        self.lbl_win_size_error.setStyleSheet("color: #d93025; font-size: 11px;")
        win_size_layout.addWidget(self.lbl_win_size_error, 2, 0, 1, 6)

        main_layout.addWidget(win_size_box)

        # 3. Font group
        font_box = QGroupBox("3. Font Settings")
        font_layout = QGridLayout(font_box)
        font_layout.addWidget(QLabel("Font:"), 0, 0)
        self.combo_font = QComboBox()
        font_layout.addWidget(self.combo_font, 0, 1, 1, 3)
        font_layout.addWidget(QLabel("Font Size (px):"), 1, 0)
        self.edit_font_size = QLineEdit()
        self.edit_font_size.setFixedWidth(80)
        font_layout.addWidget(self.edit_font_size, 1, 1)
        self.cb_bold = QCheckBox("Bold")
        self.cb_italic = QCheckBox("Italic")
        self.cb_underline = QCheckBox("Underline")
        font_layout.addWidget(self.cb_bold, 1, 2)
        font_layout.addWidget(self.cb_italic, 1, 3)
        font_layout.addWidget(self.cb_underline, 2, 1)
        # Populate with system fonts
        fonts = sorted(set(QFontDatabase.families()))
        self.combo_font.addItems(fonts)
        main_layout.addWidget(font_box)

        # 4/5/6/7. Color & border group
        color_box = QGroupBox("4~7. Colors & Border")
        color_layout = QGridLayout(color_box)
        color_layout.setHorizontalSpacing(16)
        color_layout.setVerticalSpacing(12)

        color_layout.addWidget(QLabel("4. Text Color:"), 0, 0)
        self.btn_fg = ColorPickerButton("#FFFFFF", support_alpha=False)
        color_layout.addWidget(self.btn_fg, 0, 1)

        color_layout.addWidget(QLabel("5. Background Color:"), 0, 2)
        self.btn_bg = ColorPickerButton("#00000000", support_alpha=True)
        color_layout.addWidget(self.btn_bg, 0, 3)

        color_layout.addWidget(QLabel("6. Border Width (px):"), 1, 0)
        self.edit_border_width = QLineEdit()
        self.edit_border_width.setFixedWidth(80)
        color_layout.addWidget(self.edit_border_width, 1, 1)

        color_layout.addWidget(QLabel("7. Border Color:"), 1, 2)
        self.btn_border = ColorPickerButton("#b9b9b94a", support_alpha=True)
        color_layout.addWidget(self.btn_border, 1, 3)

        self.lbl_color_error = QLabel("")
        self.lbl_color_error.setStyleSheet("color: #d93025; font-size: 11px;")
        color_layout.addWidget(self.lbl_color_error, 2, 0, 1, 4)

        main_layout.addWidget(color_box)

        # Bottom: Apply/Cancel buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch(1)
        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setMinimumWidth(160)
        self.btn_apply.setMinimumHeight(36)
        self.btn_apply.setStyleSheet(
            "QPushButton { background: #1a73e8; color: white; border-radius: 6px; padding: 6px 16px; font-weight: bold; }"
            "QPushButton:hover:!disabled { background: #1557b0; }"
            "QPushButton:disabled { background: #c5c5c5; color: #888; }"
        )
        btn_layout.addWidget(self.btn_apply)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setMinimumHeight(36)
        btn_cancel.setStyleSheet(
            "QPushButton { background: #A8A8B5; color: white; border-radius: 6px; padding: 6px 16px; font-weight: bold; }"
            "QPushButton:hover:!disabled { background: #7D7F8A; }"
            "QPushButton:disabled { background: #c5c5c5; color: #888; }"
        )
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)
        main_layout.addLayout(btn_layout)

    def _connect_signals(self):
        # Scale slider & text box synchronization
        self.slider_scale.valueChanged.connect(self._on_slider_scale_changed)
        self.edit_scale.textChanged.connect(self._on_edit_scale_changed)
        # Color buttons: re-validate on change
        self.btn_fg.color_changed.connect(lambda _: self._validate_all())
        self.btn_bg.color_changed.connect(lambda _: self._validate_all())
        self.btn_border.color_changed.connect(lambda _: self._validate_all())
        # Text box validation
        self.edit_font_size.textChanged.connect(self._validate_all)
        self.edit_border_width.textChanged.connect(self._validate_all)
        # Overlay size: aspect ratio binding (textEdited only fires on manual edits, avoiding recursion when setting values programmatically)
        self.cb_lock_aspect.toggled.connect(self._on_lock_aspect_toggled)
        self.edit_win_width.textEdited.connect(self._on_win_width_edited)
        self.edit_win_height.textEdited.connect(self._on_win_height_edited)
        self.edit_win_width.textChanged.connect(lambda _: self._validate_all())
        self.edit_win_height.textChanged.connect(lambda _: self._validate_all())
        # Initialize the aspect ratio based on the loaded lock state
        if self.cb_lock_aspect.isChecked():
            self._capture_aspect_ratio()
        self._update_ratio_label()
        # Apply button
        self.btn_apply.clicked.connect(self._on_apply_clicked)

    # ---------------------- Load/Save ----------------------
    def _load_from_config(self):
        cfg = self._config.get_config()

        display = cfg["display"]
        self.cb_hr.setChecked(display.get("show_heart_rate", True))
        self.cb_stress.setChecked(display.get("show_stress_index", False))
        self.cb_icon.setChecked(display.get("show_heart_icon", False))

        self.slider_scale.setValue(cfg["scale"])
        self.edit_scale.setText(str(cfg["scale"]))

        ws = cfg.get("window_size", {})
        self.edit_win_width.setText(str(ws.get("width", 240)))
        self.edit_win_height.setText(str(ws.get("height", 90)))
        self.cb_lock_aspect.setChecked(bool(ws.get("lock_aspect_ratio", False)))

        font = cfg["font"]
        # Font: fall back to the default if the system does not have this font
        idx = self.combo_font.findText(font.get("family", "Microsoft Yahei UI"))
        if idx < 0:
            idx = self.combo_font.findText("Microsoft Yahei UI")
            if idx < 0 and self.combo_font.count() > 0:
                idx = 0
        self.combo_font.setCurrentIndex(max(0, idx))
        self.edit_font_size.setText(str(font.get("size", 16)))
        self.cb_bold.setChecked(font.get("bold", False))
        self.cb_italic.setChecked(font.get("italic", False))
        self.cb_underline.setChecked(font.get("underline", False))

        self.btn_fg.set_color(parse_color(cfg.get("foreground_color", "#FFFFFF")))
        self.btn_bg.set_color(parse_color(cfg.get("background_color", "#00000000")))
        self.edit_border_width.setText(str(cfg.get("border_width", 0)))
        self.btn_border.set_color(parse_color(cfg.get("border_color", "#b9b9b94a")))

    # ---------------------- Control synchronization ----------------------
    def _on_slider_scale_changed(self, value: int):
        self.edit_scale.blockSignals(True)
        self.edit_scale.setText(str(value))
        self.edit_scale.blockSignals(False)
        self._validate_all()

    def _on_edit_scale_changed(self, text: str):
        value, valid, msg = self._parse_int_in_range(text, SCALE_MIN, SCALE_MAX)
        if valid:
            self.slider_scale.blockSignals(True)
            self.slider_scale.setValue(value)
            self.slider_scale.blockSignals(False)
        self._validate_all()

    # ---------------------- Overlay size & aspect ratio binding ----------------------
    @staticmethod
    def _try_parse_pos_int(text: str):
        """Attempt to parse a positive integer; return None on failure"""
        s = text.strip()
        if re.fullmatch(r"\d+", s):
            return int(s)
        return None

    def _capture_aspect_ratio(self):
        """Capture the aspect ratio from the current width/height input boxes"""
        w = self._try_parse_pos_int(self.edit_win_width.text())
        h = self._try_parse_pos_int(self.edit_win_height.text())
        if w is not None and h is not None and w > 0 and h > 0:
            self._aspect_ratio = w / h
        else:
            self._aspect_ratio = 240 / 90  # default 8:3

    def _on_lock_aspect_toggled(self, checked: bool):
        """Lock/unlock the aspect ratio"""
        if checked:
            self._capture_aspect_ratio()
        else:
            self._aspect_ratio = None
        self._update_ratio_label()
        self._validate_all()

    def _on_win_width_edited(self, text: str):
        """When the user edits the width, sync the height if the aspect ratio is locked"""
        if self._aspect_ratio is not None and self._aspect_ratio > 0:
            v = self._try_parse_pos_int(text)
            if v is not None and v > 0:
                new_h = max(WIN_HEIGHT_MIN, round(v / self._aspect_ratio))
                self.edit_win_height.blockSignals(True)
                self.edit_win_height.setText(str(new_h))
                self.edit_win_height.blockSignals(False)
        self._validate_all()

    def _on_win_height_edited(self, text: str):
        """When the user edits the height, sync the width if the aspect ratio is locked"""
        if self._aspect_ratio is not None and self._aspect_ratio > 0:
            v = self._try_parse_pos_int(text)
            if v is not None and v > 0:
                new_w = max(WIN_WIDTH_MIN, round(v * self._aspect_ratio))
                self.edit_win_width.blockSignals(True)
                self.edit_win_width.setText(str(new_w))
                self.edit_win_width.blockSignals(False)
        self._validate_all()

    def _update_ratio_label(self):
        """Update the aspect ratio status label"""
        if self._aspect_ratio is not None and self._aspect_ratio > 0:
            self.lbl_ratio.setText(f"Locked ≈ {self._format_ratio(self._aspect_ratio)}")
            self.lbl_ratio.setStyleSheet("color: #1a73e8; font-size: 11px; font-weight: bold;")
        else:
            self.lbl_ratio.setText("Aspect ratio unlocked (width & height can be adjusted independently)")
            self.lbl_ratio.setStyleSheet("color: #666; font-size: 11px;")

    @staticmethod
    def _format_ratio(ratio: float) -> str:
        """Approximate a decimal aspect ratio as a readable integer ratio (e.g., 8:3, 16:9)"""
        for denom in range(1, 100):
            numer = round(ratio * denom)
            if numer > 0 and abs(numer / denom - ratio) < 0.01:
                return f"{numer}:{denom}"
        return f"{ratio:.2f}:1"

    # ---------------------- Validation ----------------------
    @staticmethod
    def _parse_int_in_range(text: str, lo: int, hi: int) -> Tuple[Optional[int], bool, str]:
        s = text.strip()
        if not s:
            return None, False, "Please enter an integer"
        if not re.fullmatch(r"[+-]?\d+", s):
            return None, False, "Must be an integer (no letters or decimals)"
        v = int(s)
        if v < lo or v > hi:
            return v, False, f"Value must be between {lo} and {hi}"
        return v, True, ""

    @staticmethod
    def _parse_nonneg_int(text: str) -> Tuple[Optional[int], bool, str]:
        s = text.strip()
        if not s:
            return None, False, "Please enter a non-negative integer"
        if not re.fullmatch(r"\d+", s):
            return None, False, "Must be an integer (no letters, negatives, or decimals)"
        return int(s), True, ""

    def _validate_all(self) -> bool:
        errors = []

        # Scale validation
        _, ok, msg = self._parse_int_in_range(self.edit_scale.text(), SCALE_MIN, SCALE_MAX)
        if not ok:
            errors.append(("scale", f"[Scale] {msg}"))
            self._set_widget_error_style(self.edit_scale, True)
            self._set_widget_error_style(self.slider_scale, True)
            self.lbl_scale_error.setText(msg)
        else:
            self._set_widget_error_style(self.edit_scale, False)
            self._set_widget_error_style(self.slider_scale, False)
            self.lbl_scale_error.setText("")

        # Font size
        _, ok, msg = self._parse_nonneg_int(self.edit_font_size.text())
        if not ok:
            errors.append(("font_size", f"[Font Size] {msg}"))
            self._set_widget_error_style(self.edit_font_size, True)
        elif int(self.edit_font_size.text().strip()) <= 0 or int(self.edit_font_size.text().strip()) > 200:
            errors.append(("font_size", "[Font Size] Recommended range 1~200"))
            self._set_widget_error_style(self.edit_font_size, True)
        else:
            self._set_widget_error_style(self.edit_font_size, False)

        # Border width
        _, ok, msg = self._parse_nonneg_int(self.edit_border_width.text())
        if not ok:
            errors.append(("border", f"[Border Width] {msg}"))
            self._set_widget_error_style(self.edit_border_width, True)
        elif int(self.edit_border_width.text().strip()) > 50:
            errors.append(("border", "[Border Width] Recommended range 0~50"))
            self._set_widget_error_style(self.edit_border_width, True)
        else:
            self._set_widget_error_style(self.edit_border_width, False)

        # Overlay width
        _, ok, msg = self._parse_int_in_range(self.edit_win_width.text(), WIN_WIDTH_MIN, WIN_WIDTH_MAX)
        if not ok:
            errors.append(("win_width", f"[Window Width] {msg}"))
            self._set_widget_error_style(self.edit_win_width, True)
        else:
            self._set_widget_error_style(self.edit_win_width, False)

        # Overlay height
        _, ok, msg = self._parse_int_in_range(self.edit_win_height.text(), WIN_HEIGHT_MIN, WIN_HEIGHT_MAX)
        if not ok:
            errors.append(("win_height", f"[Window Height] {msg}"))
            self._set_widget_error_style(self.edit_win_height, True)
        else:
            self._set_widget_error_style(self.edit_win_height, False)

        # Aggregate error messages
        self.lbl_color_error.setText("; ".join(e[1] for e in errors if e[0] not in ("win_width", "win_height")))
        win_errs = [e[1] for e in errors if e[0] in ("win_width", "win_height")]
        self.lbl_win_size_error.setText("; ".join(win_errs))

        # Apply button
        ok_total = len(errors) == 0
        self.btn_apply.setEnabled(ok_total)

        # Turn the window background red as a warning
        if not ok_total:
            self.setStyleSheet(
                "QDialog { background-color: #fff3f3; }"
                "QGroupBox { background-color: transparent; border: 1px solid #f4c7c7; border-radius: 6px; margin-top: 12px; padding: 10px; }"
                "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; color: #8a1a1a; }"
            )
        else:
            self.setStyleSheet(
                "QDialog { background-color: #ffffff; }"
                "QGroupBox { background-color: transparent; border: 1px solid #d0d0d0; border-radius: 6px; margin-top: 12px; padding: 10px; }"
                "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; color: #444; }"
            )

        return ok_total

    @staticmethod
    def _set_widget_error_style(widget, is_error: bool):
        if isinstance(widget, QLineEdit):
            if is_error:
                widget.setStyleSheet(
                    "QLineEdit { border: 2px solid #d93025; border-radius: 4px; padding: 2px 6px; background: #fff5f5; }"
                )
            else:
                widget.setStyleSheet(
                    "QLineEdit { border: 1px solid #bbb; border-radius: 4px; padding: 2px 6px; }"
                )
        elif isinstance(widget, QSlider):
            if is_error:
                widget.setStyleSheet(
                    "QSlider::groove:horizontal { border: 1px solid #d93025; height: 6px; background: #fff5f5; border-radius: 3px; }"
                    "QSlider::handle:horizontal { background: #d93025; border: 1px solid #b71c1c; width: 14px; margin: -6px 0; border-radius: 7px; }"
                )
            else:
                widget.setStyleSheet("")

    # ---------------------- Apply ----------------------
    def _collect_config(self) -> Dict:
        scale_val, _, _ = self._parse_int_in_range(self.edit_scale.text(), SCALE_MIN, SCALE_MAX)
        font_size_val, _, _ = self._parse_nonneg_int(self.edit_font_size.text())
        border_w_val, _, _ = self._parse_nonneg_int(self.edit_border_width.text())
        win_w_val, _, _ = self._parse_int_in_range(self.edit_win_width.text(), WIN_WIDTH_MIN, WIN_WIDTH_MAX)
        win_h_val, _, _ = self._parse_int_in_range(self.edit_win_height.text(), WIN_HEIGHT_MIN, WIN_HEIGHT_MAX)

        return {
            "display": {
                "show_heart_rate": self.cb_hr.isChecked(),
                "show_stress_index": self.cb_stress.isChecked(),
                "show_heart_icon": self.cb_icon.isChecked(),
            },
            "scale": int(scale_val) if scale_val is not None else 100,
            "window_size": {
                "width": int(win_w_val) if win_w_val is not None else 240,
                "height": int(win_h_val) if win_h_val is not None else 90,
                "lock_aspect_ratio": self.cb_lock_aspect.isChecked(),
            },
            "font": {
                "family": self.combo_font.currentText() or "Microsoft Yahei UI",
                "size": int(font_size_val) if font_size_val is not None else 16,
                "bold": self.cb_bold.isChecked(),
                "italic": self.cb_italic.isChecked(),
                "underline": self.cb_underline.isChecked(),
            },
            "foreground_color": _color_to_hex_with_alpha(self.btn_fg.color()),
            "background_color": _color_to_hex_with_alpha(self.btn_bg.color()),
            "border_width": int(border_w_val) if border_w_val is not None else 0,
            "border_color": _color_to_hex_with_alpha(self.btn_border.color()),
        }

    def _on_apply_clicked(self):
        if not self._validate_all():
            QMessageBox.warning(self, "Validation Failed", "Please fix the items highlighted in red first.")
            return
        new_cfg = self._collect_config()
        self._config.update_config(new_cfg)
        self.config_applied.emit(new_cfg)
        self.accept()
