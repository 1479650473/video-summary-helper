import re
import subprocess
from pathlib import Path
from typing import Callable, Optional

import imageio_ffmpeg

from app.config import ensure_work_dir

NO_VIDEO_SUFFIXES = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus"}
COMPAT_CODECS = {
    "h264",
    "mpeg4",
    "vp8",
    "wmv3",
    "mjpeg",
    "flv1",
    "msmpeg4",
    "msmpeg4v3",
    "vc1",
}


def detect_video_codec(video_path: str) -> Optional[str]:
    """用 ffmpeg 检测视频流编码（解析 stderr 的 Video: 行）。"""
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    proc = subprocess.run(
        [ffmpeg, "-i", video_path],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    for line in proc.stderr.splitlines():
        m = re.search(r"Video:\s*([a-z0-9_]+)", line)
        if m:
            return m.group(1).lower()
    return None


def transcode_for_playback(src: str, dst: str) -> None:
    """转码为系统播放器通用的 h264/aac mp4。"""
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg,
        "-y",
        "-i", src,
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-movflags", "+faststart",
        dst,
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"视频转码失败: {proc.stderr[-500:]}")


def prepare_playback(
    video_path: str,
    progress_cb: Optional[Callable[[str], None]] = None,
) -> tuple[str, bool]:
    """返回 (可播放路径, 是否经过转码)。音频文件或兼容编码直接返回原文件。"""
    if Path(video_path).suffix.lower() in NO_VIDEO_SUFFIXES:
        return video_path, False
    try:
        codec = detect_video_codec(video_path)
    except Exception:  # noqa: BLE001
        codec = None
    if codec is None or codec in COMPAT_CODECS:
        return video_path, False

    stem = Path(video_path).stem
    play_path = ensure_work_dir() / f"{stem}_play.mp4"
    if play_path.exists():
        return str(play_path), True
    if progress_cb:
        progress_cb("正在转换视频用于播放（仅首次，不兼容编码需转码）…")
    transcode_for_playback(video_path, str(play_path))
    return str(play_path), True
