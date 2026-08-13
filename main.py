import argparse
import os
import sys

from PySide6.QtWidgets import QApplication


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--selftest", metavar="WAV", help="打包自检：转写指定音频后退出")
    args = parser.parse_args()

    if args.selftest:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    app = QApplication(sys.argv)
    app.setApplicationName("视频内容总结助手")

    from app import config
    from app.ui.styles import apply_theme

    cfg = config.load_settings()
    config.apply_env(cfg)
    apply_theme(app, cfg.get("theme", "dark"))

    if args.selftest:
        from app.services.selftest import run_selftest

        return run_selftest(app, args.selftest)

    from app.ui.main_window import MainWindow

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
