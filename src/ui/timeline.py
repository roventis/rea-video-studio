"""Zoomable, clickable shot timeline coloured by production type."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter, QWheelEvent
from PySide6.QtWidgets import QWidget

from core.models import Shot
from theme.tokens import tokens


class TimelineWidget(QWidget):
    shot_selected = Signal(int)  # shot index (1-based)

    def __init__(self, theme: str = "dark", parent=None):
        super().__init__(parent)
        self.shots: list[Shot] = []
        self.duration = 0.0
        self.selected = -1
        self.zoom = 1.0
        self.offset = 0.0  # seconds at left edge
        self.theme = theme
        self.setMinimumHeight(56)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName("Shot timeline, coloured by production type")

    def set_shots(self, shots: list[Shot], duration: float) -> None:
        self.shots, self.duration = shots, max(duration, 0.01)
        self.selected, self.zoom, self.offset = -1, 1.0, 0.0
        self.update()

    def select(self, index: int) -> None:
        self.selected = index
        self.update()

    def _x(self, t: float) -> float:
        span = self.duration / self.zoom
        return (t - self.offset) / span * self.width()

    def _t(self, x: float) -> float:
        span = self.duration / self.zoom
        return self.offset + x / max(self.width(), 1) * span

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt name)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = tokens(self.theme)
        painter.fillRect(self.rect(), QColor(t["surface"]))
        for shot in self.shots:
            x0, x1 = self._x(shot.start), self._x(shot.end)
            if x1 < 0 or x0 > self.width():
                continue
            colour = QColor(t[shot.bucket])
            if shot.index == self.selected:
                colour = colour.lighter(135)
            painter.setBrush(colour)
            painter.setPen(QColor(t["bg"]))
            painter.drawRoundedRect(int(x0) + 1, 10, max(2, int(x1 - x0) - 2), 30, 4, 4)
            if x1 - x0 > 34:
                painter.setPen(QColor("#ffffff"))
                painter.drawText(int(x0) + 5, 30, str(shot.index))
        painter.setPen(QColor(t["muted"]))
        painter.drawText(4, self.height() - 4,
                         f"{self.offset:.0f}s – {self.offset + self.duration / self.zoom:.0f}s"
                         "   (scroll to zoom, click a shot)")

    def mousePressEvent(self, event) -> None:  # noqa: N802
        t = self._t(event.position().x())
        for shot in self.shots:
            if shot.start <= t < shot.end:
                self.selected = shot.index
                self.shot_selected.emit(shot.index)
                self.update()
                return

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        centre = self._t(event.position().x())
        factor = 1.2 if event.angleDelta().y() > 0 else 1 / 1.2
        self.zoom = min(40.0, max(1.0, self.zoom * factor))
        span = self.duration / self.zoom
        self.offset = min(max(0.0, centre - span / 2), max(0.0, self.duration - span))
        self.update()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if not self.shots:
            return super().keyPressEvent(event)
        idx = self.selected if self.selected > 0 else 1
        if event.key() == Qt.Key.Key_Right:
            idx = min(len(self.shots), idx + 1)
        elif event.key() == Qt.Key.Key_Left:
            idx = max(1, idx - 1)
        else:
            return super().keyPressEvent(event)
        self.selected = idx
        self.shot_selected.emit(idx)
        self.update()
