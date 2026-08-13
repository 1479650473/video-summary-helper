"""支持作者对话框：展示微信/支付宝收款码 + GitHub Sponsors 链接。"""

import sys
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
)

from app import config

SPONSORS_URL = "https://github.com/1479650473"

_QR_MAX = QSize(300, 300)


def _resource(name: str) -> Path:
    """定位打包后（_MEIPASS/app/resources）或开发环境（app/resources）下的资源。"""
    bundled = Path(getattr(sys, "_MEIPASS", ""))
    if bundled.is_dir():
        return bundled / "app" / "resources" / name
    return Path(__file__).resolve().parent.parent / "resources" / name


def _qr_label(name: str, tip: str) -> QLabel:
    label = QLabel()
    label.setObjectName("qrLabel")
    label.setAlignment(Qt.AlignCenter)
    label.setMinimumSize(_QR_MAX)
    pm = QPixmap(str(_resource(name)))
    if not pm.isNull():
        label.setPixmap(pm.scaled(_QR_MAX, Qt.KeepAspectRatio, Qt.SmoothTransformation))
    else:
        label.setText(f"（未找到收款码图片 {name}）")
    tip_label = QLabel(tip)
    tip_label.setObjectName("muted")
    tip_label.setAlignment(Qt.AlignCenter)
    return label, tip_label


class SupportDialog(QDialog):
    """微信 / 支付宝收款码 + GitHub Sponsors。"""

    def __init__(self, parent=None, show_reminder: bool = False):
        super().__init__(parent)
        self.setWindowTitle("支持作者")
        self.setMinimumSize(440, 520)
        self.setAttribute(Qt.WA_DeleteOnClose)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 16)
        root.setSpacing(12)

        head = QLabel("如果这个工具帮到了你，欢迎打赏支持作者 \U0001F9E7")
        head.setAlignment(Qt.AlignCenter)
        head.setObjectName("headline")
        root.addWidget(head)

        tabs = QTabWidget()
        wx_label, wx_tip = _qr_label("wechat_qr.png", "微信扫一扫，赞赏支持")
        alipay_label, alipay_tip = _qr_label("alipay_qr.jpg", "打开支付宝，扫一扫支持")

        wx_page = QFrame()
        wx_page.setObjectName("qrPage")
        wl = QVBoxLayout(wx_page)
        wl.setContentsMargins(14, 14, 14, 10)
        wl.addWidget(wx_label)
        wl.addWidget(wx_tip)
        tabs.addTab(wx_page, "微信赞赏")

        alipay_page = QFrame()
        alipay_page.setObjectName("qrPage")
        al = QVBoxLayout(alipay_page)
        al.setContentsMargins(14, 14, 14, 10)
        al.addWidget(alipay_label)
        al.addWidget(alipay_tip)
        tabs.addTab(alipay_page, "支付宝")

        root.addWidget(tabs, 1)

        btn_sponsor = QPushButton("访问作者 GitHub 主页")
        btn_sponsor.setObjectName("sponsorBtn")
        btn_sponsor.clicked.connect(self._open_sponsors)
        root.addWidget(btn_sponsor)

        self.chk_reminder = QCheckBox("启动时不再自动弹出")
        self.chk_reminder.setObjectName("reminderCheck")
        self.chk_reminder.setVisible(show_reminder)
        self.chk_reminder.stateChanged.connect(self._on_reminder_state)
        root.addWidget(self.chk_reminder)
        self._reminder_off = False

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _on_reminder_state(self, state: int) -> None:
        self._reminder_off = bool(state)

    def reminder_off(self) -> bool:
        return self._reminder_off

    def _open_sponsors(self) -> None:
        QDesktopServices.openUrl(QUrl(SPONSORS_URL))


class AboutDialog(QDialog):
    """关于对话框：软件信息 + 支持作者入口。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("关于 视频内容总结助手")
        self.setMinimumWidth(440)
        self.setAttribute(Qt.WA_DeleteOnClose)

        from app.ui import icons

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 22, 28, 18)
        root.setSpacing(10)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(icons.make_app_icon().pixmap(72, 72))
        icon_lbl.setAlignment(Qt.AlignCenter)
        root.addWidget(icon_lbl)

        title = QLabel(f"<h3>视频内容总结助手 v{config.APP_VERSION}</h3>")
        title.setAlignment(Qt.AlignCenter)
        root.addWidget(title)

        desc = QLabel(
            "一款 Windows 桌面工具，用于视频 / 录音转字幕并 AI 生成总结。<br>"
            "本地 Whisper 模型语音识别，配合 DeepSeek 大模型生成结构化内容。"
        )
        desc.setObjectName("muted")
        desc.setWordWrap(True)
        desc.setAlignment(Qt.AlignCenter)
        root.addWidget(desc)

        tech = QLabel(
            "<b>核心技术：</b>faster-whisper (ASR) · DeepSeek V4 (LLM) · PySide6 (GUI)<br>"
            "<b>开源协议：</b>Apache License 2.0"
        )
        tech.setObjectName("muted")
        tech.setWordWrap(True)
        tech.setAlignment(Qt.AlignCenter)
        root.addWidget(tech)

        link = QLabel("<a href='https://github.com/1479650473/video-summary-helper'>GitHub 仓库</a>")
        link.setObjectName("muted")
        link.setAlignment(Qt.AlignCenter)
        link.setOpenExternalLinks(True)
        root.addWidget(link)

        btn_support = QPushButton("支持作者 \U0001F9E7")
        btn_support.clicked.connect(lambda: SupportDialog(self).exec())
        root.addWidget(btn_support)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)
