"""
Heart Rate HUD - Console-free Launcher

Notes:
- .pyw files are interpreted by pythonw.exe on Windows, so no command-line window
  appears on startup.
- Double-click this file to launch the program silently; to view logs, check
  debug.log in the same directory.
- If dependencies are missing, the user is notified via a Windows message box.
"""
import sys
import os
import traceback


def _show_error_box(title: str, message: str):
    """Show an error via a Windows message box when there is no console"""
    try:
        import ctypes
        # MB_OK | MB_ICONERROR = 0x10
        ctypes.windll.user32.MessageBoxW(0, message, title, 0x10)
    except Exception:
        # Fallback: write to file
        try:
            log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "debug.log")
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"\n[{title}]\n{message}\n")
        except Exception:
            pass


def main():
    # Add this file's directory to the import search path so sibling modules can be found
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)

    try:
        import main as main_module
    except ImportError as e:
        _show_error_box(
            "Missing Dependencies",
            "Failed to start: missing required Python dependencies.\n\n"
            f"Error: {e}\n\n"
            "Please run the following command:\n"
            "    pip install -r requirements.txt\n\n"
            "Then double-click run.pyw to start.",
        )
        return 1
    except Exception:
        _show_error_box("Startup Error", traceback.format_exc())
        return 1

    try:
        return main_module.main()
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 0
    except Exception:
        _show_error_box("Runtime Error", traceback.format_exc())
        return 1


if __name__ == "__main__":
    sys.exit(main())
