"""Reusable widgets: step indicator, drop zone, colour swatch and the map view."""

from __future__ import annotations

from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QFileDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ..i18n import tr
from ..reader import SUPPORTED_SUFFIXES
from ..render import BASE_DPI, FIG_H, FIG_W, RenderedMap


def card() -> tuple[QFrame, QVBoxLayout]:
    f = QFrame()
    f.setObjectName("card")
    lay = QVBoxLayout(f)
    lay.setContentsMargins(20, 16, 20, 16)
    lay.setSpacing(8)
    return f, lay


def label(text: str, name: str | None = None, wrap: bool = False) -> QLabel:
    lab = QLabel(text)
    if name:
        lab.setObjectName(name)
    lab.setWordWrap(wrap)
    return lab


class Stepper(QWidget):
    """The three steps at the top. Steps already reached can be clicked to go back or forward."""

    step_clicked = Signal(int)

    def __init__(self, lang: str):
        super().__init__()
        self.labels: list[QPushButton] = []
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        for i, key in enumerate(["step.file", "step.check", "step.map"]):
            lab = QPushButton(f"{i + 1}  {tr(key, lang)}".replace("&", "&&"))  # "&" is a shortcut marker in Qt
            lab.setObjectName("step")
            lab.clicked.connect(lambda _=False, i=i: self.step_clicked.emit(i))
            self.labels.append(lab)
            lay.addWidget(lab)
            if i < 2:
                arrow = QLabel("›")
                arrow.setStyleSheet("color:#9AA1AB; font-size:22px;")
                lay.addWidget(arrow)
        lay.addStretch()
        self.set_active(0)

    def set_active(self, idx: int, reachable: int | None = None) -> None:
        reachable = idx if reachable is None else reachable
        for i, lab in enumerate(self.labels):
            lab.setEnabled(i <= reachable and i != idx)
            if i == idx:
                bg, fg = "#0B5CB5", "white"
            elif i < idx:
                bg, fg = "#D6E6F8", "#0B5CB5"
            else:
                bg, fg = "#E6E8EB", "#6B7280"
            lab.setStyleSheet(f"QPushButton#step {{ background:{bg}; color:{fg}; border:none; border-radius:16px;"
                              f"padding:8px 18px; font-weight:700; font-size:15px; }}"
                              f"QPushButton#step:hover {{ background:{'#C3D9F3' if i < idx else bg}; }}")


class DropZone(QFrame):
    """Large target for drag & drop; clicking it opens a file chooser."""

    file_dropped = Signal(str)

    def __init__(self, lang: str, start_dir: str = ""):
        super().__init__()
        self.lang = lang
        self.start_dir = start_dir
        self.setObjectName("drop")
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.setSpacing(14)
        icon = QLabel("📄")
        icon.setStyleSheet("font-size:72px;")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(icon)
        title = label(tr("file.drop", lang))
        title.setStyleSheet("font-size:30px; font-weight:800;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(title)
        orl = label(tr("file.or", lang), "muted")
        orl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(orl)
        self.button = QPushButton(tr("file.choose", lang))
        self.button.setObjectName("primary")
        self.button.setFixedWidth(280)
        self.button.clicked.connect(self.browse)
        lay.addWidget(self.button, alignment=Qt.AlignmentFlag.AlignCenter)
        types = label(tr("file.types", lang), "muted")
        types.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(types)

    def browse(self) -> None:
        pattern = " ".join(f"*{s}" for s in sorted(SUPPORTED_SUFFIXES))
        path, _ = QFileDialog.getOpenFileName(self, tr("file.choose", self.lang), self.start_dir,
                                              f"{tr('file.filter', self.lang)} ({pattern})")
        if path:
            self.file_dropped.emit(path)

    def mousePressEvent(self, event) -> None:  # noqa: N802 - Qt API
        if event.button() == Qt.MouseButton.LeftButton:
            self.browse()

    def _set_hover(self, on: bool) -> None:
        self.setProperty("hover", "true" if on else "false")
        self.style().unpolish(self)
        self.style().polish(self)

    def dragEnterEvent(self, event) -> None:  # noqa: N802
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self._set_hover(True)

    def dragLeaveEvent(self, event) -> None:  # noqa: N802
        self._set_hover(False)

    def dropEvent(self, event) -> None:  # noqa: N802
        self._set_hover(False)
        urls = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        if urls:
            event.acceptProposedAction()
            self.file_dropped.emit(urls[0])


class Swatch(QPushButton):
    def __init__(self, color: str, size=(34, 26)):
        super().__init__()
        self.setObjectName("swatch")
        self.setFixedSize(*size)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_color(color)

    def set_color(self, color: str) -> None:
        self.color = color
        self.setStyleSheet(f"QPushButton#swatch {{ background:{color}; }}")


def is_supported(path: str) -> bool:
    return Path(path).suffix.lower() in SUPPORTED_SUFFIXES


class MapView(QWidget):
    """Shows a rendered map and turns clicks into area / text / legend events."""

    area_clicked = Signal(str, QPoint)
    text_moved = Signal(int, float, float)
    text_activated = Signal(int)
    legend_clicked = Signal(str, QPoint)
    area_hovered = Signal(str, QPoint)  # "" when the mouse leaves the areas

    def __init__(self):
        super().__init__()
        self.setMinimumSize(480, 320)
        self.setMouseTracking(True)
        self._rendered: RenderedMap | None = None
        self._pix: QPixmap | None = None
        self._rect = QRectF()
        self._px = (1, 1)
        self._renderer = None
        self._drag: dict | None = None
        self._hovered = ""
        self._timer = QTimer(self, singleShot=True, interval=120)
        self._timer.timeout.connect(self._redraw)

    def set_rendered(self, rendered: RenderedMap) -> None:
        self._rendered = rendered
        self._redraw()

    # ---------------------------------------------------------------- drawing
    def _redraw(self) -> None:
        if not self._rendered or self.width() < 10:
            return
        dpr = self.devicePixelRatioF()
        w, h = self.width(), self.height()
        scale = min(w / (FIG_W * BASE_DPI), h / (FIG_H * BASE_DPI))
        fig = self._rendered.figure
        fig.set_dpi(BASE_DPI * scale * dpr)
        canvas = FigureCanvasAgg(fig)
        canvas.draw()
        self._renderer = canvas.get_renderer()
        buf = canvas.buffer_rgba()
        pw, ph = canvas.get_width_height()
        img = QImage(bytes(buf), pw, ph, QImage.Format.Format_RGBA8888).copy()
        self._pix = QPixmap.fromImage(img)
        self._pix.setDevicePixelRatio(dpr)
        self._px = (pw, ph)
        lw, lh = pw / dpr, ph / dpr
        self._rect = QRectF((w - lw) / 2, (h - lh) / 2, lw, lh)
        self.update()

    def resizeEvent(self, event) -> None:  # noqa: N802
        self._timer.start()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("white"))
        if self._pix:
            p.drawPixmap(self._rect.topLeft(), self._pix)
        if self._drag and self._drag.get("moved"):
            p.setPen(QColor("#0B5CB5"))
            f = QFont(self.font())
            f.setBold(True)
            f.setPointSizeF(max(9.0, self._drag["size"] * self._rect.width() / (FIG_W * BASE_DPI) * 1.3))
            p.setFont(f)
            pos = self._drag["pos"]
            p.drawText(QRectF(pos.x() - 300, pos.y() - 40, 600, 80), Qt.AlignmentFlag.AlignCenter,
                       self._drag["text"])
        p.end()

    # ---------------------------------------------------------------- hit testing
    def _display(self, pos: QPointF) -> tuple[float, float] | None:
        if not self._rect.contains(pos):
            return None
        dpr = self.devicePixelRatioF()
        x = (pos.x() - self._rect.left()) * dpr
        y = self._px[1] - (pos.y() - self._rect.top()) * dpr
        return x, y

    def text_at(self, pos: QPointF) -> int | None:
        d = self._display(pos)
        if d is None or not self._rendered or self._renderer is None:
            return None
        for i, art in enumerate(self._rendered.text_artists):
            if art.get_window_extent(self._renderer).expanded(1.1, 1.3).contains(*d):
                return i
        return None

    def legend_at(self, pos: QPointF) -> str | None:
        d = self._display(pos)
        if d is None or not self._rendered or self._renderer is None:
            return None
        for kam, arts in self._rendered.legend_artists.items():
            for art in arts:
                if art.get_window_extent(self._renderer).contains(*d):
                    return kam
        return None

    def area_at(self, pos: QPointF) -> str | None:
        d = self._display(pos)
        if d is None or not self._rendered:
            return None
        hits = [k for k, p in self._rendered.patches.items() if p.contains_point(d)]
        # The inset and small Budapest districts sit on top of bigger areas: prefer them.
        inset = [h for h in hits if h.endswith("#inset")]
        if inset:
            return inset[0].split("#")[0]
        bp = [h for h in hits if h.startswith("bp:")]
        return (bp or hits or [None])[0]

    def figure_fraction(self, pos: QPointF) -> tuple[float, float]:
        d = self._display(pos) or (0.0, 0.0)
        return d[0] / self._px[0], d[1] / self._px[1]

    # ---------------------------------------------------------------- mouse
    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        pos = event.position()
        if self._drag:
            if (pos - self._drag["start"]).manhattanLength() > 4:
                self._drag["moved"] = True
            self._drag["pos"] = pos
            self.update()
            return
        area = ""
        if self.text_at(pos) is not None:
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        elif self.legend_at(pos):
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        elif area := (self.area_at(pos) or ""):
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self.unsetCursor()
        if area != self._hovered:
            self._hovered = area
            self.area_hovered.emit(area, event.globalPosition().toPoint())

    def leaveEvent(self, event) -> None:  # noqa: N802
        if self._hovered:
            self._hovered = ""
            self.area_hovered.emit("", QPoint())

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        pos = event.position()
        idx = self.text_at(pos)
        if idx is not None and self._rendered:
            art = self._rendered.text_artists[idx]
            self._drag = {"index": idx, "start": pos, "pos": pos, "moved": False,
                          "text": art.get_text(), "size": art.get_fontsize()}
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        pos = event.position()
        gpos = event.globalPosition().toPoint()
        if self._drag:
            drag, self._drag = self._drag, None
            self.unsetCursor()
            if drag["moved"]:
                fx, fy = self.figure_fraction(pos)
                self.text_moved.emit(drag["index"], min(max(fx, 0.02), 0.98), min(max(fy, 0.02), 0.98))
            self.update()
            return
        kam = self.legend_at(pos)
        if kam:
            self.legend_clicked.emit(kam, gpos)
            return
        area = self.area_at(pos)
        if area:
            self.area_clicked.emit(area, gpos)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        idx = self.text_at(event.position())
        if idx is not None:
            self._drag = None
            self.text_activated.emit(idx)
