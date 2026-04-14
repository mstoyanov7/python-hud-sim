from __future__ import annotations

import sys
import traceback


def show_dependency_error(message: str) -> None:
    print(message, file=sys.stderr)


def main() -> int:
    try:
        from PyQt5.QtWidgets import QApplication, QMessageBox

        from app_window import AppWindow
    except ImportError as exc:
        show_dependency_error(
            "Missing dependency while starting the HUD demo.\n"
            f"Import error: {exc}\n"
            "Create a virtual environment and run: python -m pip install -r requirements.txt"
        )
        return 1

    app = QApplication(sys.argv)
    app.setApplicationName("HUD Gesture Demo")

    try:
        window = AppWindow()
        window.show()
        return app.exec_()
    except Exception as exc:  # pragma: no cover
        QMessageBox.critical(
            None,
            "HUD Demo Error",
            "The application failed to start.\n\n"
            f"{exc}\n\n"
            "See the console output for the full traceback.",
        )
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
