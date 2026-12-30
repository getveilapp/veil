"""Screenshots of the real app for the README, on macOS: python packaging/make_readme_images.py

1. Renders docs/readme/source.html (a fake team chat, fake data only) with headless Chrome.
2. Opens Veil's real windows over a full-screen backdrop in Veil's colours (so the frosted glass blurs
   that, not your desktop) and captures each window with screencapture into build/readme/.
3. Lays the captures out in HTML pages and renders the final PNGs into docs/readme/.
Needs Google Chrome, and Screen Recording permission for the terminal that runs it.
"""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW, OUT = ROOT / "build" / "readme", ROOT / "docs" / "readme"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def chrome_png(html_path, png, w, h, dpr=2):
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", f"--force-device-scale-factor={dpr}",
                    f"--window-size={w},{h}", "--default-background-color=00000000", f"--screenshot={png}",
                    Path(html_path).as_uri()], check=True, capture_output=True)


def capture_windows():
    prefs = Path(tempfile.mkdtemp()) / "prefs.ini"  # believable menu bar stats; your own settings are untouched
    prefs.write_text(f"[General]\nchecks=184\ncaught=41\nlastCheck={time.time() - 95}\nlastFound=3\n"
                     "hasCompletedOnboarding=true\n")
    os.environ.update(VEIL_PREFS=str(prefs), VEIL_THEME="dark")
    sys.path.insert(0, str(ROOT / "app"))
    import cv2
    import objc
    from PySide6.QtCore import QRect, QTimer, QUrl
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQuick import QQuickItem, QQuickView
    from PySide6.QtWidgets import QApplication

    import app
    import pipeline

    q = QApplication.instance() or QApplication([])
    g = app.Guard()
    ui = g.ui

    backdrop = QQuickView()  # Veil's glass glow behind everything
    backdrop.rootContext().setContextProperty("veil", ui.backend)
    qml = RAW / "backdrop.qml"
    qml.write_text('import QtQuick\nRectangle { color: "#202129"\n  Glass { anchors.fill: parent; glow: 1; bloom: 1;'
                   ' center: Qt.vector2d(0.62, 0.30) } }\n')
    backdrop.engine().addImportPath(str(ROOT / "app" / "ui"))
    (RAW / "Glass.qml").write_text((ROOT / "app" / "ui" / "Glass.qml").read_text()
                                   .replace('"glass.frag.qsb"', f'"{(ROOT / "app/ui/glass.frag.qsb").as_uri()}"'))
    backdrop.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
    backdrop.setSource(QUrl.fromLocalFile(str(qml)))
    backdrop.setGeometry(QGuiApplication.primaryScreen().geometry())
    backdrop.show()

    def number(win):
        return objc.objc_object(c_void_p=int(win.winId())).window().windowNumber()

    def shoot(win, name):
        subprocess.run(["screencapture", "-x", "-o", "-l", str(number(win)), str(RAW / f"{name}.png")], check=True)
        print("captured", name)

    def scroll_to(view, text):  # scroll a QML Flickable so the item containing text is near the top
        root = view.rootObject()
        flick = next(f for f in root.findChildren(QQuickItem) if f.metaObject().className().startswith("QQuickFlickable"))
        for it in root.findChildren(QQuickItem):
            if it.property("text") == text:
                y = it.mapToItem(flick.property("contentItem"), 0, 0).y()
                flick.setProperty("contentY", max(0, min(y - 24, flick.property("contentHeight") - flick.height())))
                return

    source = cv2.imread(str(RAW / "source.png"))
    result = pipeline.analyze_detailed(source)
    steps = []

    def editor():
        ed = app.Editor(source, result["findings"], result["errors"])
        ed.show(); ed.raise_(); ed.activateWindow()
        return ed

    def editor_modes(ed):  # one box in each state (visible, blur, blackout), for the close-up
        for cat, mode in (("name", "none"), ("email", "blur")):
            f = next(f for f in result["findings"] if f["category"] == cat and f["box"][0] > 900)
            b = min(ed.scene.boxes(), key=lambda b: sum(abs(u - v) for u, v in zip(b.region(), f["box"])))
            b.mode = mode; b.update()

    def at(name, win, prep=None, wait=1800):
        steps.append((name, win, prep, wait))

    at("editor", editor)
    at("popover", lambda: (ui.toggle_popover(QRect()), ui.views["Popover"])[1])
    at("settings_kinds", lambda: (ui.show_settings(), ui.views["Settings"])[1],
       lambda v: scroll_to(v, "What to hide"))
    for step in (0, 3, 4, 5):
        at(f"onboarding_{step}", lambda: (ui.show_onboarding(), ui.views["Onboarding"])[1],
           lambda v, s=step: v.rootObject().go(s), wait=3200)

    def toast():
        t = app.Toast(); t.all_clear(); t.hide_later.stop()
        return t
    at("toast", toast, wait=900)

    def run(i=0):
        if i == len(steps):
            return q.quit()
        name, make, prep, wait = steps[i]
        win = make()
        if prep:
            prep(win)
        def done():
            shoot(win, name)
            if name == "editor":
                editor_modes(win)
                QTimer.singleShot(600, lambda: (shoot(win, "editor_modes"), win.close(), run(i + 1)))
                return
            (win.hide if hasattr(win, "hide") else win.close)()
            run(i + 1)
        QTimer.singleShot(wait, done)

    import redact
    cv2.imwrite(str(RAW / "redacted.png"), redact.redact(source, result["findings"]))
    QTimer.singleShot(1500, lambda: (shoot(backdrop, "backdrop"), run()))
    q.exec()


FONT = (ROOT / "app" / "assets" / "fonts").as_uri()
CSS = """
@font-face { font-family: Geist; src: url(%(f)s/Geist-Regular.ttf); font-weight: 400 }
@font-face { font-family: Geist; src: url(%(f)s/Geist-Medium.ttf); font-weight: 500 }
* { box-sizing: border-box; margin: 0 }
html, body { background: transparent }
body { font-family: Geist, -apple-system, sans-serif; color: #f1f0f8; -webkit-font-smoothing: antialiased }
.stage { position: relative; overflow: hidden; border-radius: 24px; background: #202129 url(%(raw)s/backdrop_c.png) center / cover }
.win { position: absolute; filter: drop-shadow(0 24px 48px rgba(8, 8, 20, .55)) drop-shadow(0 2px 6px rgba(8, 8, 20, .35)) }
.pill { position: absolute; font-size: 15px; font-weight: 500; padding: 7px 14px; border-radius: 99px;
        background: rgba(20, 21, 30, .55); border: 1px solid rgba(255, 255, 255, .14); backdrop-filter: blur(12px) }
.bar { position: absolute; left: 0; right: 0; top: 0; height: 34px; display: flex; align-items: center; justify-content: flex-end;
       gap: 18px; padding: 0 22px; font-size: 14px; background: rgba(16, 16, 24, .38); backdrop-filter: blur(20px) }
.dot { width: 16px; height: 16px; border-radius: 4px; background: rgba(255, 255, 255, .28) }
.logo { width: 26px; height: 22px; border-radius: 6px; display: flex; align-items: center; justify-content: center; background: rgba(255, 255, 255, .22) }
"""


def page(name, w, h, body):
    html = RAW / f"{name}.html"
    html.write_text(f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS % {"f": FONT, "raw": RAW.as_uri()}}'
                    f'</style></head><body><div class="stage" style="width:{w}px;height:{h}px">{body}</div></body></html>')
    chrome_png(html, OUT / f"{name}.png", w, h, dpr=1.5)  # GitHub shows them at most ~900 px wide
    print("wrote", OUT / f"{name}.png")


def img(name, **style):
    css = ";".join(f"{k.replace('_', '-')}:{v}" for k, v in style.items())
    return f'<img class="win" src="{(RAW / (name + ".png")).as_uri()}" style="{css}">'


def compose():
    from PIL import Image
    ed = Image.open(RAW / "editor_modes.png")  # close-up of the message with one box in each state
    W, H = ed.size
    ed.crop((int(W * .235), int(H * .352), int(W * .812), int(H * .462))).save(RAW / "editor_closeup.png")
    for name in ("source", "redacted"):  # the conversation only, not the empty channel below it
        im = Image.open(RAW / f"{name}.png")
        im.crop((int(im.width * .2), int(im.height * .085), im.width, int(im.height * .6))).save(RAW / f"{name}_top.png")
    im = Image.open(RAW / "settings_kinds.png")  # "What to hide" only, not the permissions below
    im.crop((0, 0, im.width, int(im.height * .615))).save(RAW / "settings_kinds_top.png")
    im = Image.open(RAW / "backdrop.png")  # without the backdrop window's title bar
    im.crop((0, 64, im.width, im.height)).save(RAW / "backdrop_c.png")
    logo = (ROOT / "brand" / "logo-mark.svg").as_uri()

    page("hero", 1280, 740,
         '<div class="bar"><span class="dot"></span><span class="dot"></span>'
         f'<span class="logo"><img src="{logo}" width="16"></span><span>Tue 10:46 AM</span></div>'
         + img("editor", left="40px", top="72px", width="880px")
         + img("popover", right="44px", top="44px", width="290px"))
    page("before-after", 1280, 1180,
         img("source_top", left="40px", top="72px", width="1200px", border_radius="12px")
         + img("redacted_top", left="40px", top="664px", width="1200px", border_radius="12px")
         + '<span class="pill" style="left:40px;top:22px">Before</span>'
         + '<span class="pill" style="left:40px;top:614px">After Veil · 13 items hidden</span>')
    cards = {  # name: (capture, width, extra style)
        "feature-editor": ("editor_closeup", "610px", {}),
        "feature-menubar": ("popover", "246px", {}),
        "feature-toast": ("toast", "440px", {}),
        "feature-kinds": ("settings_kinds_top", "430px", {}),
        "feature-practice": ("onboarding_3", "520px", {}),
        "feature-catches": ("onboarding_4", "520px", {}),
    }
    for name, (cap, width, extra) in cards.items():
        page(name, 640, 400, img(cap, left="50%", top="50%", width=width, transform="translate(-50%,-50%)",
                                 max_height="384px", object_fit="contain", **extra))


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    chrome_png(OUT / "source.html", RAW / "source.png", 1040, 660)
    if "--compose-only" not in sys.argv:
        capture_windows()
    compose()
