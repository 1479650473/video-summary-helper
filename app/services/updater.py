"""自动更新检查：查询 GitHub Releases 最新版本，网络失败静默。"""

import json

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from app import config

_API_URL = f"{config.REPO_URL}/releases/latest"
RELEASE_URL = f"{config.REPO_URL}/releases"


def parse_version(tag: str) -> tuple:
    return tuple(int(x) for x in tag.lstrip("vV").split("."))


def is_newer(tag: str, current: str) -> bool:
    try:
        return parse_version(tag) > parse_version(current)
    except ValueError:
        return False


class UpdateChecker(QObject):
    """异步检查 GitHub 最新 Release。失败时 checked 携带 success=False，不单独报错。"""

    update_found = Signal(str)
    checked = Signal(bool, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._nam = QNetworkAccessManager(self)
        self._nam.finished.connect(self._on_finished)

    def start(self) -> None:
        req = QNetworkRequest(QUrl(_API_URL))
        req.setRawHeader(b"Accept", b"application/vnd.github+json")
        req.setRawHeader(b"User-Agent", b"VideoSummaryHelper")
        req.setTransferTimeout(15000)
        self._nam.get(req)

    def _on_finished(self, reply: QNetworkReply) -> None:
        reply.deleteLater()
        if reply.error() != QNetworkReply.NoError:
            self.checked.emit(False, "")
            return
        try:
            info = json.loads(bytes(reply.readAll()).decode("utf-8"))
            tag = str(info.get("tag_name", "")).strip()
        except (ValueError, UnicodeDecodeError, AttributeError):
            self.checked.emit(False, "")
            return
        if is_newer(tag, config.APP_VERSION):
            self.update_found.emit(tag)
        else:
            self.checked.emit(True, tag)
