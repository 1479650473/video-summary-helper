import re

from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.models import ReviewItem
from app.services.summarizer import MODES, DEFAULT_MODE
from app.ui.styles import current_theme, get_palette

_PRIORITY_DARK = {"高": "#F87171", "中": "#FBBF24", "低": "#4ADE80"}
_PRIORITY_LIGHT = {"高": "#DC2626", "中": "#B45309", "低": "#15803D"}


def parse_time_range(text: str) -> float:
    """'12:30 - 15:00' → 750.0（秒）；解析失败返回 0。"""
    m = re.match(r"\s*(\d+):(\d{2})", text.strip())
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    return 0.0


def _badge_qss(text: str) -> str:
    palette = _PRIORITY_DARK if current_theme() == "dark" else _PRIORITY_LIGHT
    c = palette.get(text, "#97A1B5")
    return (
        "border: 1px solid transparent; border-radius: 8px; padding: 1px 10px; "
        f"color: {c}; background: {c}2E; border-color: {c}; font-size: 12px; font-weight: 600;"
    )


class _ItemCard(QFrame):
    """总结条目卡片：顶部蓝紫渐变条 + 半透明优先级徽章 + 可点击时间段。"""

    seek = Signal(float)

    def __init__(self, index: int, item: ReviewItem, labels: dict, parent=None):
        super().__init__(parent)
        self.setObjectName("cardFrame")

        vbox = QVBoxLayout(self)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(0)

        accent = QFrame()
        accent.setObjectName("cardAccent")
        vbox.addWidget(accent)

        body = QWidget()
        bv = QVBoxLayout(body)
        bv.setContentsMargins(14, 10, 14, 12)
        bv.setSpacing(6)

        pal = get_palette()
        top = QHBoxLayout()
        title = QLabel(f"{index}. {item.title}")
        title.setStyleSheet("font-size: 14px; font-weight: bold;")
        title.setWordWrap(True)
        badge = QLabel(item.priority)
        badge.setStyleSheet(_badge_qss(item.priority))
        badge.setAlignment(Qt.AlignCenter)
        badge.setFixedHeight(22)
        top.addWidget(title, 1)
        top.addWidget(badge, 0)
        bv.addLayout(top)

        if item.time_range:
            btn_time = QPushButton(f"\u25B6  {labels['time']}：{item.time_range}")
            btn_time.setObjectName("timeLinkBtn")
            btn_time.setCursor(Qt.PointingHandCursor)
            btn_time.setToolTip("点击跳转到字幕页并播放该时间段")
            btn_time.clicked.connect(
                lambda: self.seek.emit(parse_time_range(item.time_range))
            )
            bv.addWidget(btn_time, 0, Qt.AlignLeft)

        if item.problem:
            problem = QLabel(f"{labels['desc']}：{item.problem}")
            problem.setWordWrap(True)
            bv.addWidget(problem)

        if item.suggestion:
            sugg = QLabel(f"{labels['action']}：{item.suggestion}")
            sugg.setWordWrap(True)
            sugg.setStyleSheet(f"color: {pal['primary']};")
            bv.addWidget(sugg)

        vbox.addWidget(body, 1)


class SummaryView(QWidget):
    request_summarize = Signal()
    request_followup = Signal(str)
    seek_requested = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.labels: dict = MODES[DEFAULT_MODE]["labels"]
        self._thinking_outer = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        # ── 顶部操作行 ──
        top = QHBoxLayout()
        self.btn_summarize = QPushButton("生成修改意见（AI 总结）")
        self.btn_summarize.setMinimumHeight(38)
        self.btn_summarize.setMinimumWidth(220)
        self.btn_summarize.clicked.connect(self.request_summarize)
        self.lbl_count = QLabel("尚未生成")
        self.lbl_count.setObjectName("muted")
        top.addWidget(self.btn_summarize)
        top.addWidget(self.lbl_count, 1)
        layout.addLayout(top)

        # ── 卡片区 ──
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.cards_host = QWidget()
        self.cards_layout = QVBoxLayout(self.cards_host)
        self.cards_layout.setAlignment(Qt.AlignTop)
        self.cards_layout.setSpacing(10)
        self.scroll.setWidget(self.cards_host)

        self.empty_state = QLabel("")
        self.empty_state.setObjectName("emptyHint")
        self.empty_state.setAlignment(Qt.AlignCenter)
        self.empty_state.setWordWrap(True)

        self.scroll_container = QWidget()
        sc_layout = QVBoxLayout(self.scroll_container)
        sc_layout.setContentsMargins(0, 0, 0, 0)
        sc_layout.addWidget(self.scroll)
        sc_layout.addWidget(self.empty_state, 1)
        layout.addWidget(self.scroll_container, 2)

        # ── 追问区（气泡对话）──
        chat_panel = QFrame()
        chat_panel.setObjectName("chatPanel")
        cv = QVBoxLayout(chat_panel)
        cv.setContentsMargins(12, 10, 12, 10)
        cv.setSpacing(8)

        chat_header = QHBoxLayout()
        chat_title = QLabel("追问")
        chat_title.setStyleSheet("font-size: 13px; font-weight: 600;")
        chat_hint = QLabel("基于视频内容继续提问")
        chat_hint.setObjectName("muted")
        chat_header.addWidget(chat_title)
        chat_header.addWidget(chat_hint)
        chat_header.addStretch(1)
        cv.addLayout(chat_header)

        self.chat_scroll = QScrollArea()
        self.chat_scroll.setWidgetResizable(True)
        self.chat_scroll.setMinimumHeight(120)
        self.chat_host = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_host)
        self.chat_layout.setAlignment(Qt.AlignTop)
        self.chat_layout.setSpacing(8)
        self.chat_scroll.setWidget(self.chat_host)
        cv.addWidget(self.chat_scroll, 1)

        input_row = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("例：第三条意见具体指论文哪一部分？开头还有别的问题吗？")
        self.input.returnPressed.connect(self._send)
        self.btn_send = QPushButton("发送")
        self.btn_send.setMinimumWidth(88)
        self.btn_send.clicked.connect(self._send)
        input_row.addWidget(self.input, 1)
        input_row.addWidget(self.btn_send)
        cv.addLayout(input_row)
        layout.addWidget(chat_panel, 1)

        self._loading_timer = QTimer(self)
        self._loading_timer.timeout.connect(self._tick_loading)
        self._loading_dots = 0

        self.set_ready(False)

    # ── 状态控制 ──
    def set_ready(self, ready: bool) -> None:
        self.btn_summarize.setEnabled(ready)
        if not ready:
            self.input.setEnabled(False)
            self.btn_send.setEnabled(False)

    def set_summarizing(self, busy: bool) -> None:
        self.btn_summarize.setEnabled(not busy)
        if busy:
            self._loading_dots = 0
            self._loading_timer.start(400)
        else:
            self._loading_timer.stop()
            self.lbl_count.setText("")

    def _tick_loading(self) -> None:
        self._loading_dots = (self._loading_dots + 1) % 4
        self.lbl_count.setText(f"AI 分析中{'.' * self._loading_dots}")

    # ── 卡片 ──
    def show_items(self, items: list[ReviewItem], labels: dict | None = None) -> None:
        if labels:
            self.labels = labels
        while self.cards_layout.count():
            child = self.cards_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        if not items:
            self.scroll.setVisible(False)
            self.empty_state.setText("未提炼出内容\n可检查字幕后重试，或尝试更换总结模式")
            self.empty_state.setVisible(True)
            return
        self.scroll.setVisible(True)
        self.empty_state.setVisible(False)
        for i, it in enumerate(items, 1):
            card = _ItemCard(i, it, self.labels)
            card.seek.connect(self.seek_requested.emit)
            self.cards_layout.addWidget(card)
        self.lbl_count.setText(f"共 {len(items)} 条内容")

    # ── 气泡对话 ──
    def clear_chat(self) -> None:
        self._hide_thinking()
        while self.chat_layout.count():
            child = self.chat_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

    def add_message(self, role: str, content: str) -> None:
        """添加一条气泡消息，role: 'user'（右对齐蓝泡）或 'assistant'（左对齐灰泡）。"""
        outer = QWidget()
        h = QHBoxLayout(outer)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        bubble = QFrame()
        bubble.setObjectName("bubbleUser" if role == "user" else "bubbleAi")
        bubble.setMaximumWidth(560)
        bl = QHBoxLayout(bubble)
        bl.setContentsMargins(12, 9, 12, 9)
        bl.setSpacing(0)
        lbl = QLabel(content)
        lbl.setWordWrap(True)
        lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        bl.addWidget(lbl)

        if role == "user":
            h.addStretch(1)
            h.addWidget(bubble)
        else:
            h.addWidget(bubble)
            h.addStretch(1)
        self.chat_layout.addWidget(outer)
        self._scroll_chat_to_bottom()

    def _scroll_chat_to_bottom(self) -> None:
        QTimer.singleShot(0, self._do_scroll_chat)

    def _do_scroll_chat(self) -> None:
        vsb = self.chat_scroll.verticalScrollBar()
        vsb.setValue(vsb.maximum())

    def _hide_thinking(self) -> None:
        if self._thinking_outer is not None:
            self._thinking_outer.deleteLater()
            self._thinking_outer = None

    def set_followup_ready(self, ready: bool) -> None:
        self.input.setEnabled(ready)
        self.btn_send.setEnabled(ready)

    def _send(self) -> None:
        question = self.input.text().strip()
        if not question:
            return
        self.add_message("user", question)
        self.input.clear()
        self.set_followup_ready(False)

        outer = QWidget()
        h = QHBoxLayout(outer)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        bubble = QFrame()
        bubble.setObjectName("bubbleThinking")
        bubble.setMaximumWidth(560)
        bl = QHBoxLayout(bubble)
        bl.setContentsMargins(12, 9, 12, 9)
        lbl = QLabel("AI 正在思考\u2026")
        lbl.setStyleSheet("background: transparent;")
        bl.addWidget(lbl)
        h.addWidget(bubble)
        h.addStretch(1)
        self.chat_layout.addWidget(outer)
        self._thinking_outer = outer
        self._scroll_chat_to_bottom()

        self.request_followup.emit(question)

    def append_answer(self, answer: str) -> None:
        self._hide_thinking()
        self.add_message("assistant", answer)
        self.set_followup_ready(True)
