"""
Heart Rate HUD Plugin - Entry Point

Features:
- Connect to heart rate devices via BLE (wristband/chest strap, etc.)
- Floating always-on-top window displaying heart rate and stress index
- Customizable display style (size/font/color/border, etc.)
"""
import sys
import os


def hide_console_window():
    """
    Hide the command-line console window on Windows.
    If the program is launched by python.exe (with a console), hide it immediately;
    if launched by pythonw.exe (no console), this function has no side effects.
    Must be called as early as possible, before any GUI creation, to minimize window flicker.
    """
    if not sys.platform.startswith("win"):
        return
    try:
        import ctypes
        # kernel32.GetConsoleWindow() returns the console window handle associated with
        # the current process, or 0 if there is no console
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd:
            # SW_HIDE = 0
            ctypes.windll.user32.ShowWindow(hwnd, 0)
    except Exception:
        # Failure to hide should not affect program startup
        pass


def ensure_qt_env():
    """Work around common Qt scaling issues on Windows"""
    if sys.platform.startswith("win"):
        # Force high-DPI scaling
        try:
            os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
            os.environ.setdefault("QT_AUTO_SCREEN_SCALE_FACTOR", "1")
        except Exception:
            pass


def main():
    hide_console_window()
    ensure_qt_env()

    from PySide6.QtWidgets import QApplication, QMessageBox
    from PySide6.QtCore import Qt

    app = QApplication(sys.argv)
    app.setApplicationName("Heart Rate HUD")
    app.setOrganizationName("HeartRateHUD")
    app.setQuitOnLastWindowClosed(False)  # Closing the main window does not quit; keep the tray alive

    from config_manager import ConfigManager
    from ble_manager import BLEManager
    from stress_calculator import StressCalculator
    from hud_window import HUDWindow
    from main_window import DeviceControlWindow, make_app_icon

    app.setWindowIcon(make_app_icon(64))

    # Initialize each module
    config = ConfigManager()
    ble = BLEManager()
    stress = StressCalculator()
    hud = HUDWindow(config)
    main_win = DeviceControlWindow(config, ble, stress, hud)

    # Show the overlay and the main window
    hud.show()
    main_win.show()

    # Safe exit: capture unhandled exceptions
    def excepthook(exc_type, exc_value, exc_tb):
        import traceback
        tb_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "debug.log"), "a", encoding="utf-8") as f:
                f.write("\n==== UNHANDLED EXCEPTION ====\n")
                f.write(tb_text)
        except Exception:
            pass
        try:
            ble.cleanup()
        except Exception:
            pass
        QMessageBox.critical(None, "Application Error", f"An unexpected error occurred:\n{tb_text[-500:]}")

    sys.excepthook = excepthook

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
