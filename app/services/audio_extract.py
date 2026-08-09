import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg


class AudioExtractError(Exception):
    pass


def _is_ready_wav(path: str) -> bool:
    """是否已经是 16kHz 单声道 16bit wav（Whisper 可直接使用）。"""
    try:
        with wave.open(path, "rb") as wf:
            return (
                wf.getframerate() == 16000
                and wf.getnchannels() == 1
                and wf.getsampwidth() == 2
            )
    except (wave.Error, OSError):
        return False


def extract_audio(video_path: str, out_wav: str) -> str:
    """将视频音频提取为 16kHz 单声道 wav；返回实际可用的 wav 路径。

    若输入本身就是 16kHz 单声道 wav，直接使用原文件不重新编码。
    """
    if Path(video_path).suffix.lower() == ".wav" and _is_ready_wav(video_path):
        return video_path
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg,
        "-y",
        "-i", video_path,
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        out_wav,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise AudioExtractError(f"音频提取失败: {proc.stderr[-800:]}")
    return out_wav


def wav_duration(wav_path: str) -> float:
    """读取 wav 时长（秒）。"""
    with wave.open(wav_path, "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
    return frames / rate if rate else 0.0


def build_wav_path(video_path: str) -> str:
    from app.config import ensure_work_dir

    stem = Path(video_path).stem
    return str(ensure_work_dir() / f"{stem}_audio.wav")
