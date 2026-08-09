from PySide6.QtCore import QThread, Signal

from app.services import audio_extract, asr, playback, summarizer


class TranscribeWorker(QThread):
    progress = Signal(int, str)
    done = Signal(object)
    error = Signal(str)

    def __init__(self, video_path: str, settings: dict, parent=None):
        super().__init__(parent)
        self.video_path = video_path
        self.settings = settings

    def run(self):
        try:
            self.progress.emit(0, "正在提取音频…")
            wav_path = audio_extract.build_wav_path(self.video_path)
            wav_path = audio_extract.extract_audio(self.video_path, wav_path)
            result = asr.transcribe(
                wav_path,
                model_size=self.settings["whisper_model"],
                language=self.settings["language"] or None,
                progress_cb=lambda p, m: self.progress.emit(p, m),
            )
            self.done.emit((wav_path, result))
        except Exception as e:  # noqa: BLE001
            self.error.emit(str(e))


class SummarizeWorker(QThread):
    progress = Signal(int, str)
    done = Signal(object)
    error = Signal(str)

    def __init__(self, transcript_text: str, settings: dict, parent=None):
        super().__init__(parent)
        self.transcript_text = transcript_text
        self.settings = settings

    def run(self):
        try:
            items = summarizer.summarize(
                self.transcript_text,
                self.settings,
                progress_cb=lambda p, m: self.progress.emit(p, m),
            )
            self.done.emit(items)
        except Exception as e:  # noqa: BLE001
            self.error.emit(str(e))


class FollowUpWorker(QThread):
    done = Signal(str)
    error = Signal(str)

    def __init__(self, transcript_text, items, history, question, settings, parent=None):
        super().__init__(parent)
        self.transcript_text = transcript_text
        self.items = items
        self.history = history
        self.question = question
        self.settings = settings

    def run(self):
        try:
            answer = summarizer.ask_followup(
                self.transcript_text,
                self.items,
                self.history,
                self.question,
                self.settings,
            )
            self.done.emit(answer)
        except Exception as e:  # noqa: BLE001
            self.error.emit(str(e))


class PlaybackWorker(QThread):
    """检测视频编码，不兼容时转码为 h264 副本，输出可播放路径。"""

    progress = Signal(str)
    done = Signal(str)

    def __init__(self, video_path: str, parent=None):
        super().__init__(parent)
        self.video_path = video_path

    def run(self):
        try:
            path, _ = playback.prepare_playback(
                self.video_path, progress_cb=lambda m: self.progress.emit(m)
            )
            self.done.emit(path)
        except Exception:  # noqa: BLE001
            self.done.emit(self.video_path)
