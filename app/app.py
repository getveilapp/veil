"""Veil desktop app: background screenshot guard (PySide6).

    python app.py                # run in the system tray / menu bar
    python app.py image.png      # open one image in the editor
    python app.py --scan a.png   # print findings as JSON, no window (exit 0 clean, 1 found, 2 error)
    python app.py --onboarding   # tray app + open the welcome tour (also: --settings, --popover)

Screenshot shortcut -> clipboard image -> analyze in a QThread -> editor opens
only if something is flagged. Unredacted images stay in RAM; only the redacted
result is written to disk and put back on the clipboard.
"""
import hashlib
import json
import os
import queue
import signal
import sys
import time
from collections import deque
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageGrab
from PySide6.QtCore import (QEasingCurve, QPoint, QPointF, QPropertyAnimation, QRect, QRectF, QSizeF, Qt, QThread, QTimer, QUrl,
                            QVariantAnimation, Signal)
from PySide6.QtGui import (QAction, QColor, QCursor, QFont, QFontDatabase, QFontMetricsF, QIcon, QImage, QPainter,
                           QPainterPath, QPen, QPixmap)
from PySide6.QtWidgets import (QApplication, QFrame, QGraphicsItem, QGraphicsRectItem, QGraphicsScene,
                               QGraphicsView, QHBoxLayout, QLabel, QMenu, QPushButton, QSystemTrayIcon,
                               QVBoxLayout, QWidget)

import kinds
import pipeline
from redact import redact
import shortcuts as sc
from version import __version__

HERE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))  # PyInstaller unpacks data to _MEIPASS
SAVE_DIR = Path.home() / "Pictures" / "Veil"
ARM_SECONDS = 120  # how long after the shortcut we keep waiting for the image
POLL_MS = 300
CLEAN_MS = 5000  # how long "No sensitive information found" stays up
NEXT_AFTER_MS = 5000  # the walkthrough's Next button appears after this, if the step isn't done yet
MIN_BOX = 5  # px; smaller drags are treated as stray clicks
PNG_SMALL = [cv2.IMWRITE_PNG_COMPRESSION, 6, cv2.IMWRITE_PNG_FILTER, cv2.IMWRITE_PNG_ALL_FILTERS]
MODES = ("none", "blur", "black")
MODE_NAMES = {"none": "Visible", "blur": "Blur", "black": "Blackout"}
# Veil's brand palette (brand/BRAND.md), dark theme.
COLORS = {"sensitive": "#ff6b6b", "potentially_sensitive": "#ffb454", "manual": "#e4e4e7"}
PANEL, ACCENT, INK = "#202129", "#5359bb", "#eceaf7"  # brand: logo and tray icon
SURFACE, TEXT, MUTED = "#1c1c1f", "#f4f4f5", "#a1a1aa"  # editor and status pill: neutral greys, no accent
STYLE = """
* { font-family: "Geist"; }
QLabel { color: #f4f4f5; background: transparent; }
QLabel#title { font-size: 17px; font-weight: 500; }
QLabel#sub, QLabel#hint { color: #a1a1aa; font-size: 12px; }
QLabel#warning { color: #ffb4a9; font-size: 12px; }
QGraphicsView { background: transparent; border: none; }
QPushButton { font-size: 13px; font-weight: 500; padding: 0 20px; min-height: 36px; border-radius: 18px;
              border: 2px solid transparent; color: #f4f4f5; background: rgba(255, 255, 255, 0.10); }
QPushButton:hover { background: rgba(255, 255, 255, 0.16); }
QPushButton:pressed { background: rgba(255, 255, 255, 0.06); }
QPushButton#done { color: #18181b; background: #f4f4f5; }
QPushButton#done:hover { background: #ffffff; }
QPushButton#done:pressed { background: #d4d4d8; }
QPushButton:focus { border-color: rgba(255, 255, 255, 0.55); }
QPushButton#coach { min-height: 32px; border: none; background: transparent; }  /* pill painted by Coach, antialiased */
QPushButton#coach:hover { color: #ffffff; }
"""


def over_full_screen(widget):
    """macOS: open on the Space the user is on, even over a full-screen app, instead of
    switching them to the desktop (move-to-active-space + full-screen-auxiliary)."""
    if QApplication.platformName() == "cocoa":  # not in offscreen tests
        import objc
        win = objc.objc_object(c_void_p=int(widget.winId())).window()
        win.setCollectionBehavior_(win.collectionBehavior() | 1 << 1 | 1 << 8)


# ---------------------------------------------------------------- images
def to_bgr(img: Image.Image) -> np.ndarray:
    rgba = img.convert("RGBA")  # macOS window shots have transparent shadows: put them on white
    flat = Image.alpha_composite(Image.new("RGBA", rgba.size, "white"), rgba).convert("RGB")
    return cv2.cvtColor(np.array(flat), cv2.COLOR_RGB2BGR)


def to_qimage(bgr: np.ndarray) -> QImage:
    bgr = np.ascontiguousarray(bgr)
    h, w = bgr.shape[:2]
    return QImage(bgr.data, w, h, 3 * w, QImage.Format.Format_BGR888).copy()


def clipboard_counter() -> int:
    """Number that changes whenever the clipboard does. Reads no clipboard contents."""
    if sys.platform == "darwin":
        from AppKit import NSPasteboard
        return NSPasteboard.generalPasteboard().changeCount()
    if sys.platform == "win32":
        import ctypes
        return ctypes.windll.user32.GetClipboardSequenceNumber()
    raise SystemExit("Veil supports macOS and Windows.")


def copy_png(png: bytes):
    if sys.platform == "darwin":  # Qt would put an uncompressed TIFF here (20 MB for a 2 MB screenshot)
        from AppKit import NSData, NSPasteboard, NSPasteboardTypePNG
        board = NSPasteboard.generalPasteboard()
        board.clearContents()
        if not board.setData_forType_(NSData.dataWithBytes_length_(png, len(png)), NSPasteboardTypePNG):
            raise OSError("clipboard refused the image")
    else:
        QApplication.clipboard().setImage(QImage.fromData(png))


def clipboard_image_key():
    """A fingerprint of the image on the clipboard, or None if there is none.
    Lets Veil skip an image it has already seen, e.g. when a dictation app pastes text and puts the old clipboard back."""
    if sys.platform == "darwin":  # Qt's view of the clipboard is stale while in the background
        from AppKit import NSPasteboard
        board = NSPasteboard.generalPasteboard()
        data = board.dataForType_("public.png") or board.dataForType_("public.tiff")
        return hashlib.sha1(bytes(data)).hexdigest() if data else None
    img = QApplication.clipboard().image()
    if img.isNull():
        return None
    try:
        return hashlib.sha1(bytes(img.constBits())).hexdigest()
    except Exception:
        return str(time.monotonic())  # can't fingerprint: treat it as new, so it still gets checked


# ---------------------------------------------------------------- background analysis
class Analyzer(QThread):
    done = Signal(object, object)  # image, result dict
    failed = Signal(str)
    no_image = Signal(bool)  # bool: the user asked for this check

    def __init__(self):
        super().__init__()
        self.jobs = queue.SimpleQueue()

    def run(self):
        try:  # load models now so the first screenshot is fast
            import classifier
            import ner
            ner._nlp()
            classifier._model()
        except Exception as e:
            self.failed.emit(f"Detection models could not load: {e}")
        while (job := self.jobs.get()) is not None:
            if job == "warm":  # the second name model blocks Python for ~0.2 s while loading, so the
                try:           # welcome tour's animations would stutter; Guard asks for it once they're done
                    ner._nlp(ner.MODEL_2)
                except Exception as e:
                    print(f"[app] second name model unavailable: {e}")
                continue
            image, asked = job
            try:
                if image is None:
                    grabbed = ImageGrab.grabclipboard()
                    if not isinstance(grabbed, Image.Image):
                        self.no_image.emit(asked)
                        continue
                    image = to_bgr(grabbed)
                    del grabbed
            except Exception as e:
                self.failed.emit(f"Could not read the clipboard, screenshot NOT checked: {e}")
                self.no_image.emit(False)  # ends the job
                continue
            try:
                result = pipeline.analyze_detailed(image)
            except Exception as e:
                result = {"findings": [], "errors": [str(e)]}
            self.done.emit(image, result)
            del job, image, result  # don't keep the last screenshot alive while idle


# ---------------------------------------------------------------- editor
class Box(QGraphicsRectItem):
    """One redaction. Click cycles none -> blur -> blackout; drag moves it."""

    def __init__(self, image, box, label="manual", name="Added by you"):
        x1, y1, x2, y2 = box
        super().__init__(0, 0, x2 - x1, y2 - y1)
        self.image, self.mode, self.color, self.name = image, "black", QColor(COLORS[label]), name
        self.hovered = False
        self.setAcceptHoverEvents(True)
        self.setPos(x1, y1)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFlags(QGraphicsItem.GraphicsItemFlag.ItemIsMovable
                      | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)

    def region(self):
        r = self.mapRectToScene(self.rect())
        h, w = self.image.shape[:2]
        # round outward so a fractional position never uncovers a pixel
        return [max(0, int(np.floor(r.left()))), max(0, int(np.floor(r.top()))),
                min(w, int(np.ceil(r.right()))), min(h, int(np.ceil(r.bottom())))]

    def cycle(self):
        self.mode = MODES[(MODES.index(self.mode) + 1) % len(MODES)]
        self.update()
        if self.scene().on_user:
            self.scene().on_user("cycle")

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange:  # stay inside the image
            h, w = self.image.shape[:2]
            return QPointF(min(max(0, value.x()), max(0, w - self.rect().width())),
                           min(max(0, value.y()), max(0, h - self.rect().height())))
        return super().itemChange(change, value)

    def hoverEnterEvent(self, e):
        self.hovered = True
        self.update()

    def hoverLeaveEvent(self, e):
        self.hovered = False
        self.update()

    def mousePressEvent(self, e):
        self._press = (e.screenPos(), self.pos())
        super().mousePressEvent(e)

    mouseDoubleClickEvent = mousePressEvent  # fast clicks must still cycle

    def mouseReleaseEvent(self, e):
        super().mouseReleaseEvent(e)
        start, pos = self._press
        if (e.screenPos() - start).manhattanLength() < 4:
            self.setPos(pos)
            self.cycle()

    def paint(self, p, option, widget=None):
        x1, y1, x2, y2 = self.region()
        if self.mode != "none" and x2 > x1 and y2 > y1:
            crop = self.image[y1:y2, x1:x2]  # same function as the final output
            preview = redact(crop, [{"box": [0, 0, x2 - x1, y2 - y1]}], self.mode)
            p.drawImage(self.mapRectFromScene(QRectF(x1, y1, x2 - x1, y2 - y1)), to_qimage(preview))
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.mode == "none":
            tint = QColor(self.color)
            tint.setAlpha(70 if self.hovered else 40)
            p.fillRect(self.rect(), tint)
        pen = QPen(self.color, 3 if self.hovered else 1.5,
                   Qt.PenStyle.DashLine if self.mode == "none" else Qt.PenStyle.SolidLine)
        pen.setCosmetic(True)
        p.setPen(pen)
        p.drawRect(self.rect())


def rounded(pm: QPixmap, radius: float) -> QPixmap:
    """The screenshot with rounded corners, for display only (the copied image keeps its corners)."""
    out = QPixmap(pm.size())
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    path.addRoundedRect(QRectF(pm.rect()), radius, radius)
    p.setClipPath(path)
    p.drawPixmap(0, 0, pm)
    p.end()
    return out


class Scene(QGraphicsScene):
    """Dragging on empty space draws a new Box."""

    def __init__(self, image):
        super().__init__()
        self.image, self._start, self._draft = image, None, None
        self.on_user = None  # called with "cycle" or "add" (the walkthrough listens)
        h, w = image.shape[:2]
        self.setSceneRect(0, 0, w, h)
        self.addPixmap(rounded(QPixmap.fromImage(to_qimage(image)), 10 * QApplication.primaryScreen().devicePixelRatio()))

    def boxes(self):
        return [i for i in self.items() if isinstance(i, Box)]

    def _drag_rect(self, pos):
        return QRectF(self._start, pos).normalized().intersected(self.sceneRect())

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and not any(isinstance(i, Box) for i in self.items(e.scenePos())):
            self._start = e.scenePos()
            pen = QPen(QColor(COLORS["manual"]), 2, Qt.PenStyle.DashLine)
            pen.setCosmetic(True)
            self._draft = self.addRect(QRectF(), pen)
            return
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._draft:
            self._draft.setRect(self._drag_rect(e.scenePos()))
            return
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if not self._draft:
            return super().mouseReleaseEvent(e)
        r = self._drag_rect(e.scenePos())
        self.removeItem(self._draft)
        self._draft = self._start = None
        if r.width() >= MIN_BOX and r.height() >= MIN_BOX:
            self.addItem(Box(self.image, [r.left(), r.top(), r.right(), r.bottom()]))
            if self.on_user:
                self.on_user("add")


class View(QGraphicsView):
    def fit(self):
        self.fitInView(self.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.fit()

    def showEvent(self, e):
        super().showEvent(e)
        self.fit()

    def drawForeground(self, p, rect):
        p.save()
        p.resetTransform()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        box = next((b for b in self.scene().boxes() if b.hovered), None)
        if box:  # label pill: what it is and how it is hidden
            text = f"{box.name}  ·  {MODE_NAMES[box.mode]}"
            m = p.fontMetrics()
            w, h = m.horizontalAdvance(text) + 24, m.height() + 10
            at = QRectF(self.mapFromScene(box.sceneBoundingRect()).boundingRect())
            y = at.top() - h - 6
            if y < 4:
                y = at.bottom() + 6
            x = max(4.0, min(at.left(), self.viewport().width() - w - 4.0))
            p.setPen(QPen(box.color, 1))
            p.setBrush(QColor(SURFACE))
            p.drawRoundedRect(QRectF(x, y, w, h), h / 2, h / 2)
            p.setPen(QColor(TEXT))
            p.drawText(QRectF(x, y, w, h), Qt.AlignmentFlag.AlignCenter, text)
        p.restore()


class Header(QWidget):
    def mousePressEvent(self, e):  # the window is frameless, so this is its drag handle
        self.window().windowHandle().startSystemMove()


def pretty(category: str) -> str:
    words = {"aws": "AWS", "api": "API", "ssn": "SSN", "ip": "IP", "jwt": "JWT", "iban": "IBAN", "id": "ID",
             "github": "GitHub"}
    text = " ".join(words.get(w, w) for w in category.split("_"))
    return text[0].upper() + text[1:]


def label(text, name):
    out = QLabel(text)
    out.setObjectName(name)
    return out


class Editor(QWidget):
    accepted = Signal(object)  # redacted image
    closed = Signal(object)

    def __init__(self, image, findings, errors=(), coach=False):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle("Veil")
        self.setStyleSheet(STYLE)
        self.image, self.coach, self.glass = image, None, None
        self.scene = Scene(image)
        for f in findings:
            name = pretty(f["category"])
            self.scene.addItem(Box(image, f["box"], f["label"], name))

        n = len(findings)
        if n:
            title = f"{n} sensitive item{'' if n == 1 else 's'} found"
        else:
            title = "Check incomplete" if errors else "No sensitive information found"
        header = Header()
        head = QVBoxLayout(header)
        head.setContentsMargins(0, 0, 0, 0)
        head.setSpacing(2)
        head.addWidget(label(title, "title"))
        if errors:
            warn = label("Part of the check failed, so look this one over yourself.", "warning")
            warn.setToolTip("\n".join(errors))
            head.addWidget(warn)
        else:
            head.addWidget(label("Review what gets hidden before you share.", "sub"))

        view = View(self.scene)
        view.setFrameShape(QFrame.Shape.NoFrame)
        view.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        view.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        view.setMouseTracking(True)

        hint = label("Click a box to change it  ·  Drag to move it  ·  Drag anywhere else to add one\n"
                     "Use blackout for real secrets. Blur can sometimes be undone.", "hint")
        cancel = QPushButton("Keep original")
        cancel.setShortcut("Esc")
        cancel.clicked.connect(self.close)
        done = QPushButton("Done")
        done.setObjectName("done")
        done.setShortcut("Return")
        done.clicked.connect(self.finish)
        footer = QHBoxLayout()
        footer.setSpacing(8)
        footer.addWidget(hint, 1)
        for button in (cancel, done):
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            footer.addWidget(button)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)
        layout.addWidget(header)
        layout.addWidget(view, 1)
        layout.addLayout(footer)

        self.fade = QPropertyAnimation(self, b"windowOpacity", self)
        self.fade.setDuration(160)
        self.fade.setStartValue(0.0)
        self.fade.setEndValue(1.0)
        self.fade.setEasingCurve(QEasingCurve.Type.OutCubic)

        screen = QApplication.primaryScreen()
        area, dpr = screen.availableGeometry(), screen.devicePixelRatio()
        h, w = image.shape[:2]
        self.resize(int(min(max(w / dpr + 44, 760), area.width() * 0.9)),
                    int(min(max(h / dpr + 170, 340), area.height() * 0.9)))
        self.move(area.center() - self.rect().center())
        self.coach = Coach(self, view, cancel, done) if coach and findings else None

    def showEvent(self, e):
        super().showEvent(e)
        if self.glass is None:
            from ui import apply_material
            self.glass = apply_material(self, "menu", radius=24, dark=True)  # like macOS menus; Liquid Glass renders opaque on widget windows
        self.fade.start()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.coach:
            self.coach.setGeometry(self.rect())

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(255, 255, 255, 28), 1))
        panel = QColor(SURFACE)
        if self.glass:  # frosted glass behind: a light dark tint, so the desktop shows through
            panel.setAlpha(60)
        p.setBrush(panel)
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 24, 24)

    def result(self) -> np.ndarray:
        out = self.image
        for mode in ("blur", "black"):  # blackout last, so it wins where boxes overlap
            out = redact(out, [{"box": b.region()} for b in self.scene.boxes() if b.mode == mode], mode)
        return out

    def finish(self):
        self.accepted.emit(self.result())
        self.close()

    def closeEvent(self, e):
        self.closed.emit(self)
        super().closeEvent(e)


class Coach(QWidget):
    """Marker-pen walkthrough over the editor, for the practice screenshot in the welcome tour:
    click a box, drag a new one, what the two buttons do. Clicks go through to the editor;
    each step moves on when the user does it, or with Next."""

    def __init__(self, editor, view, cancel, done):
        super().__init__(editor)
        self.view, self.cancel, self.done = view, cancel, done
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.step, self.t, self.cycles = 0, 0.0, 0
        self.frost = None  # blurred copy of what's behind Next, so its label reads over anything
        self.pen_font = QFont("Caveat")
        self.anim = QVariantAnimation(self, startValue=0.0, endValue=1.0, duration=1300)
        self.anim.valueChanged.connect(self._tick)
        self.next = QPushButton("Next", editor)
        self.next.setObjectName("coach")
        self.next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.next.clicked.connect(self.advance)
        editor.scene.on_user = self.user
        editor.scene.changed.connect(lambda *_: self.update())
        self.setGeometry(editor.rect())
        self.raise_()
        self.next.raise_()
        self.next.hide()
        self.ready = QTimer(self, singleShot=True, interval=NEXT_AFTER_MS, timeout=self.update)  # Next waits, so
        QTimer.singleShot(450, self.start_step)  # people try the step first; it's only a way out if they're stuck

    def start_step(self):
        self.t = 0.0
        self.anim.start()
        self.ready.start()

    def _tick(self, v):
        self.t = v
        self.update()

    def _frost(self):
        """Blur what's under Next: shrink a grab of the screenshot, then scale it back up smoothly."""
        if not self.next.isVisible():
            return
        vp = self.view.viewport()
        r = QRect(vp.mapFrom(self.parentWidget(), self.next.pos()), self.next.size()).intersected(vp.rect())
        if r.isEmpty():
            self.frost = None
            return
        pm = vp.grab(r)
        S, M = Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation
        small = pm.scaled(max(1, pm.width() // 12), max(1, pm.height() // 12), S, M)
        self.frost = (QRectF(r.translated(vp.mapTo(self.parentWidget(), QPoint(0, 0)))), small.scaled(pm.size(), S, M))
        self.update()

    def user(self, kind):
        QTimer.singleShot(0, self._frost)
        if self.step == 0 and kind == "cycle":
            self.cycles += 1
            if self.cycles < 3:  # blackout -> visible -> blur: a new line each click
                self.t = 0.0
                self.anim.start()
            else:
                QTimer.singleShot(700, lambda: self.step == 0 and self.advance())
        elif self.step == 1 and kind == "add":
            QTimer.singleShot(500, lambda: self.step == 1 and self.advance())

    def advance(self):
        self.step += 1
        if self.step > 2:
            self.parent().coach = None
            self.next.deleteLater()
            self.view.scene().on_user = None
            self.deleteLater()
            return
        self.next.hide()
        self.frost = None
        self.next.setText("Got it" if self.step == 2 else "Next")
        self.start_step()

    # ---- layout, in this widget's coordinates
    def _rect(self, widget):
        return QRectF(widget.mapTo(self.parentWidget(), QPoint(0, 0)), widget.size().toSizeF())  # same coords as ours

    def _scene_rect(self, r):
        return QRectF(self.view.mapFromScene(r).boundingRect()).translated(self.view.viewport().mapTo(self.parentWidget(), QPoint(0, 0)).toPointF())

    def _text_rect(self, text, at):
        m = QFontMetricsF(self.pen_font)
        r = m.boundingRect(QRectF(0, 0, 600, 400), Qt.AlignmentFlag.AlignLeft, text)
        r.moveTopLeft(at)
        return r

    def _area(self):
        """The visible part of the screenshot, where notes go."""
        return self._rect(self.view.viewport()).intersected(self._scene_rect(self.view.sceneRect())).adjusted(10, 8, -10, -8)

    def _free(self, r, avoid=(), area=None):
        """r sits inside the screenshot (or area) and covers no box."""
        boxes = [self._scene_rect(b.sceneBoundingRect()) for b in self.view.scene().boxes()]
        return (area or self._area()).contains(r) and not any(b.adjusted(-6, -6, 6, 6).intersects(r) for b in [*boxes, *avoid])

    def _near(self, target, text):
        """Put text above, below, left or right of target, wherever it covers no box. Steps the pen
        down a size if nothing fits, so a busy screenshot still gets a readable note."""
        area = self._area()
        for size in (30, 26, 22):
            self.pen_font.setPixelSize(size)
            r = self._text_rect(text, QPointF())
            w, h, c, g = r.width(), r.height(), target.center(), 36
            lean = 60 if c.x() < area.center().x() else -60
            for x, y in ((c.x() - w / 2 + lean, target.top() - g - h), (c.x() - w / 2 + lean, target.bottom() + g),
                         (target.right() + g, c.y() - h / 2), (target.left() - g - w, c.y() - h / 2)):
                r.moveTopLeft(QPointF(min(max(area.left(), x), area.right() - w), min(max(area.top(), y), area.bottom() - h)))
                if self._free(r, [target]):
                    return QRectF(r)
        self.pen_font.setPixelSize(30)
        r = self._text_rect(text, QPointF())
        r.moveTopLeft(QPointF(area.left(), area.top() if c.y() > area.center().y() else area.bottom() - r.height()))
        return r

    def _open_spot(self, text):
        """The highest, rightmost place on the screenshot where text covers no box, at the largest pen that fits."""
        area = self._area()
        for size in (30, 26, 22):
            self.pen_font.setPixelSize(size)
            r = self._text_rect(text, QPointF())
            y = area.top()
            while y + r.height() <= area.bottom():
                x = area.right() - r.width()
                while x >= area.left():
                    r.moveTopLeft(QPointF(x, y))
                    if self._free(r):
                        return QRectF(r), size
                    x -= 12
                y += 8
        r.moveTopLeft(area.topLeft())
        return QRectF(r), 22

    def notes(self):
        """(text, text rect, target rect) per note, and the rects left undimmed."""
        self.pen_font.setPixelSize(30)
        if self.step == 0:
            boxes = sorted(self.view.scene().boxes(), key=lambda b: (b.sceneBoundingRect().top(), b.sceneBoundingRect().left()))
            target = self._scene_rect(boxes[0].sceneBoundingRect()) if boxes else self._rect(self.view.viewport())
            text = ("Click it now\nto make it\nvisible", "Click again\nto blur it",
                    "Once more to\nblack it out\nagain")[min(self.cycles, 2)]
            return [(text, self._near(target, text), target)], [target]
        if self.step == 1:  # the whole screenshot is the target: drag anywhere
            target = self._area().adjusted(-10, -8, 10, 8)
            text = "Missed something? Drag a box over\nanything in the image. Try it now"
            if not getattr(self, "_spot", None):
                self._spot = self._open_spot(text)
            self.pen_font.setPixelSize(self._spot[1])
            return [(text, self._spot[0], None)], [target]
        done, cancel = self._rect(self.done), self._rect(self.cancel)
        b = self._text_rect("Keeps your\noriginal", QPointF())  # just above its button, leaning left
        b.moveBottomRight(QPointF(cancel.center().x() + 24, cancel.top() - 64))
        a = self._text_rect("Copies the clean\nimage, ready to paste", QPointF())  # above that, over Done
        a.moveBottomRight(QPointF(done.right(), b.top() - 12))
        return [("Copies the clean\nimage, ready to paste", a, done), ("Keeps your\noriginal", b, cancel)], [done, cancel]

    # ---- drawing
    @staticmethod
    def _arrow_path(s, e):
        """A hand-drawn arrow with a little loop in the middle."""
        d = e - s
        length = max(1.0, (d.x() ** 2 + d.y() ** 2) ** 0.5)
        n = QPointF(-d.y(), d.x()) / length * (0.38 * length)
        path = QPainterPath(s)
        if length < 90:  # too short to loop: a plain curve
            path.quadTo(s + d / 2 + n / 2, e)
            return path
        path.cubicTo(s + d * 1.3 + n, s - d * 0.3 + n, e)
        return path

    def paintEvent(self, ev):
        notes, holes = self.notes()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        dim = QPainterPath()
        dim.addRoundedRect(QRectF(self.rect()), 24, 24)
        for h in holes:
            hole = QPainterPath()
            hole.addRoundedRect(h.adjusted(-8, -8, 8, 8), min(26.0, h.height() / 2 + 8), min(26.0, h.height() / 2 + 8))
            dim = dim.subtracted(hole)
        p.fillPath(dim, QColor(8, 8, 12, int(130 * min(1.0, self.t * 4))))
        if self.frost and self.next.isVisible():
            pill = QPainterPath()
            pill.addRoundedRect(QRectF(self.next.geometry()), 16, 16)
            p.save()
            p.setClipPath(pill)
            p.drawPixmap(self.frost[0], self.frost[1], QRectF(self.frost[1].rect()))
            p.restore()
        if self.next.isVisible():  # Qt's style sheets draw round borders jagged, so the pill is painted here
            p.setPen(QPen(QColor(255, 255, 255, 115), 1))
            p.setBrush(QColor(24, 24, 28, 140))
            p.drawRoundedRect(QRectF(self.next.geometry()).adjusted(0.5, 0.5, -0.5, -0.5), 16, 16)
            p.setBrush(Qt.BrushStyle.NoBrush)

        ink = QColor(TEXT)
        p.setFont(self.pen_font)
        write = min(1.0, self.t / 0.45)  # text writes on, then the arrow draws
        draw = max(0.0, min(1.0, (self.t - 0.4) / 0.45))
        head = max(0.0, min(1.0, (self.t - 0.85) / 0.15))  # then the head strokes out from the tip
        for text, r, target in notes:
            p.save()
            p.setClipRect(QRectF(r.left() - 4, r.top() - 8, (r.width() + 8) * write, r.height() + 16))
            p.setPen(QColor(0, 0, 0, 150))
            p.drawText(r.translated(0, 2), Qt.AlignmentFlag.AlignLeft, text)
            p.setPen(ink)
            p.drawText(r, Qt.AlignmentFlag.AlignLeft, text)
            p.restore()
            if target is None:
                continue
            if r.right() < target.left() or r.left() > target.right():  # beside it
                left = r.right() < target.left()
                s = QPointF(r.right() + 8 if left else r.left() - 8, r.center().y())
                e = QPointF(target.left() - 10 if left else target.right() + 10, target.center().y())
            else:
                above = r.center().y() < target.center().y()
                sx = min(max(target.center().x(), r.left() + 24), r.right() - 24)
                s = QPointF(sx, r.bottom() + 8 if above else r.top() - 8)
                ex = min(max(s.x(), target.left() + 14), target.right() - 14)
                e = QPointF(ex, target.top() - 10 if above else target.bottom() + 10)
            path = self._arrow_path(s, e)
            pen = QPen(ink, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            n = int(90 * draw)
            if n > 1:
                p.drawPolyline([path.pointAtPercent(i / 90) for i in range(n + 1)])
            if head > 0:
                tip, back = path.pointAtPercent(1.0), path.pointAtPercent(0.93)
                v = tip - back
                vl = max(1.0, (v.x() ** 2 + v.y() ** 2) ** 0.5)
                v = v / vl * 9 * head
                for sign in (1, -1):  # two strokes, rotated about 30 degrees either way
                    c, si = 0.866, 0.5 * sign
                    p.drawLine(tip, tip - QPointF(v.x() * c - v.y() * si, v.x() * si + v.y() * c))
        if self.step == 1 and draw > 0:  # sketch of where to drag
            target = holes[0]
            pen = QPen(ink, 1.8, Qt.PenStyle.DashLine, Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.setOpacity(draw)
            p.drawRoundedRect(target.adjusted(4, 4, -4, -4), 10, 10)
            p.setOpacity(1)
        p.end()
        if not self.ready.isActive() and self.t >= 0.9 and not self.next.isVisible():
            self.next.adjustSize()
            w, h = self.next.width(), self.next.height()
            r = notes[0][1]
            spots = ((r.right() + 24, r.center().y() - h / 2), (r.left(), r.bottom() + 14), (r.left(), r.top() - h - 14),
                     (r.left() - w - 24, r.center().y() - h / 2))
            if self.step == 2:  # left of a note, clear of the buttons
                spots = [(n.left() - w - 32, n.center().y() - h / 2) for _, n, _ in reversed(notes)]
            x, y = spots[0]
            for at in spots:
                if self._free(QRectF(QPointF(*at), QSizeF(w, h)), holes, QRectF(self.rect())):
                    x, y = at
                    break
            self.next.move(int(x), int(y))
            self.next.show()
            self.next.raise_()
            QTimer.singleShot(0, self._frost)


# ---------------------------------------------------------------- status at the bottom of the screen
class Toast(QWidget):
    """"Processing" spinner, then a check mark. Never takes focus or clicks."""

    def __init__(self):
        W, A = Qt.WindowType, Qt.WidgetAttribute
        super().__init__(None, W.Tool | W.FramelessWindowHint | W.WindowStaysOnTopHint
                         | W.WindowDoesNotAcceptFocus | W.WindowTransparentForInput)
        self.setAttribute(A.WA_ShowWithoutActivating)
        self.setAttribute(A.WA_TranslucentBackground)
        self.setAttribute(A.WA_MacAlwaysShowToolWindow)  # macOS hides tool windows of inactive apps
        over_full_screen(self)
        self.setFixedHeight(52)
        self.clean, self.text, self.angle = False, "", 0
        font = self.font()
        font.setPointSize(14)
        self.setFont(font)
        self.spin = QTimer(self, interval=30, timeout=self.step)
        self.hide_later = QTimer(self, interval=CLEAN_MS, singleShot=True, timeout=self.hide)

    def processing(self):
        self.hide_later.stop()
        self.spin.start()
        self.display("Processing…", False)

    def all_clear(self):
        self.spin.stop()
        self.display("No sensitive information found", True)
        self.hide_later.start()

    def dismiss(self):
        self.spin.stop()
        self.hide_later.stop()
        self.hide()

    def display(self, text, clean):
        self.text, self.clean = text, clean
        self.setFixedWidth(self.fontMetrics().horizontalAdvance(text) + 78)
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        area = screen.availableGeometry()
        self.move(area.center().x() - self.width() // 2, area.bottom() - self.height() - 24)
        self.setAccessibleName(text)
        self.show()
        self.raise_()
        self.update()

    def step(self):
        self.angle = (self.angle - 10) % 360
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(28, 28, 31, 240))
        p.drawRoundedRect(self.rect(), 26, 26)
        p.setBrush(Qt.BrushStyle.NoBrush)
        pen = QPen(QColor(TEXT), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        if self.clean:
            p.drawPolyline([QPointF(22, 27), QPointF(29, 34), QPointF(42, 19)])
        else:
            p.drawArc(QRectF(21, 15, 22, 22), self.angle * 16, 270 * 16)
        p.setPen(QColor(TEXT))
        p.drawText(self.rect().adjusted(56, 0, 0, 0), Qt.AlignmentFlag.AlignVCenter, self.text)


# ---------------------------------------------------------------- screenshot shortcut
# Only the user's screenshot shortcuts (self.shortcuts) are acted on; other keys are ignored and never stored.
_target = None


def _menu_target():
    """One Objective-C object that forwards native menu clicks to the matching QAction."""
    global _target
    from Foundation import NSObject

    if _target is None:
        class VeilMenuTarget(NSObject):
            def act_(self, item):
                QTimer.singleShot(0, self.actions[int(item.representedObject())].trigger)

        _target = VeilMenuTarget.alloc().init()
    _target.actions = []
    return _target


class MacHotkeys:
    """Native listen-only event tap on the main run loop: it watches, so macOS still takes the screenshot.
    pynput is not used here: it calls a keyboard API off the main thread, which makes recent macOS kill the process."""

    def __init__(self, on_shot, shortcuts):
        import Quartz as Q
        self.Q, self.on_shot, self.shortcuts = Q, on_shot, shortcuts
        self.tap = None
        self.seen = False  # a key event from another app arrived: proof Input Monitoring works for this build
        self.recorder = None  # set while the user records a shortcut: called with (mods, keycode)
        self.may_ask = False  # set once the user has asked for Input Monitoring (or finished the tour)
        self.start()

    def start(self):
        """(Re)create the tap; call again after Input Monitoring is granted."""
        Q = self.Q
        if self.tap or not (self.may_ask or Q.CGPreflightListenEventAccess()):
            return  # creating the tap makes macOS ask; wait for the tour's permission step
        # HID level: sees a shortcut before a screenshot app's global hotkey swallows it
        self.tap = Q.CGEventTapCreate(Q.kCGHIDEventTap, Q.kCGHeadInsertEventTap, Q.kCGEventTapOptionListenOnly,
                                      Q.CGEventMaskBit(Q.kCGEventKeyDown) | Q.CGEventMaskBit(Q.kCGEventFlagsChanged),
                                      self.event, None)
        if self.tap:
            self.source = Q.CFMachPortCreateRunLoopSource(None, self.tap, 0)
            Q.CFRunLoopAddSource(Q.CFRunLoopGetMain(), self.source, Q.kCFRunLoopCommonModes)

    def event(self, proxy, kind, event, refcon):
        Q = self.Q
        if kind in (Q.kCGEventTapDisabledByTimeout, Q.kCGEventTapDisabledByUserInput):
            Q.CGEventTapEnable(self.tap, True)
            return event
        if not self.seen:
            from AppKit import NSWorkspace
            front = NSWorkspace.sharedWorkspace().frontmostApplication()
            self.seen = bool(front) and front.processIdentifier() != os.getpid()
        if kind != Q.kCGEventKeyDown:
            return event
        flags = Q.CGEventGetFlags(event)
        mods = {name for name, mask in (("cmd", Q.kCGEventFlagMaskCommand), ("shift", Q.kCGEventFlagMaskShift),
                                        ("ctrl", Q.kCGEventFlagMaskControl), ("alt", Q.kCGEventFlagMaskAlternate))
                if flags & mask}
        key = Q.CGEventGetIntegerValueField(event, Q.kCGKeyboardEventKeycode)
        if self.recorder:
            if key not in sc.MAC_MODIFIER_KEYS and (mods or key != 53):  # Esc alone cancels, in the window
                self.recorder(sorted(mods), key)
        elif sc.any_match(self.shortcuts, mods, key):
            self.on_shot()
        return event

    def working(self):
        return bool(self.tap) and (self.seen or bool(self.Q.CGPreflightListenEventAccess()))

    def stop(self):
        if self.tap:
            self.Q.CGEventTapEnable(self.tap, False)


class WinHotkeys:
    def __init__(self, on_shot, shortcuts):
        from pynput import keyboard
        self.kb, self.on_shot, self.held, self.shortcuts = keyboard, on_shot, set(), shortcuts
        self.recorder = None
        self.listener = keyboard.Listener(on_press=self.press, on_release=self.release)
        self.listener.start()

    def modifier(self, key):
        k = self.kb.Key
        for name in ("cmd", "shift", "ctrl", "alt"):  # pynput calls the Windows key "cmd"
            if key in (getattr(k, name), getattr(k, name + "_l"), getattr(k, name + "_r")):
                return name

    def press(self, key):
        if mod := self.modifier(key):
            self.held.add(mod)
        else:
            vk = getattr(key, "vk", None) or getattr(getattr(key, "value", None), "vk", None)
            if vk is not None and self.recorder:
                if self.held or vk != 0x1B:  # Esc alone cancels, in the window
                    self.recorder(sorted(self.held), vk)
            elif vk is not None and sc.any_match(self.shortcuts, self.held, vk):
                self.on_shot()

    def release(self, key):
        self.held.discard(self.modifier(key))

    def start(self):
        pass

    def working(self):
        return self.listener.is_alive()

    def stop(self):
        self.listener.stop()


# ---------------------------------------------------------------- app
def draw_mark(size: int, template: bool = False) -> QPixmap:
    """The logo (brand/logo-mark.svg): three redaction bars, the middle one highlighted."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.scale(size / 32, size / 32)
    if template:  # no tile, bars fill the icon; macOS only reads the alpha
        bars = [(2, 6, 28, 4.5, 0.5), (2, 13, 28, 7, 1.0), (2, 23, 17, 4.5, 0.5)]
        for x, y, w, h, alpha in bars:
            c = QColor("black")
            c.setAlphaF(alpha)
            p.setBrush(c)
            p.drawRoundedRect(QRectF(x, y, w, h), 1.2, 1.2)
    else:
        p.setBrush(QColor(INK))
        p.drawRoundedRect(QRectF(0, 0, 32, 32), 7, 7)
        dim = QColor(PANEL)
        dim.setAlphaF(0.45)
        for x, y, w, h, color in [(6, 9, 20, 3, dim), (6, 14.5, 20, 5, QColor(ACCENT)), (6, 22, 12, 3, dim)]:
            p.setBrush(color)
            p.drawRoundedRect(QRectF(x, y, w, h), 1, 1)
    p.end()
    return pm


def load_fonts():
    for f in sorted((HERE / "assets" / "fonts").glob("*.ttf")):
        QFontDatabase.addApplicationFont(str(f))
    if "Geist" in QFontDatabase.families():
        QApplication.setFont(QFont("Geist", QApplication.font().pointSize()))


class Guard(QWidget):
    """Invisible controller: tray icon, clipboard watcher, editors."""
    shot = Signal()  # emitted from the hotkey thread

    def __init__(self, tray=True):
        super().__init__()
        from ui import UI, Prefs  # Qt Quick loads only for the tray app, not for --scan
        self.editors, self.armed_until, self.always_open, self.paused = [], 0.0, False, False
        self.nudged = False  # told once per launch that the tour must be finished first
        self.prefs = Prefs()
        self.shortcuts = self.prefs.shortcuts()
        self.toast, self.pending = Toast(), 0
        self.seen = deque(maxlen=20)  # fingerprints of images already checked or produced
        self.counter = clipboard_counter()
        self.analyzer = Analyzer()
        self.analyzer.done.connect(self.analyzed)
        self.analyzer.failed.connect(self.warn)
        self.analyzer.no_image.connect(self.no_image)
        self.analyzer.start()
        self.shot.connect(self.arm)
        self.hotkeys = self.tray = self.ui = None
        if tray:
            self.ui = UI(self, self.prefs)
            self.make_tray()
            try:
                self.hotkeys = (MacHotkeys if sys.platform == "darwin" else WinHotkeys)(self.shot.emit, self.shortcuts)
            except Exception as e:
                print(f"[app] shortcut listener unavailable: {e}")
            if not self.prefs.get("hasCompletedOnboarding", False):
                QTimer.singleShot(400, self.ui.show_onboarding)  # the tour covers permissions and setup  # the tour covers permissions and setup
            else:
                self.allow_asking()
                self.analyzer.jobs.put("warm")
                QTimer.singleShot(1500, self.report_start)
            self.timer = QTimer(self, interval=POLL_MS, timeout=self.poll)
            self.timer.start()

    def tray_icon(self) -> QIcon:
        if sys.platform == "darwin":  # monochrome template: macOS tints it for light and dark menu bars
            icon = QIcon(draw_mark(64, template=True))
            icon.setIsMask(True)
            return icon
        return QIcon(draw_mark(64))

    def make_tray(self):
        """Left-click opens the popover (ui/Popover.qml); right-click opens this native menu."""
        self.menu = QMenu()
        self.pause_action = QAction("Pause Veil", self, checkable=True, toggled=self.set_paused)
        self.menu.addAction(QAction(f"Veil {__version__}", self, enabled=False))
        self.menu.addSeparator()
        self.menu.addAction(self.pause_action)
        self.menu.addAction(QAction("Check clipboard now", self,
                                    triggered=lambda: self.active() and self.check(asked=True)))
        self.menu.addSeparator()
        self.menu.addAction(QAction("Settings…", self, triggered=self.ui.show_settings))
        self.menu.addAction(QAction("Replay Welcome Tour", self, triggered=self.ui.show_onboarding))
        self.menu.addSeparator()
        self.menu.addAction(QAction("Quit Veil", self, triggered=QApplication.quit))
        self.tray = QSystemTrayIcon(self.tray_icon(), self)
        self.tray.setToolTip("Veil")
        self.tray.messageClicked.connect(lambda: self.active() or self.ui.show_onboarding())
        self.tray.activated.connect(self.tray_clicked)  # no setContextMenu: on macOS it would take every click
        self.tray.show()

    def tray_clicked(self, reason):
        R = QSystemTrayIcon.ActivationReason
        right = reason == R.Context
        if sys.platform == "darwin" and reason == R.Trigger:
            from AppKit import NSApp
            ev = NSApp.currentEvent()  # right-click or control-click on the menu bar icon
            right = bool(ev) and (ev.type() in (3, 4) or bool(ev.modifierFlags() & (1 << 18)))
        if right:
            self.ui.hide_popover()
            if sys.platform == "darwin":
                self.native_menu()
            else:
                self.menu.popup(QCursor.pos())
        elif reason in (R.Trigger, R.DoubleClick):
            self.ui.toggle_popover(self.tray.geometry())

    def native_menu(self):
        """The real macOS menu (system material and style); Qt draws its own for a popup() QMenu."""
        from AppKit import NSEvent, NSMenu, NSMenuItem
        menu = NSMenu.alloc().init()
        menu.setAutoenablesItems_(False)
        target = _menu_target()
        for action in self.menu.actions():
            if action.isSeparator():
                menu.addItem_(NSMenuItem.separatorItem())
                continue
            item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(action.text(), "act:", "")
            item.setTarget_(target)
            item.setEnabled_(action.isEnabled())
            item.setState_(1 if action.isChecked() else 0)
            item.setRepresentedObject_(len(target.actions))
            target.actions.append(action)
            menu.addItem_(item)
        menu.popUpMenuPositioningItem_atLocation_inView_(None, NSEvent.mouseLocation(), None)

    # ---- state the UI reads and changes
    def set_paused(self, on):
        self.paused = bool(on)
        self.pause_action.setChecked(self.paused)
        self.pause_action.setText("Resume Veil" if self.paused else "Pause Veil")
        self.ui.backend.pausedChanged.emit()

    def set_shortcuts(self, value):
        self.shortcuts[:] = value  # the listener holds the same list object

    def allow_asking(self):
        """From now on the listener may start even if macOS has to ask for Input Monitoring."""
        if self.hotkeys:
            self.hotkeys.may_ask = True
            self.hotkeys.start()

    def restart_hotkeys(self):
        if self.hotkeys:
            self.hotkeys.start()

    def listening(self):
        return bool(self.hotkeys and self.hotkeys.working())

    def report_start(self):
        if not self.hotkeys or not self.hotkeys.working():
            self.warn("No permission to see screenshot shortcuts, so every copied image will be checked instead. "
                      "On macOS: System Settings → Privacy & Security → Input Monitoring.")
        if sys.platform == "darwin":
            from Foundation import NSUserDefaults
            prefs = NSUserDefaults.standardUserDefaults().persistentDomainForName_("com.apple.screencapture") or {}
            if prefs.get("target") != "clipboard":
                self.warn("macOS saves screenshots to files, which Veil can't see. Press Cmd+Shift+5 → "
                          "Options → Clipboard, or hold Control when you take one.")

    def warn(self, text):
        print(f"[Veil] {text}")
        if self.tray:
            self.tray.showMessage("Veil", text, QSystemTrayIcon.MessageIcon.Warning, 8000)

    def active(self):
        """Veil works once the welcome tour is done, or has reached its practice screenshot."""
        if self.prefs.get("hasCompletedOnboarding", False) or not self.ui:
            return True
        if self.ui.backend.tour_step < 3 and not self.nudged:
            self.nudged = True
            self.tray.showMessage("Veil", "Finish the welcome tour to turn Veil on. Click here to open it.",
                                  QSystemTrayIcon.MessageIcon.Information, 8000)
        return self.ui.backend.tour_step >= 3

    def arm(self):
        if self.paused or not self.active():
            return
        self.armed_until = time.monotonic() + ARM_SECONDS

    def poll(self):
        now = clipboard_counter()
        if now == self.counter:
            return
        self.counter = now
        if self.paused:
            return
        listening = self.hotkeys and self.hotkeys.working()
        if listening and time.monotonic() > self.armed_until:
            return  # an ordinary copy, not a screenshot
        key = clipboard_image_key()
        if key is None or key in self.seen:
            return  # no image yet (stay armed: the screenshot may still be coming), or one already checked
        if not self.active():
            return
        self.seen.append(key)
        self.armed_until = 0.0
        self.check()

    def check(self, image=None, asked=False):
        self.pending += 1
        self.toast.processing()
        self.analyzer.jobs.put((image, asked))

    def job_done(self, clean=False):
        self.pending -= 1
        if self.pending:
            return  # another screenshot is still being checked
        if clean:
            self.toast.all_clear()
        else:
            self.toast.dismiss()

    def no_image(self, asked):
        self.job_done()
        if asked:
            self.warn("There is no image on the clipboard.")

    def analyzed(self, image, result):
        result["findings"] = kinds.keep(result["findings"], set(self.prefs.kinds_off()))
        flagged = bool(result["findings"] or result["errors"])  # a failed check must not look like a clean one
        self.job_done(clean=not flagged)
        if self.ui:
            self.ui.backend.on_checked(len(result["findings"]))
        if flagged or self.always_open:
            self.open_editor(image, result["findings"], result["errors"],
                             coach=bool(self.ui and self.ui.backend.practiceArmed))

    def open_editor(self, image, findings, errors, coach=False):
        ed = Editor(image, findings, errors, coach)
        over_full_screen(ed)
        ed.accepted.connect(self.finish)
        ed.closed.connect(self.editors.remove)
        self.editors.append(ed)
        ed.show()
        ed.raise_()
        ed.activateWindow()

    def finish(self, image):
        png = cv2.imencode(".png", image, PNG_SMALL)[1].tobytes()
        try:  # copy first, so a full disk can't leave the original on the clipboard
            copy_png(png)
        except Exception as e:
            self.warn(f"Could not copy the redacted image, the original may still be on the clipboard: {e}")
        self.counter = clipboard_counter()  # don't re-check our own image
        self.seen.append(clipboard_image_key())  # nor when another app puts it back later
        if not self.prefs.get("saveCopies", True):
            return
        path = SAVE_DIR / f"Veil {datetime.now():%Y-%m-%d %H.%M.%S.%f}.png"
        try:
            SAVE_DIR.mkdir(parents=True, exist_ok=True)
            path.write_bytes(png)
        except OSError as e:
            self.warn(f"The redacted image could not be saved to {SAVE_DIR}: {e}")

    def shutdown(self):
        if self.hotkeys:
            self.hotkeys.stop()
        if self.ui:  # unload the QML before Python tears down the object it reads from
            for view in self.ui.views.values():
                view.setSource(QUrl())
        self.analyzer.jobs.put(None)
        self.analyzer.wait()


def scan(paths) -> int:
    """Headless check for scripts and CI. Exit code: 0 nothing found, 1 something found, 2 error."""
    status = 0
    for path in paths:
        image = cv2.imread(path)
        if image is None:
            print(json.dumps({"file": path, "error": "could not read image"}))
            status = 2
            continue
        try:
            res = pipeline.analyze_detailed(image)
        except Exception as e:  # a crash must never look like "found something" (exit 1)
            print(json.dumps({"file": path, "error": f"{type(e).__name__}: {e}"}))
            status = 2
            continue
        found = [{k: f[k] for k in ("category", "label", "score", "box")} for f in res["findings"]]
        print(json.dumps({"file": path, "findings": found, "errors": res["errors"]}))
        status = max(status, 2 if res["errors"] else 1 if found else 0)
    return status


def main():
    if sys.argv[1:2] == ["--scan"]:
        sys.exit(scan(sys.argv[2:]))
    app = QApplication(sys.argv)
    app.setApplicationName("Veil")
    app.setApplicationVersion(__version__)
    load_fonts()
    app.setWindowIcon(QIcon(draw_mark(256)))
    signal.signal(signal.SIGINT, signal.SIG_DFL)  # Ctrl+C in the terminal quits
    preview = sys.argv[1] if sys.argv[1:2] and sys.argv[1] in ("--onboarding", "--popover", "--settings") else None
    if len(sys.argv) > 1 and not preview:
        image = cv2.imread(sys.argv[1])
        if image is None:
            raise SystemExit(f"Could not read {sys.argv[1]}")
        guard = Guard(tray=False)
        guard.always_open = True
        guard.check(image)
    else:
        app.setQuitOnLastWindowClosed(False)
        guard = Guard()
        if sys.platform == "darwin":  # menu bar only, no Dock icon
            from AppKit import NSApp
            NSApp.setActivationPolicy_(1)
        # --onboarding / --settings / --popover open that window right away, to preview or tweak it
        if preview == "--onboarding" and guard.prefs.get("hasCompletedOnboarding", False):  # else it opens anyway
            QTimer.singleShot(300, guard.ui.show_onboarding)
        elif preview == "--settings":
            QTimer.singleShot(300, guard.ui.show_settings)
        elif preview == "--popover":
            QTimer.singleShot(600, lambda: guard.ui.toggle_popover(guard.tray.geometry()))
    app.aboutToQuit.connect(guard.shutdown)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
