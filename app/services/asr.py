import threading
from typing import Callable, Optional

from faster_whisper import WhisperModel

from app.models import Segment, TranscriptResult
from app.services.model_download import ensure_model

_model_cache: dict[str, WhisperModel] = {}
_model_lock = threading.Lock()


def get_model(size: str, progress_cb: Optional[Callable[[int, str], None]] = None) -> WhisperModel:
    """获取（首次使用时自动下载并）缓存 Whisper 模型，模型存于本地 work/models。"""
    with _model_lock:
        if size in _model_cache:
            return _model_cache[size]
        model_dir = ensure_model(size, progress_cb)
        model = WhisperModel(model_dir, device="cpu", compute_type="int8")
        _model_cache[size] = model
        return model


def transcribe(
    wav_path: str,
    model_size: str,
    language: Optional[str] = "zh",
    progress_cb: Optional[Callable[[int, str], None]] = None,
) -> TranscriptResult:
    """转写 wav，progress_cb(percent, message) 用于界面进度展示。"""
    from app.services.audio_extract import wav_duration

    if progress_cb:
        progress_cb(1, "正在准备语音识别模型…")
    model = get_model(model_size, progress_cb)
    duration = wav_duration(wav_path)
    if progress_cb:
        progress_cb(2, "开始转写…")

    segments_iter, info = model.transcribe(
        wav_path,
        language=language,
        vad_filter=True,
        beam_size=5,
    )

    segments: list[Segment] = []
    for seg in segments_iter:
        segments.append(Segment(start=seg.start, end=seg.end, text=seg.text.strip()))
        if progress_cb and duration > 0:
            pct = min(99, 2 + int(seg.end / duration * 97))
            progress_cb(pct, f"转写中 {seg.end:.0f}s / {duration:.0f}s")

    if progress_cb:
        progress_cb(100, "转写完成")
    return TranscriptResult(language=info.language, duration=duration, segments=segments)
