from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QFont
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (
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

CURRENT_ROW_STYLE = "background: #FFF3C4;"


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
        self.video = QVideoWidget()
        self.video.setMinimumHeight(220)
        vbox.addWidget(self.video)

        controls = QHBoxLayout()
        self.btn_play = QPushButton("播放")
        self.btn_play.clicked.connect(self.toggle_play)
        self.btn_stop = QPushButton("停止")
        self.btn_stop.clicked.connect(self._player.stop)
        self.lbl_time = QLabel("00:00 / 00:00")
        self.seek_bar = QSlider(Qt.Horizontal)
        self.seek_bar.setRange(0, 1000)
        self.seek_bar.sliderMoved.connect(self._on_seek)
        controls.addWidget(self.btn_play)
        controls.addWidget(self.btn_stop)
        controls.addWidget(self.seek_bar)
        controls.addWidget(self.lbl_time)
        vbox.addLayout(controls)

        self.lbl_play_hint = QLabel("导入视频并完成转写后，可在此播放并对照字幕")
        self.lbl_play_hint.setStyleSheet("color: gray;")
        vbox.addWidget(self.lbl_play_hint)
        splitter.addWidget(left)

        self.list = QListWidget()
        self.list.setFont(QFont("Microsoft YaHei", 10))
        self.list.itemClicked.connect(self._on_item_clicked)
        self.list.itemDoubleClicked.connect(self._on_item_edited)
        splitter.addWidget(self.list)
        splitter.setSizes([520, 380])

        layout.addWidget(splitter)

        self._player.positionChanged.connect(self._on_position)
        self._player.durationChanged.connect(self._on_duration)
        self._player.playbackStateChanged.connect(self._on_state)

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

    def toggle_play(self) -> None:
        if self._player.playbackState() == QMediaPlayer.PlayingState:
            self._player.pause()
        else:
            self._player.play()

    def _on_seek(self, value: int) -> None:
        if self._player.duration() > 0:
            self._player.setPosition(int(value / 1000 * self._player.duration()))

    def _on_duration(self, duration: int) -> None:
        self.lbl_time.setText(f"{format_ts(self._player.position() / 1000)} / {format_ts(duration / 1000)}")

    def _on_position(self, pos: int) -> None:
        if self._player.duration() > 0:
            self.seek_bar.blockSignals(True)
            self.seek_bar.setValue(int(pos / self._player.duration() * 1000))
            self.seek_bar.blockSignals(False)
        self.lbl_time.setText(f"{format_ts(pos / 1000)} / {format_ts(self._player.duration() / 1000)}")
        self._highlight_current(pos / 1000)

    def _on_state(self, state) -> None:
        self.btn_play.setText("暂停" if state == QMediaPlayer.PlayingState else "播放")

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
        for row in range(self.list.count()):
            item = self.list.item(row)
            item.setData(Qt.BackgroundRole, None)
            item.setData(Qt.ForegroundRole, None)
        item = self.list.item(idx)
        item.setData(Qt.BackgroundRole, QColor("#1F4E79"))
        item.setData(Qt.ForegroundRole, QColor("#FFFFFF"))
        if self.list.currentRow() != idx:
            self.list.setCurrentRow(idx)
            self.list.scrollToItem(item)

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
        text = item.text()
        if "]" in text:
            text = text.split("]", 1)[1].strip()
        seg.text = text
