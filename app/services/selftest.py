import os
import sys
import time


def run_selftest(app, wav_path: str) -> int:
    """打包后自检：offscreen 启动 → 导入音频 → 等待转写完成。"""
    from app.ui.main_window import MainWindow

    w = MainWindow()
    w.show()
    w.settings["whisper_model"] = "small"
    w._load_task(wav_path)
    deadline = time.time() + 420
    while w.task.transcript is None and time.time() < deadline:
        app.processEvents()
        time.sleep(0.2)
    if not w.task.transcript:
        print("SELFTEST FAIL: 转写超时")
        return 1
    if not w.task.transcript.segments:
        print(f"SELFTEST FAIL: 未识别出字幕（语言 {w.task.transcript.language}）")
        return 1
    print(
        f"SELFTEST OK: 识别 {len(w.task.transcript.segments)} 条字幕, "
        f"时长 {w.task.transcript.duration:.0f}s, 语言 {w.task.transcript.language}"
    )
    w.close()
    return 0
