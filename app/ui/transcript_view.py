from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSlider,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from app.models import Segment
from app.ui.icons import player_icons
from app.ui.styles import get_palette


def format_ts(seconds: float) -> str:
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"


class TranscriptView(QWidget):
    """视频播放 + 字幕同步高亮 + 双击编辑。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.segments: list[Segment] = []
        self._syncing = False
        self._player = QMediaPlayer(self)
        self._audio = QAudioOutput(self)
        self._player.setAudioOutput(self._audio)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        splitter = QSplitter(Qt.Horizontal)

        left = QWidget()
        vbox = QVBoxLayout(left)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(8)
        self.video = QVideoWidget()
        self.video.setMinimumHeight(220)
        vbox.addWidget(self.video)

        # ── 控制条 ──
        controls = QHBoxLayout()
        controls.setSpacing(6)

        self.btn_rewind = QPushButton()
        self.btn_rewind.setObjectName("controlBtn")
        self.btn_rewind.setFixedWidth(44)
        self.btn_rewind.setToolTip("后退 5 秒")
        self.btn_rewind.clicked.connect(lambda: self._skip(-5))

        self.btn_play = QPushButton("播放")
        self.btn_play.setObjectName("primaryBtn")
        self.btn_play.setMinimumWidth(104)
        self.btn_play.clicked.connect(self.toggle_play)

        self.btn_forward = QPushButton()
        self.btn_forward.setObjectName("controlBtn")
        self.btn_forward.setFixedWidth(44)
        self.btn_forward.setToolTip("前进 5 秒")
        self.btn_forward.clicked.connect(lambda: self._skip(5))

        controls.addWidget(self.btn_rewind)
        controls.addWidget(self.btn_play)
        controls.addWidget(self.btn_forward)

        self.lbl_time = QLabel("00:00 / 00:00")
        self.lbl_time.setObjectName("muted")
        self.lbl_time.setMinimumWidth(92)
        self.lbl_time.setAlignment(Qt.AlignCenter)
        self.seek_bar = QSlider(Qt.Horizontal)
        self.seek_bar.setRange(0, 1000)
        self.seek_bar.sliderMoved.connect(self._on_seek)
        controls.addWidget(self.seek_bar, 1)
        controls.addWidget(self.lbl_time)

        self.lbl_vol = QLabel()
        self.lbl_vol.setToolTip("音量")
        controls.addWidget(self.lbl_vol)
        self.vol_slider = QSlider(Qt.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(80)
        self.vol_slider.setFixedWidth(80)
        self.vol_slider.valueChanged.connect(lambda v: self._audio.setVolume(v / 100))
        self._audio.setVolume(0.8)
        controls.addWidget(self.vol_slider)

        self.speed_combo = QComboBox()
        self.speed_combo.addItems(["1x", "0.5x", "0.75x", "1.25x", "1.5x", "2x"])
        self.speed_combo.setCurrentIndex(0)
        self.speed_combo.setFixedWidth(76)
        self.speed_combo.currentTextChanged.connect(
            lambda t: self._player.setPlaybackRate(float(t.replace("x", "")))
        )
        controls.addWidget(self.speed_combo)

        vbox.addLayout(controls)

        self.lbl_play_hint = QLabel("导入视频并完成转写后，可在此播放并对照字幕")
        self.lbl_play_hint.setObjectName("muted")
        vbox.addWidget(self.lbl_play_hint)
        splitter.addWidget(left)

        # ── 字幕列表 ──
        self.list = QListWidget()
        self.list.setFont(QFont("Microsoft YaHei", 10))
        self.list.setTextElideMode(Qt.ElideRight)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.itemClicked.connect(self._on_item_clicked)
        self.list.itemDoubleClicked.connect(self._on_item_edited)
        splitter.addWidget(self.list)
        splitter.setSizes([520, 380])

        layout.addWidget(splitter)

        self._player.positionChanged.connect(self._on_position)
        self._player.durationChanged.connect(self._on_duration)
        self._player.playbackStateChanged.connect(self._on_state)

        self._setup_shortcuts()
        self.refresh_icons()

    # ── 播放快捷键 ──
    def _setup_shortcuts(self) -> None:
        QShortcut(QKeySequence(Qt.Key_Space), self, self.toggle_play)
        QShortcut(QKeySequence(Qt.Key_Left), self, lambda: self._skip(-5))
        QShortcut(QKeySequence(Qt.Key_Right), self, lambda: self._skip(5))
        QShortcut(QKeySequence(Qt.Key_Up), self, self._vol_up)
        QShortcut(QKeySequence(Qt.Key_Down), self, self._vol_down)

    def _vol_up(self) -> None:
        self.vol_slider.setValue(min(self.vol_slider.value() + 5, 100))

    def _vol_down(self) -> None:
        self.vol_slider.setValue(max(self.vol_slider.value() - 5, 0))

    def seek_to(self, sec: float) -> None:
        """跳转到指定秒数并播放（供总结卡片时间段跳转）。"""
        if self._player.duration() <= 0:
            return
        pos = max(0, min(int(sec * 1000), self._player.duration()))
        self._player.setPosition(pos)
        self._player.play()

    # ── 图标/主题 ──
    def refresh_icons(self) -> None:
        ic = player_icons(get_palette())
        self.btn_rewind.setIcon(ic["back"])
        self.btn_forward.setIcon(ic["fwd"])
        self.lbl_vol.setPixmap(ic["volume"].pixmap(17, 17))
        self.btn_play.setIcon(ic["play"])

    # ── 播放 ──
    def load_video(self, video_path: str) -> None:
        self._player.setSource(QUrl.fromLocalFile(video_path))
        self.lbl_play_hint.setText("")
        self.video.show()

    def set_segments(self, segments: list[Segment]) -> None:
        self.segments = segments
        self.list.clear()
        for seg in segments:
            item = QListWidgetItem(f"[{format_ts(seg.start)}] {seg.text}")
            item.setData(Qt.UserRole, seg)
            self.list.addItem(item)

    def clear_video(self) -> None:
        self._player.stop()
        self._player.setSource(QUrl())

    def refresh_highlight(self) -> None:
        self._highlight_current(self._player.position() / 1000)

    def toggle_play(self) -> None:
        from PySide6.QtWidgets import QAbstractItemView

        if self.list.state() == QAbstractItemView.EditingState:
            return
        if self._player.playbackState() == QMediaPlayer.PlayingState:
            self._player.pause()
        else:
            self._player.play()

    def _skip(self, secs: float) -> None:
        pos = self._player.position() + int(secs * 1000)
        dur = self._player.duration()
        if dur > 0:
            pos = max(0, min(pos, dur))
            self._player.setPosition(pos)

    def _on_seek(self, value: int) -> None:
        if self._player.duration() > 0:
            self._player.setPosition(int(value / 1000 * self._player.duration()))

    def _on_duration(self, duration: int) -> None:
        self.lbl_time.setText(
            f"{format_ts(self._player.position() / 1000)} / {format_ts(duration / 1000)}"
        )

    def _on_position(self, pos: int) -> None:
        dur = self._player.duration()
        if dur > 0:
            self.seek_bar.blockSignals(True)
            self.seek_bar.setValue(int(pos / dur * 1000))
            self.seek_bar.blockSignals(False)
        self.lbl_time.setText(f"{format_ts(pos / 1000)} / {format_ts(dur / 1000)}")
        self._highlight_current(pos / 1000)

    def _on_state(self, state) -> None:
        playing = state == QMediaPlayer.PlayingState
        self.btn_play.setText("暂停" if playing else "播放")
        ic = player_icons(get_palette())
        self.btn_play.setIcon(ic["pause"] if playing else ic["play"])

    # ── 字幕高亮 ──
    def _highlight_current(self, pos_sec: float) -> None:
        if not self.segments or self._syncing:
            return
        idx = -1
        for i, seg in enumerate(self.segments):
            if seg.start <= pos_sec < seg.end:
                idx = i
                break
        if idx < 0:
            return
        if self.list.currentRow() != idx:
            self.list.setCurrentRow(idx)
            self.list.scrollToItem(item=self.list.item(idx))

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        seg: Segment = item.data(Qt.UserRole)
        if seg:
            self._syncing = True
            self._player.setPosition(int(seg.start * 1000))
            self._player.play()
            self._syncing = False

    def _on_item_edited(self, item: QListWidgetItem) -> None:
        seg: Segment = item.data(Qt.UserRole)
        if not seg:
            return
        item.setFlags(item.flags() | Qt.ItemIsEditable)
        self.list.editItem(item)
        raw = item.text()
        bracket = raw.find("]")
        if bracket >= 0:
            text = raw[bracket + 1:].strip()
        else:
            text = raw.strip()
        seg.text = text
