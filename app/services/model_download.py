import os
import shutil
import urllib.request
from pathlib import Path
from typing import Callable, Optional

MODEL_FILES = [
    "config.json",
    "model.bin",
    "tokenizer.json",
    "vocabulary.txt",
]
OPTIONAL_FILES = ["preprocessor_config.json"]

MS_BASE = "https://modelscope.cn/models/Systran/faster-whisper-{size}/resolve/master"
HF_MIRROR_BASE = "https://hf-mirror.com/Systran/faster-whisper-{size}/resolve/main"


class ModelDownloadError(Exception):
    pass


def model_dir(size: str) -> Path:
    from app.config import ensure_work_dir

    return ensure_work_dir() / f"models" / f"faster-whisper-{size}"


def _complete(dir_path: Path) -> bool:
    for f in MODEL_FILES:
        p = dir_path / f
        if not p.is_file() or p.stat().st_size == 0:
            return False
    return True


def _hf_cache_path(size: str) -> Optional[Path]:
    hub = Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub"
    snapshots = hub / f"models--Systran--faster-whisper-{size}" / "snapshots"
    if not snapshots.is_dir():
        return None
    for snapshot in snapshots.iterdir():
        if (snapshot / "model.bin").is_file():
            return snapshot
    return None


def _hf_mirror_has_model(size: str) -> bool:
    """hf-mirror 是否缓存了该模型（缓存存在时走 HF，速度最快）。"""
    url = HF_MIRROR_BASE.format(size=size) + "/model.bin"
    try:
        req = urllib.request.Request(url, method="HEAD")
        resp = urllib.request.urlopen(req, timeout=10)
        return resp.status == 200 and "huggingface.co" not in str(resp.url)
    except Exception:  # noqa: BLE001
        return False


def _copy_from_hf_cache(size: str, target: Path) -> bool:
    src = _hf_cache_path(size)
    if src is None:
        return False
    target.mkdir(parents=True, exist_ok=True)
    for f in MODEL_FILES + OPTIONAL_FILES:
        s = src / f
        if s.is_file():
            shutil.copyfile(s, target / f)
    return _complete(target)


def _download_ms(size: str, target: Path, progress_cb: Optional[Callable[[int, str], None]] = None) -> None:
    """从 ModelScope（魔搭，国内稳定）下载模型文件。"""
    base = MS_BASE.format(size=size)
    target.mkdir(parents=True, exist_ok=True)
    for idx, f in enumerate(MODEL_FILES):
        url = f"{base}/{f}"
        if progress_cb:
            progress_cb(int(idx / len(MODEL_FILES) * 100), f"正在下载模型文件 {f}…")
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=60) as resp, open(
                target / f, "wb"
            ) as out:
                shutil.copyfileobj(resp, out, length=1024 * 256)
        except Exception as e:  # noqa: BLE001
            raise ModelDownloadError(f"模型下载失败（{url}）：{e}") from e
    if progress_cb:
        progress_cb(100, "模型下载完成")


def ensure_model(size: str, progress_cb: Optional[Callable[[int, str], None]] = None) -> str:
    """确保语音模型在本地可用，返回模型目录。

    下载顺序：本地缓存 → HuggingFace 缓存复制 → hf-mirror 镜像 → ModelScope（国内稳定源）。
    """
    d = model_dir(size)
    if _complete(d):
        return str(d)

    if progress_cb:
        progress_cb(0, "正在准备语音识别模型（首次使用需下载）…")

    if _copy_from_hf_cache(size, d):
        return str(d)

    if _hf_mirror_has_model(size):
        try:
            from huggingface_hub import snapshot_download

            os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "15")
            if progress_cb:
                progress_cb(1, "正在从镜像下载模型…")
            snapshot_download(repo_id=f"Systran/faster-whisper-{size}", local_dir=str(d))
            if _complete(d):
                return str(d)
        except Exception:  # noqa: BLE001
            pass
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)

    _download_ms(size, d, progress_cb)
    if not _complete(d):
        raise ModelDownloadError(
            f"语音识别模型 {size} 下载不完整，请检查网络后重试（设置 → 模型下载）"
        )
    return str(d)
