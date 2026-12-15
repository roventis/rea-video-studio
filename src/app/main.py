"""Entry point: python -m app.main  (run from src/, or via the packaged exe)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QSplashScreen

from ui.main_window import ASSETS, MainWindow


def selftest() -> int:
    """`rea-video-studio.exe --selftest`: build the main window, exit 0.

    Used by CI on the packaged exe to prove it starts and imports cleanly.
    """
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show_page(0)
    window.close()
    app.processEvents()
    # --windowed builds have no console: sys.stdout may be None. Write the
    # result next to the exe as well so CI can verify it either way.
    try:
        print("selftest ok", flush=True)
    except Exception:
        pass
    try:
        Path(sys.executable).with_name("selftest-ok.txt").write_text(
            "selftest ok\n", encoding="utf-8")
    except OSError:
        pass
    return 0


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    app = QApplication(sys.argv)
    app.setApplicationName("rea-video Studio")
    app.setOrganizationName("rea-video Studio")
    splash = None
    pix = QPixmap(str(ASSETS / "splash.png"))
    if not pix.isNull():
        splash = QSplashScreen(pix.scaledToWidth(256))
        splash.show()
        app.processEvents()
    window = MainWindow()
    icon = ASSETS / "app.ico"
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    window.show()
    if splash:
        splash.finish(window)
    window.show_wizard()  # first run only; no-op afterwards
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
