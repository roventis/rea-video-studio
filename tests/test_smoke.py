import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6")


def test_main_window_smoke(qt_app=None):
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from ui.main_window import MainWindow
    window = MainWindow()
    assert window.windowTitle() == "rea-video Studio"
    for page in (0, 1, 2, 4, 3):
        window.show_page(page)
        assert window.pages.currentIndex() == page
    window.close()
    app.processEvents()


def test_no_webengine_imports():
    import pathlib
    src = pathlib.Path(__file__).resolve().parent.parent / "src"
    for path in src.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "QtWebEngine" not in text, path
        assert "WebView2" not in text or "no WebView2" in text or \
            "contains no WebView2" in text, path
