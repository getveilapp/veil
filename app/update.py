"""Once a day, ask GitHub for Veil's newest release. The request carries nothing about the user or their
screenshots; GitHub sees only the IP address, as with any web request. Off in Settings → "Check for updates".

Qt's network stack uses the system's TLS (Secure Transport, SChannel), so no certificate bundle is needed.
"""
import json
import re

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

API = "https://api.github.com/repos/getveilapp/veil/releases?per_page=20"
DAY_MS = 24 * 3600 * 1000


def parse(tag):
    """'v0.3.1' or 'v0.3.1-windows' -> (0, 3, 1); anything else (rc tags) -> None."""
    m = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)(?:-windows)?", tag)
    return tuple(map(int, m.groups())) if m else None


def newest(releases, current, windows):
    """(version, page URL) of a release newer than current for this platform, or None.
    Windows ships as 'vX.Y.Z-windows' pre-releases, macOS as plain 'vX.Y.Z' releases."""
    best = None
    for r in releases:
        tag = r.get("tag_name", "")
        v = parse(tag)
        if v and not r.get("draft") and tag.endswith("-windows") == windows and v > current and (not best or v > best[0]):
            best = (v, r["html_url"])
    return (".".join(map(str, best[0])), best[1]) if best else None


class Checker(QObject):
    found = Signal(str, str)  # version, release page

    def __init__(self, version, windows, enabled):
        super().__init__()
        self.current, self.windows, self.enabled = parse("v" + version), windows, enabled
        self.net = QNetworkAccessManager(self)
        self.timer = QTimer(self, interval=DAY_MS, timeout=self.check)
        self.timer.start()
        QTimer.singleShot(15_000, self.check)  # not during launch

    def check(self):
        if not self.enabled():
            return
        req = QNetworkRequest(QUrl(API))
        req.setRawHeader(b"User-Agent", b"Veil-update-check")  # GitHub's API requires one
        req.setRawHeader(b"Accept", b"application/vnd.github+json")
        reply = self.net.get(req)
        reply.finished.connect(lambda: self._done(reply))

    def _done(self, reply):
        reply.deleteLater()
        if reply.error() != QNetworkReply.NetworkError.NoError:
            return  # offline or rate-limited: try again tomorrow
        try:
            hit = newest(json.loads(bytes(reply.readAll())), self.current, self.windows)
        except (ValueError, TypeError, AttributeError, KeyError):
            return
        if hit:
            self.found.emit(*hit)


if __name__ == "__main__":
    rel = [{"tag_name": "v0.3.0", "html_url": "m30"}, {"tag_name": "v0.3.1-windows", "html_url": "w31"},
           {"tag_name": "v0.4.0", "html_url": "m40", "draft": True}, {"tag_name": "v0.3.2-rc1", "html_url": "rc"},
           {"tag_name": "v0.3.10", "html_url": "m310"}, {"tag_name": "v0.3.9", "html_url": "m39"}]
    assert newest(rel, (0, 3, 0), windows=False) == ("0.3.10", "m310")  # numeric, not string, order
    assert newest(rel, (0, 3, 0), windows=True) == ("0.3.1", "w31")
    assert newest(rel, (0, 3, 10), windows=False) is None
    assert parse("v0.3.0-rc1") is None
    print("ok")
