from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from app.models import ReviewItem
from app.services.summarizer import MODES, DEFAULT_MODE

PRIORITY_COLORS = {"高": "#E53935", "中": "#FB8C00", "低": "#43A047"}


class _ItemCard(QFrame):
    def __init__(self, index: int, item: ReviewItem, labels: dict, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.StyledPanel)
        self.setStyleSheet(
            "QFrame { border: 1px solid #D0D0D0; border-radius: 8px; background: white; }"
        )
        vbox = QVBoxLayout(self)
        vbox.setContentsMargins(12, 10, 12, 10)

        top = QHBoxLayout()
        title = QLabel(f"{index}. {item.title}")
        title.setStyleSheet("font-size: 14px; font-weight: bold; border: none;")
        title.setWordWrap(True)
        badge = QLabel(item.priority)
        badge.setStyleSheet(
            f"border: none; border-radius: 8px; padding: 2px 10px; color: white; "
            f"background: {PRIORITY_COLORS.get(item.priority, '#666666')}; font-size: 12px;"
        )
        badge.setAlignment(Qt.AlignCenter)
        top.addWidget(title, 1)
        top.addWidget(badge, 0)
        vbox.addLayout(top)

        if item.time_range:
            time_lbl = QLabel(f"{labels['time']}：{item.time_range}")
            time_lbl.setStyleSheet("border: none; color: #555; font-size: 12px;")
            vbox.addWidget(time_lbl)

        if item.problem:
            problem = QLabel(f"{labels['desc']}：{item.problem}")
            problem.setWordWrap(True)
            problem.setStyleSheet("border: none;")
            vbox.addWidget(problem)

        if item.suggestion:
            sugg = QLabel(f"{labels['action']}：{item.suggestion}")
            sugg.setWordWrap(True)
            sugg.setStyleSheet("border: none; color: #1565C0;")
            vbox.addWidget(sugg)


class SummaryView(QWidget):
    request_summarize = Signal()
    request_followup = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.labels: dict = MODES[DEFAULT_MODE]["labels"]
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        top = QHBoxLayout()
        self.btn_summarize = QPushButton("生成修改意见（AI 总结）")
        self.btn_summarize.setMinimumHeight(34)
        self.btn_summarize.clicked.connect(self.request_summarize)
        self.lbl_count = QLabel("尚未生成")
        self.lbl_count.setStyleSheet("color: gray;")
        top.addWidget(self.btn_summarize)
        top.addWidget(self.lbl_count, 1)
        layout.addLayout(top)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.cards_host = QWidget()
        self.cards_layout = QVBoxLayout(self.cards_host)
        self.cards_layout.setAlignment(Qt.AlignTop)
        self.scroll.setWidget(self.cards_host)
        layout.addWidget(self.scroll, 2)

        followup = QFrame()
        followup.setFrameShape(QFrame.StyledPanel)
        fv = QVBoxLayout(followup)
        fv.setContentsMargins(8, 8, 8, 8)
        fv.addWidget(QLabel("追问（基于视频内容继续提问）"))
        self.chat = QTextBrowser()
        self.chat.setOpenExternalLinks(False)
        self.chat.setFont(QFont("Microsoft YaHei", 10))
        self.chat.setMinimumHeight(130)
        fv.addWidget(self.chat)
        input_row = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("例：第三条意见具体指论文哪一部分？开头还有别的问题吗？")
        self.input.returnPressed.connect(self._send)
        self.btn_send = QPushButton("发送")
        self.btn_send.clicked.connect(self._send)
        input_row.addWidget(self.input, 1)
        input_row.addWidget(self.btn_send)
        fv.addLayout(input_row)
        layout.addWidget(followup, 1)

        self.set_ready(False)

    def set_ready(self, ready: bool) -> None:
        """是否有转写结果，控制按钮可用性。"""
        self.btn_summarize.setEnabled(ready)
        self.input.setEnabled(False)
        self.btn_send.setEnabled(False)

    def set_summarizing(self, busy: bool) -> None:
        self.btn_summarize.setEnabled(not busy)
        if busy:
            self.lbl_count.setText("AI 分析中，请稍候…")

    def show_items(self, items: list[ReviewItem], labels: dict | None = None) -> None:
        if labels:
            self.labels = labels
        while self.cards_layout.count():
            child = self.cards_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        if not items:
            self.lbl_count.setText("未提炼出内容，可检查字幕后重试")
            return
        for i, it in enumerate(items, 1):
            self.cards_layout.addWidget(_ItemCard(i, it, self.labels))
        self.lbl_count.setText(f"共 {len(items)} 条内容")

    def set_followup_ready(self, ready: bool) -> None:
        self.input.setEnabled(ready)
        self.btn_send.setEnabled(ready)

    def _send(self) -> None:
        question = self.input.text().strip()
        if not question:
            return
        self.chat.append(f"<b>我：</b>{question}")
        self.input.clear()
        self.set_followup_ready(False)
        self.request_followup.emit(question)

    def append_answer(self, answer: str) -> None:
        self.chat.append(f"<b>AI：</b>{answer}")
        self.set_followup_ready(True)
