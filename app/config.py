import json
import os
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
SETTINGS_FILE = APP_DIR / "settings.json"
RECORDS_FILE = APP_DIR / "records.json"
WORK_DIR = APP_DIR / "work"

APP_VERSION = "1.1.6"
REPO_URL = "https://github.com/1479650473/video-summary-helper"

DEFAULT_SETTINGS = {
    "api_key": "",
    "base_url": "https://api.deepseek.com",
    "llm_model": "deepseek-v4-flash",
    "whisper_model": "small",
    "language": "zh",
    "hf_endpoint": "https://hf-mirror.com",
    "summary_mode": "paper",
    "theme": "dark",
}

_DEPRECATED_LLM_MODELS = {"deepseek-chat", "deepseek-reasoner"}


def load_settings() -> dict:
    migrated = False
    if SETTINGS_FILE.exists():
        try:
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            merged = dict(DEFAULT_SETTINGS)
            merged.update({k: v for k, v in data.items() if k in DEFAULT_SETTINGS})
            if merged["llm_model"] in _DEPRECATED_LLM_MODELS:
                merged["llm_model"] = DEFAULT_SETTINGS["llm_model"]
                migrated = True
            if migrated:
                save_settings(merged)
            return merged
        except (json.JSONDecodeError, OSError):
            pass
    return dict(DEFAULT_SETTINGS)


def save_settings(settings: dict) -> None:
    merged = dict(DEFAULT_SETTINGS)
    merged.update({k: v for k, v in settings.items() if k in DEFAULT_SETTINGS})
    SETTINGS_FILE.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")


def ensure_work_dir() -> Path:
    WORK_DIR.mkdir(exist_ok=True)
    return WORK_DIR


def apply_env(settings: dict) -> None:
    if settings.get("hf_endpoint") and not os.environ.get("HF_ENDPOINT"):
        os.environ["HF_ENDPOINT"] = settings["hf_endpoint"]
