from pathlib import Path

from PySide6.QtCore import QDate, QSettings, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QTabWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from app import config
from app.models import Record, Task, TranscriptResult
from app.services import record_store
from app.services.summarizer import MODES, DEFAULT_MODE
from app.services.updater import RELEASE_URL, UpdateChecker
from app.ui import icons, settings_dialog, styles
from app.ui.help_dialog import HelpDialog
from app.ui.records_view import RecordsView
from app.ui.summary_view import SummaryView
from app.ui.support_dialog import AboutDialog, SupportDialog
from app.ui.transcript_view import TranscriptView
from app.workers import (
    FollowUpWorker,
    PlaybackWorker,
    SummarizeWorker,
    TranscribeWorker,
)

VIDEO_EXTS = ("*.mp4 *.mkv *.mov *.webm *.avi *.flv *.m4v *.ts *.mp3 *.wav *.m4a *.aac")


class _WatermarkLabel(QLabel):
    """右下角半透明署名水印：鼠标穿透，不影响任何交互。"""

    TEXT = "developed by SiYuan-Chen · github.com/SiYuan-Chen"

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setText(self.TEXT)
        self.setWordWrap(False)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setStyleSheet(
            "background: transparent;"
            "font-size: 11px;"
            "font-weight: 500;"
            "letter-spacing: 0.5px;"
            "color: rgba(150, 160, 185, 0.28);"
        )
        self.adjustSize()

    def apply_palette(self, pal: dict) -> None:
        color = QColor(pal["text"])
        color.setAlpha(28)
        self.setStyleSheet(
            "background: transparent;"
            "font-size: 11px;"
            "font-weight: 500;"
            "letter-spacing: 0.5px;"
            f"color: rgba({color.red()}, {color.green()}, {color.blue()}, 0.28);"
        )
        self.adjustSize()

    def place(self, w: int, h: int) -> None:
        self.move(w - self.width() - 14, h - self.height() - 10)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"视频内容总结助手 v{config.APP_VERSION}")
        self.resize(1280, 800)
        self.setAcceptDrops(True)
        self.setWindowIcon(icons.make_app_icon())

        self.settings = config.load_settings()
        config.apply_env(self.settings)
        styles.apply_theme(QApplication.instance(), self.settings.get("theme", "dark"))
        self.task = Task()
        self._worker = None
        self._followup_worker = None
        self._playback_worker = None
        self.queue: list[str] = []
        self.followup_history: list[dict] = []
        self._last_question = ""
        self.records: list[Record] = record_store.load_records()
        self.mode_cfg = MODES.get(
            self.settings.get("summary_mode", DEFAULT_MODE), MODES[DEFAULT_MODE]
        )
        self.mode_labels = self.mode_cfg["labels"]
        self._qsettings = QSettings("VideoSummaryHelper", "MainWindow")

        self._build_ui()
        self._build_toolbar()
        self._setup_shortcuts()
        self.statusBar().showMessage("请导入视频或拖拽文件到窗口，开始提取修改意见")
        self._update_state()
        self._restore_geometry()
        self._maybe_show_startup_support()
        self._maybe_check_update()

    # ---------- 自动更新 ----------
    def _maybe_check_update(self) -> None:
        """每天最多检查一次；被忽略的版本不再提示；任何失败静默。"""
        today = QDate.currentDate().toString("yyyy-MM-dd")
        if self._qsettings.value("update_check_date") == today:
            return
        QTimer.singleShot(2500, self._check_update)

    def _check_update(self) -> None:
        self._updater = UpdateChecker(self)
        self._updater.update_found.connect(self._on_update_found)
        self._updater.checked.connect(lambda ok, _tag: self._on_update_checked(ok))
        self._updater.start()

    def _on_update_checked(self, _success: bool) -> None:
        self._qsettings.setValue("update_check_date", QDate.currentDate().toString("yyyy-MM-dd"))

    def _on_update_found(self, tag: str) -> None:
        self._on_update_checked(True)
        if self._qsettings.value("update_ignored_version") == tag:
            return
        box = QMessageBox(self)
        box.setWindowTitle("发现新版本")
        box.setIcon(QMessageBox.Information)
        box.setText(f"发现新版本 v{tag}")
        box.setInformativeText(
            f"当前版本 v{config.APP_VERSION}。新版本可能包含功能优化与问题修复，是否前往下载？"
        )
        btn_download = box.addButton("前往下载", QMessageBox.AcceptRole)
        btn_ignore = box.addButton("忽略此版本", QMessageBox.DestructiveRole)
        box.addButton("稍后再说", QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is btn_download:
            QDesktopServices.openUrl(QUrl(f"{RELEASE_URL}/tag/{tag}"))
        elif box.clickedButton() is btn_ignore:
            self._qsettings.setValue("update_ignored_version", tag)

    # ---------- 启动弹窗 ----------
    def _maybe_show_startup_support(self) -> None:
        """首次/未勾选「不再提醒」时，延迟弹出支持作者弹窗。"""
        if self._qsettings.value("support_reminder_off", "false") == "true":
            return
        QTimer.singleShot(800, self._show_startup_support)

    def _show_startup_support(self) -> None:
        dlg = SupportDialog(self, show_reminder=True)
        dlg.exec()
        if dlg.reminder_off():
            self._qsettings.setValue("support_reminder_off", "true")

    # ---------- UI ----------
    def _build_ui(self) -> None:
        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(10)

        self.info_panel = QWidget()
        self.info_panel.setObjectName("infoPanel")
        self.info_panel.setAttribute(Qt.WA_StyledBackground, True)
        self.info_panel.setFixedWidth(240)
        self.info_panel.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        self._info_expanded = True

        info = QVBoxLayout(self.info_panel)
        info.setContentsMargins(10, 10, 10, 10)
        info.setSpacing(6)

        toggle_row = QHBoxLayout()
        self.lbl_info_title = QLabel("<b>当前视频</b>")
        toggle_row.addWidget(self.lbl_info_title)
        toggle_row.addStretch(1)
        self.btn_toggle_sidebar = QPushButton("\u25C0")
        self.btn_toggle_sidebar.setObjectName("sidebarToggle")
        self.btn_toggle_sidebar.setFixedSize(28, 28)
        self.btn_toggle_sidebar.clicked.connect(self._toggle_sidebar)
        toggle_row.addWidget(self.btn_toggle_sidebar)
        info.addLayout(toggle_row)

        self.sidebar_content = QWidget()
        sc = QVBoxLayout(self.sidebar_content)
        sc.setContentsMargins(0, 0, 0, 0)
        sc.setSpacing(6)
        file_row = QHBoxLayout()
        file_row.setSpacing(6)
        self.lbl_file_icon = QLabel()
        self.lbl_file_icon.setObjectName("fileIcon")
        self.lbl_file_icon.setFixedWidth(18)
        file_row.addWidget(self.lbl_file_icon, 0, Qt.AlignTop)
        self.lbl_file = QLabel("未导入")
        self.lbl_file.setObjectName("fileLabel")
        self.lbl_file.setWordWrap(True)
        file_row.addWidget(self.lbl_file, 1)
        sc.addLayout(file_row)
        self.lbl_info = QLabel("")
        self.lbl_info.setObjectName("infoLabel")
        self.lbl_info.setWordWrap(True)
        sc.addWidget(self.lbl_info)
        self.lbl_queue = QLabel("")
        self.lbl_queue.setObjectName("queueLabel")
        sc.addWidget(self.lbl_queue)
        sc.addStretch(1)
        tip = QLabel(
            "使用流程：\n1. 导入视频/录音（可拖拽）\n2. 自动转写字幕\n"
            "3. AI 生成总结\n4. 导出文档"
        )
        tip.setObjectName("tipLabel")
        tip.setWordWrap(True)
        sc.addWidget(tip)
        info.addWidget(self.sidebar_content)
        root.addWidget(self.info_panel)
        self._refresh_sidebar_icon()

        self.tabs = QTabWidget()
        self.transcript_view = TranscriptView()
        self.summary_view = SummaryView()
        self.summary_view.request_summarize.connect(self.start_summarize)
        self.summary_view.request_followup.connect(self.start_followup)
        self.summary_view.seek_requested.connect(self._seek_to_time)
        self.records_view = RecordsView()
        self.records_view.record_load_requested.connect(self.load_record)
        self.records_view.record_deleted.connect(self._on_record_deleted)
        self.tabs.addTab(self.transcript_view, "字幕浏览")
        self.tabs.addTab(self.summary_view, "AI 总结")
        self.tabs.addTab(self.records_view, "处理记录")
        self.tabs.currentChanged.connect(self._on_tab_changed)
        root.addWidget(self.tabs, 1)

        self.setCentralWidget(central)

        self.watermark = _WatermarkLabel(central)
        self.watermark.raise_()

        self.drag_overlay = QWidget(central)
        self.drag_overlay.setObjectName("dragOverlay")
        self.drag_overlay.setAttribute(Qt.WA_StyledBackground, True)
        self.drag_overlay.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.drag_overlay.setVisible(False)

        self.drag_hint = QFrame(self.drag_overlay)
        self.drag_hint.setObjectName("dragHint")
        self.drag_hint.setFixedSize(460, 150)
        hint_layout = QVBoxLayout(self.drag_hint)
        hint_layout.setContentsMargins(20, 20, 20, 20)
        hint_text = QLabel("松开鼠标，导入视频 / 录音\n支持 mp4 · mkv · mov · webm · mp3 · wav 等")
        hint_text.setAlignment(Qt.AlignCenter)
        hint_text.setWordWrap(True)
        hint_layout.addWidget(hint_text)
        self.drag_hint.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.drag_overlay.raise_()

    def _build_toolbar(self) -> None:
        tb = QToolBar("主工具栏")
        tb.setMovable(False)
        tb.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        tb.setIconSize(QSize(17, 17))
        self.addToolBar(tb)

        self.act_import = tb.addAction("导入视频/录音")
        self.act_import.triggered.connect(self.import_video)
        self.act_retranscribe = tb.addAction("重新识别")
        self.act_retranscribe.triggered.connect(self.retranscribe)
        self.act_stop_queue = tb.addAction("停止队列")
        self.act_stop_queue.triggered.connect(self.stop_queue)
        self.act_stop_queue.setEnabled(False)
        tb.addSeparator()
        self.act_export_menu = QMenu(self)
        self.act_export_sub = tb.addAction("导出")
        self.act_export_sub.setMenu(self.act_export_menu)
        act_txt = self.act_export_menu.addAction("导出字幕 (.txt)")
        act_txt.triggered.connect(self.export_transcript)
        act_md = self.act_export_menu.addAction("导出修改意见 (.md)")
        act_md.triggered.connect(self.export_markdown)
        act_docx = self.act_export_menu.addAction("导出修改意见 (.docx)")
        act_docx.triggered.connect(self.export_docx)
        tb.addSeparator()
        self.act_support = tb.addAction("支持作者")
        self.act_support.triggered.connect(self._open_support)
        self.act_help = tb.addAction("帮助")
        self.act_help.triggered.connect(self._open_help)
        self.act_settings = tb.addAction("设置")
        self.act_settings.triggered.connect(self.open_settings)
        self.act_about = tb.addAction("关于")
        self.act_about.triggered.connect(self._about)
        self._refresh_tool_icons()

        self.progress = QProgressBar()
        self.progress.setFixedWidth(260)
        self.progress.setVisible(False)
        self.statusBar().addPermanentWidget(self.progress)

    # ---------- 流程 ----------
    def import_video(self) -> None:
        if self._worker and self._worker.isRunning():
            QMessageBox.information(self, "提示", "正在处理中，请稍候…")
            return
        paths, _ = QFileDialog.getOpenFileNames(
            self, "选择视频或录音文件（可多选批量处理）", "", f"媒体文件 ({VIDEO_EXTS});;所有文件 (*)"
        )
        if not paths:
            return
        self._ingest_files(paths)

    def _ingest_files(self, paths: list[str]) -> None:
        if len(paths) > 1:
            self.queue = list(paths[1:])
            self._update_queue_label()
        self._load_task(paths[0])

    def _load_task(self, video_path: str) -> None:
        self.task = Task(video_path=video_path)
        self._reset_task_state()
        fname = Path(video_path).name
        self.lbl_file.setText(fname)
        self.setWindowTitle(f"视频内容总结助手 v{config.APP_VERSION} - {fname}")
        self.tabs.setCurrentIndex(0)
        self.statusBar().showMessage("正在提取音频并转写字幕…")
        self._start_transcribe(video_path)

    def retranscribe(self) -> None:
        """切换识别模型后，对当前视频重新转写（覆盖旧字幕与总结）。"""
        if not self.task.video_path:
            QMessageBox.information(self, "提示", "请先导入视频")
            return
        if self._worker and self._worker.isRunning():
            QMessageBox.information(self, "提示", "正在处理中，请稍候…")
            return
        ret = QMessageBox.question(
            self,
            "重新识别",
            "将用当前识别模型重新转写该视频，已有的字幕、修改意见和追问记录会被清空。继续吗？",
        )
        if ret != QMessageBox.Yes:
            return
        self._reset_task_state()
        self.statusBar().showMessage("正在重新提取音频并转写字幕…")
        self._start_transcribe(self.task.video_path)

    def _reset_task_state(self) -> None:
        """清空字幕/总结/追问（保留 task.video_path），并重置界面。"""
        self.task.wav_path = ""
        self.task.transcript = None
        self.task.items = []
        self.followup_history = []
        self._last_question = ""
        self.summary_view.clear_chat()
        self.summary_view.show_items([])
        self.summary_view.set_ready(False)
        self.summary_view.set_followup_ready(False)
        self.transcript_view.clear_video()
        self.transcript_view.set_segments([])
        self.lbl_info.setText("")
        self._update_state()

    def _prepare_playback(self, video_path: str) -> None:
        """检测编码并在需要时转码，完成后把可播放路径交给字幕视图。"""
        worker = PlaybackWorker(video_path)
        worker.progress.connect(self.statusBar().showMessage)
        worker.done.connect(self.transcript_view.load_video)
        self._playback_worker = worker
        worker.start()

    def _start_transcribe(self, video_path: str) -> None:
        worker = TranscribeWorker(video_path, self.settings)
        worker.progress.connect(self._on_progress)
        worker.done.connect(self._on_transcribe_done)
        worker.error.connect(lambda msg: self._on_error(msg, "转写失败"))
        self._set_busy(worker)

    def _on_transcribe_done(self, payload) -> None:
        wav_path, result = payload
        self.task.wav_path = wav_path
        self.task.transcript = result
        self._prepare_playback(self.task.video_path)
        self.transcript_view.set_segments(result.segments)
        self.lbl_info.setText(
            f"时长 {self._fmt_dur(result.duration)} · 识别语言 {result.language} · "
            f"{len(result.segments)} 条字幕"
        )
        self.statusBar().showMessage("转写完成，可在 AI 总结页生成修改意见")
        self.summary_view.set_ready(True)
        self.tabs.setCurrentIndex(0)
        self.progress.setVisible(False)
        self._update_current_record()
        self._process_queue()

    def _process_queue(self) -> None:
        """批量模式：当前视频处理完，自动处理队列中下一个。"""
        if self.queue:
            nxt = self.queue.pop(0)
            self._update_queue_label()
            self.statusBar().showMessage(f"正在处理队列中的下一个视频（剩余 {len(self.queue)} 个）…")
            self._load_task(nxt)
        else:
            self._update_queue_label()
            if self.task.transcript:
                self.statusBar().showMessage("处理完成，可在 AI 总结页生成总结")

    def stop_queue(self) -> None:
        self.queue = []
        self._update_queue_label()
        self.statusBar().showMessage("已停止队列，剩余任务不再处理")

    def _update_queue_label(self) -> None:
        self.lbl_queue.setText(f"队列剩余 {len(self.queue)} 个" if self.queue else "")
        self.act_stop_queue.setEnabled(bool(self.queue))

    def start_summarize(self) -> None:
        if not self.task.transcript:
            QMessageBox.information(self, "提示", "请先导入视频并完成转写")
            return
        if not self.settings.get("api_key"):
            ret = QMessageBox.question(
                self, "未配置 API Key", "还没有配置 DeepSeek API Key，现在去设置吗？"
            )
            if ret == QMessageBox.Yes:
                self.open_settings()
            return
        if not self.task.transcript.segments:
            QMessageBox.information(self, "提示", "字幕为空，请检查视频是否含语音")
            return
        self.summary_view.set_summarizing(True)
        worker = SummarizeWorker(self.task.transcript.full_text, self.settings)
        worker.progress.connect(self._on_progress)
        worker.done.connect(self._on_summarize_done)
        worker.error.connect(lambda msg: self._on_error(msg, "AI 总结失败"))
        self._set_busy(worker)

    def _on_summarize_done(self, items) -> None:
        self.task.items = items
        self.summary_view.show_items(items, self.mode_labels)
        self.summary_view.set_ready(True)
        self.summary_view.set_followup_ready(bool(items))
        self.tabs.setCurrentIndex(1)
        self.statusBar().showMessage(f"AI 总结完成，共 {len(items)} 条修改意见")
        self.progress.setVisible(False)
        self._update_current_record()

    def start_followup(self, question: str) -> None:
        if not self.settings.get("api_key"):
            self.summary_view.append_answer("未配置 API Key，请先在设置中配置。")
            return
        if not self.task.transcript:
            self.summary_view.append_answer("暂无可追问的字幕内容。")
            return
        worker = FollowUpWorker(
            self.task.transcript.full_text,
            self.task.items,
            self.followup_history,
            question,
            self.settings,
        )
        self._last_question = question
        worker.done.connect(self._on_followup_done)
        worker.error.connect(lambda msg: self.summary_view.append_answer(f"追问失败：{msg}"))
        self._followup_worker = worker
        worker.start()
        self.statusBar().showMessage("AI 回答中…")

    def _on_followup_done(self, answer: str) -> None:
        self.followup_history.append({"role": "user", "content": self._last_question})
        self.followup_history.append({"role": "assistant", "content": answer})
        self.summary_view.append_answer(answer)
        self.statusBar().showMessage("")
        self._update_current_record()

    # ---------- 处理记录 ----------
    def _update_current_record(self) -> None:
        """把当前任务的最新快照写入 records 并落盘。"""
        if not self.task.video_path:
            return
        transcript = self.task.transcript
        rec = Record(
            id="",
            video_name=Path(self.task.video_path).name,
            video_path=self.task.video_path,
            created_at=record_store.now_str(),
            duration=transcript.duration if transcript else 0.0,
            language=transcript.language if transcript else "",
            wav_path=self.task.wav_path,
            segments=transcript.segments if transcript else [],
            items=self.task.items,
            followup=self.followup_history,
        )
        self.records = record_store.upsert_record(rec, self.records)
        record_store.save_records(self.records)
        self._refresh_records()

    def _refresh_records(self) -> None:
        self.records_view.set_records(self.records)

    def load_record(self, record_id: str) -> None:
        rec = record_store.find_record(self.records, record_id)
        if not rec:
            return
        if self._worker and self._worker.isRunning():
            QMessageBox.information(self, "提示", "正在处理中，请稍候…")
            return
        self.task = Task(
            video_path=rec.video_path,
            wav_path=rec.wav_path,
            transcript=TranscriptResult(
                language=rec.language, duration=rec.duration, segments=rec.segments
            ),
            items=rec.items,
        )
        self.followup_history = list(rec.followup)
        self._last_question = ""
        self.lbl_file.setText(rec.video_name)
        self.lbl_info.setText(
            f"时长 {self._fmt_dur(rec.duration)} · 识别语言 {rec.language or '未知'} · "
            f"{len(rec.segments)} 条字幕 · 处理于 {rec.created_at}"
        )
        self.transcript_view.set_segments(rec.segments)
        if Path(rec.video_path).exists():
            self._prepare_playback(rec.video_path)
        else:
            self.transcript_view.clear_video()
            self.statusBar().showMessage("原视频文件已不存在，仅可查看字幕与总结")
        self.summary_view.show_items(rec.items, self.mode_labels)
        self.summary_view.set_ready(bool(rec.segments))
        self.summary_view.set_followup_ready(bool(rec.items))
        self.summary_view.clear_chat()
        for msg in rec.followup:
            role = "user" if msg.get("role") == "user" else "assistant"
            self.summary_view.add_message(role, msg.get("content", ""))
        self.tabs.setCurrentIndex(0)
        self._update_state()

    def _on_record_deleted(self, record_id: str, delete_wav: bool) -> None:
        if record_id:
            rec = record_store.find_record(self.records, record_id)
            if delete_wav and rec and rec.wav_path:
                Path(rec.wav_path).unlink(missing_ok=True)
            self.records = record_store.delete_record(self.records, record_id)
            record_store.save_records(self.records)
        self._refresh_records()

    def _on_tab_changed(self, index: int) -> None:
        if self.tabs.widget(index) is self.records_view:
            self._refresh_records()

    def _seek_to_time(self, sec: float) -> None:
        """从总结卡片跳转到字幕页并播放对应时间段。"""
        if sec <= 0:
            return
        self.tabs.setCurrentIndex(0)
        self.transcript_view.seek_to(sec)

    # ---------- 导出 ----------
    def _export(self, suffix: str, default_name: str, save_func) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "导出", f"{default_name}.{suffix}", f"*{suffix}"
        )
        if not path:
            return
        try:
            save_func(path)
            QMessageBox.information(self, "导出成功", f"已导出：\n{path}")
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, "导出失败", str(e))

    def export_transcript(self) -> None:
        from app.services.exporter import export_transcript_txt

        if not self.task.transcript or not self.task.transcript.segments:
            QMessageBox.information(self, "提示", "请先导入视频并完成转写")
            return
        stem = Path(self.task.video_path).stem if self.task.video_path else "字幕"
        self._export(
            "txt",
            f"{stem}_字幕",
            lambda p: export_transcript_txt(
                self.task.transcript.segments, p, Path(self.task.video_path).name
            ),
        )

    def export_markdown(self) -> None:
        from app.services.exporter import export_markdown

        if not self.task.items:
            QMessageBox.information(self, "提示", "请先生成总结内容")
            return
        stem = Path(self.task.video_path).stem if self.task.video_path else "总结"
        self._export(
            "md",
            f"{stem}_{self.mode_cfg['name']}",
            lambda p: export_markdown(
                self.task.items,
                p,
                Path(self.task.video_path).name,
                self.followup_history,
                labels=self.mode_labels,
                export_title=self.mode_cfg["export_title"],
            ),
        )

    def export_docx(self) -> None:
        from app.services.exporter import export_docx

        if not self.task.items:
            QMessageBox.information(self, "提示", "请先生成总结内容")
            return
        stem = Path(self.task.video_path).stem if self.task.video_path else "总结"
        self._export(
            "docx",
            f"{stem}_{self.mode_cfg['name']}",
            lambda p: export_docx(
                self.task.items,
                p,
                Path(self.task.video_path).name,
                self.followup_history,
                labels=self.mode_labels,
                export_title=self.mode_cfg["export_title"],
            ),
        )

    # ---------- 设置 ----------
    def open_settings(self) -> None:
        dlg = settings_dialog.SettingsDialog(self.settings, self)
        if dlg.exec():
            self.settings = dlg.values()
            config.save_settings(self.settings)
            config.apply_env(self.settings)
            self.mode_cfg = MODES.get(
                self.settings.get("summary_mode", DEFAULT_MODE), MODES[DEFAULT_MODE]
            )
            self.mode_labels = self.mode_cfg["labels"]
            if self.task.items:
                self.summary_view.show_items(self.task.items, self.mode_labels)
            self._apply_theme()
            self.statusBar().showMessage("设置已保存")
        else:
            self._apply_theme()

    def _apply_theme(self) -> None:
        """应用当前主题设置，并刷新所有需要代码取色的视图。"""
        styles.apply_theme(QApplication.instance(), self.settings.get("theme", "dark"))
        self._refresh_tool_icons()
        self._refresh_sidebar_icon()
        self.watermark.apply_palette(styles.get_palette())
        self.transcript_view.refresh_icons()
        if self.task.transcript:
            self.transcript_view.set_segments(self.task.transcript.segments)
            self.transcript_view.refresh_highlight()
        if self.task.items:
            self.summary_view.show_items(self.task.items, self.mode_labels)

    def _refresh_tool_icons(self) -> None:
        ic = icons.tool_icons(styles.get_palette())
        self.act_import.setIcon(ic["import"])
        self.act_retranscribe.setIcon(ic["retranscribe"])
        self.act_stop_queue.setIcon(ic["stop"])
        self.act_export_sub.setIcon(ic["export"])
        self.act_support.setIcon(ic["support"])
        self.act_help.setIcon(ic["help"])
        self.act_settings.setIcon(ic["settings"])
        self.act_about.setIcon(ic["about"])

    def _refresh_sidebar_icon(self) -> None:
        pal = styles.get_palette()
        self.lbl_file_icon.setPixmap(
            icons.icon_folder(pal["primary"]).pixmap(QSize(16, 16))
        )

    # ---------- 工具 ----------
    def _set_busy(self, worker) -> None:
        if self._worker and self._worker.isRunning():
            return
        self._worker = worker
        worker.start()

    def _on_progress(self, percent: int, message: str) -> None:
        self.progress.setVisible(True)
        self.progress.setValue(percent)
        self.statusBar().showMessage(message)

    def _on_error(self, msg: str, title: str) -> None:
        self.progress.setVisible(False)
        self.summary_view.set_ready(bool(self.task.transcript))
        self.statusBar().showMessage(title)
        QMessageBox.warning(self, title, msg)

    def _update_state(self) -> None:
        has_video = bool(self.task.video_path)
        self.act_retranscribe.setEnabled(has_video)

    @staticmethod
    def _fmt_dur(sec: float) -> str:
        h = int(sec // 3600)
        m = int(sec % 3600 // 60)
        s = int(sec % 60)
        return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

    # ---------- 快捷键 ----------
    def _setup_shortcuts(self) -> None:
        QShortcut("Ctrl+O", self, self.import_video)
        QShortcut("Ctrl+Q", self, self.close)
        QShortcut("Ctrl+1", self, lambda: self.tabs.setCurrentIndex(0))
        QShortcut("Ctrl+2", self, lambda: self.tabs.setCurrentIndex(1))
        QShortcut("Ctrl+3", self, lambda: self.tabs.setCurrentIndex(2))
        QShortcut("F1", self, self._open_help)
        QShortcut("Ctrl+,", self, self.open_settings)

    # ---------- 拖拽导入 ----------
    def _is_valid_drag(self, event) -> bool:
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.toLocalFile().lower().endswith(
                    (".mp4", ".mkv", ".mov", ".webm", ".avi", ".flv",
                     ".m4v", ".ts", ".mp3", ".wav", ".m4a", ".aac")
                ):
                    return True
        return False

    def dragEnterEvent(self, event) -> None:
        if self._is_valid_drag(event):
            event.acceptProposedAction()
            self.drag_overlay.setVisible(True)
            self.drag_overlay.raise_()

    def dragMoveEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragLeaveEvent(self, event) -> None:
        self.drag_overlay.setVisible(False)

    def dropEvent(self, event) -> None:
        self.drag_overlay.setVisible(False)
        paths = [url.toLocalFile() for url in event.mimeData().urls()]
        valid = [p for p in paths if Path(p).suffix.lower() in (
            ".mp4", ".mkv", ".mov", ".webm", ".avi", ".flv", ".m4v", ".ts",
            ".mp3", ".wav", ".m4a", ".aac"
        )]
        if not valid:
            return
        if self._worker and self._worker.isRunning():
            QMessageBox.information(self, "提示", "正在处理中，请稍候…")
            return
        self._ingest_files(valid)

    # ---------- 侧边栏 ----------
    def _toggle_sidebar(self) -> None:
        self._info_expanded = not self._info_expanded
        if self._info_expanded:
            self.info_panel.setFixedWidth(240)
            self.btn_toggle_sidebar.setText("\u25C0")
            self.sidebar_content.setVisible(True)
        else:
            self.info_panel.setFixedWidth(48)
            self.btn_toggle_sidebar.setText("\u25B6")
            self.sidebar_content.setVisible(False)

    # ---------- 关于 / 支持作者 ----------
    def _open_support(self) -> None:
        SupportDialog(self).exec()

    def _about(self) -> None:
        AboutDialog(self).exec()

    # ---------- 帮助 ----------
    def _open_help(self) -> None:
        dlg = HelpDialog(self)
        dlg.check_update_requested.connect(lambda: self._manual_check_update(dlg))
        dlg.exec()

    def _manual_check_update(self, dlg: HelpDialog) -> None:
        dlg.set_status("正在检查更新…", busy=True)
        self._updater = UpdateChecker(self)
        self._updater.update_found.connect(self._on_update_found)
        self._updater.checked.connect(lambda ok, _tag: self._manual_update_done(dlg, ok))
        self._updater.start()

    def _manual_update_done(self, dlg: HelpDialog, ok: bool) -> None:
        dlg.set_status("")
        if ok:
            dlg.set_status(f"当前已是最新版本 v{config.APP_VERSION}")
        else:
            dlg.set_status("检查失败，请检查网络连接")

    # ---------- 窗口记忆 ----------
    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        cw = self.centralWidget()
        self.watermark.place(cw.width(), cw.height())
        self.drag_overlay.setGeometry(0, 0, cw.width(), cw.height())
        self.drag_hint.move(
            (cw.width() - self.drag_hint.width()) // 2,
            (cw.height() - self.drag_hint.height()) // 2,
        )

    def _restore_geometry(self) -> None:
        geo = self._qsettings.value("geometry")
        if geo:
            self.restoreGeometry(geo)
        collapsed = self._qsettings.value("sidebar_collapsed", "false") == "true"
        if collapsed:
            self._toggle_sidebar()

    def _save_geometry(self) -> None:
        self._qsettings.setValue("geometry", self.saveGeometry())
        self._qsettings.setValue("sidebar_collapsed", "true" if not self._info_expanded else "false")

    def closeEvent(self, event) -> None:
        busy = False
        if self._worker and self._worker.isRunning():
            busy = True
        if self._followup_worker and self._followup_worker.isRunning():
            busy = True
        if self._playback_worker and self._playback_worker.isRunning():
            busy = True
        if busy:
            ret = QMessageBox.question(
                self, "确认退出", "正在处理任务，退出将中断当前操作。确定退出吗？"
            )
            if ret != QMessageBox.Yes:
                event.ignore()
                return
        if self._worker and self._worker.isRunning():
            self._worker.terminate()
        if self._followup_worker and self._followup_worker.isRunning():
            self._followup_worker.terminate()
        if self._playback_worker and self._playback_worker.isRunning():
            self._playback_worker.terminate()
        self._save_geometry()
        super().closeEvent(event)
