from openai import OpenAI, APIConnectionError, AuthenticationError

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.ui import styles


class _TestWorker(QThread):
    result = Signal(str)

    def __init__(self, api_key: str, base_url: str, parent=None):
        super().__init__(parent)
        self.api_key = api_key
        self.base_url = base_url

    def run(self) -> None:
        try:
            client = OpenAI(api_key=self.api_key, base_url=self.base_url, timeout=10)
            client.models.list()
            self.result.emit("ok")
        except AuthenticationError:
            self.result.emit("API Key 无效，请检查是否正确")
        except APIConnectionError:
            self.result.emit("无法连接到 API 地址，请检查网络或地址")
        except Exception as e:
            self.result.emit(f"连接失败：{e}")


class SettingsDialog(QDialog):
    def __init__(self, settings: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("设置")
        self.setMinimumWidth(520)
        self._test_worker = None

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # ── 外观 ──
        app_group = QGroupBox("外观")
        app_form = QFormLayout(app_group)
        self.theme_combo = QComboBox()
        self.theme_combo.addItem("亮色", "light")
        self.theme_combo.addItem("暗色", "dark")
        idx = self.theme_combo.findData(settings.get("theme", "light"))
        self.theme_combo.setCurrentIndex(max(idx, 0))
        self.theme_combo.currentIndexChanged.connect(self._on_theme_changed)
        app_form.addRow("主题", self.theme_combo)
        layout.addWidget(app_group)

        # ── API 设置 ──
        api_group = QGroupBox("DeepSeek API")
        api_form = QFormLayout(api_group)

        self.api_key = QLineEdit(settings.get("api_key", ""))
        self.api_key.setEchoMode(QLineEdit.Password)
        self.api_key.setPlaceholderText("sk-...")
        api_form.addRow("API Key", self.api_key)

        self.base_url = QLineEdit(settings.get("base_url", ""))
        api_form.addRow("API 地址", self.base_url)

        model_row = QHBoxLayout()
        self.llm_model = QComboBox()
        for model_id, desc in [
            ("deepseek-v4-flash", "V4 Flash：1元/百万输入，2元/百万输出，性价比高（推荐）"),
            ("deepseek-v4-pro", "V4 Pro：3元/百万输入，6元/百万输出，分析更深"),
        ]:
            self.llm_model.addItem(f"{model_id} — {desc}", model_id)
        idx = self.llm_model.findData(settings.get("llm_model", "deepseek-v4-flash"))
        self.llm_model.setCurrentIndex(max(idx, 0))
        model_row.addWidget(self.llm_model, 1)
        api_form.addRow("总结模型", model_row)

        self.btn_test = QPushButton("测试连接")
        self.btn_test.setObjectName("secondaryBtn")
        self.btn_test.clicked.connect(self._test_connection)
        self.lbl_test_status = QLabel("")
        self.lbl_test_status.setObjectName("muted")
        test_row = QWidget()
        th = QHBoxLayout(test_row)
        th.setContentsMargins(0, 0, 0, 0)
        th.addWidget(self.btn_test)
        th.addWidget(self.lbl_test_status, 1)
        api_form.addRow("", test_row)

        layout.addWidget(api_group)

        # ── 总结设置 ──
        sum_group = QGroupBox("总结模式")
        sum_form = QFormLayout(sum_group)

        from app.services.summarizer import MODES, DEFAULT_MODE

        self.summary_mode = QComboBox()
        for mode_id, cfg in MODES.items():
            self.summary_mode.addItem(cfg["name"], mode_id)
        idx = self.summary_mode.findData(settings.get("summary_mode", DEFAULT_MODE))
        self.summary_mode.setCurrentIndex(max(idx, 0))
        sum_form.addRow("总结模式", self.summary_mode)

        layout.addWidget(sum_group)

        # ── 语音识别 ──
        asr_group = QGroupBox("语音识别")
        asr_form = QFormLayout(asr_group)

        self.whisper_model = QComboBox()
        for model_id, desc in [
            ("small", "small（约460MB）：速度最快，适合语速正常、噪音较小的普通会议/课堂录像"),
            ("medium", "medium（约1.5GB）：推荐，中文识别更准，适合学术术语较多的内容"),
            ("large-v3", "large-v3（约3GB）：高精度，适合口音重、嘈杂、术语密集的视频，速度最慢"),
        ]:
            self.whisper_model.addItem(desc, model_id)
        idx = self.whisper_model.findData(settings.get("whisper_model", "small"))
        self.whisper_model.setCurrentIndex(max(idx, 0))
        asr_form.addRow("识别模型", self.whisper_model)

        whisper_hint = QLabel("切换模型后需点击「重新识别」重新转写；新模型首次使用自动下载")
        whisper_hint.setObjectName("muted")
        whisper_hint.setWordWrap(True)
        asr_form.addRow("", whisper_hint)

        self.language = QComboBox()
        self.language.addItem("中文 (zh)", "zh")
        self.language.addItem("自动检测 (auto)", "auto")
        self.language.addItem("英语 (en)", "en")
        idx = self.language.findData(settings.get("language", "zh"))
        self.language.setCurrentIndex(max(idx, 0))
        asr_form.addRow("识别语言", self.language)

        self.hf_endpoint = QLineEdit(settings.get("hf_endpoint", "https://hf-mirror.com"))
        asr_form.addRow("模型下载镜像", self.hf_endpoint)

        layout.addWidget(asr_group)

        # ── 提示 ──
        tip = QLabel(
            "DeepSeek API Key 获取：https://platform.deepseek.com 注册后创建，"
            "需充值少量余额（总结一次视频约几分钱）。Key 仅保存在本机 settings.json。"
        )
        tip.setWordWrap(True)
        tip.setObjectName("muted")
        layout.addWidget(tip)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_ok = buttons.button(QDialogButtonBox.Ok)
        btn_cancel = buttons.button(QDialogButtonBox.Cancel)
        if btn_ok:
            btn_ok.setObjectName("primaryBtn")
        if btn_cancel:
            btn_cancel.setObjectName("secondaryBtn")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_theme_changed(self) -> None:
        styles.apply_theme(QApplication.instance(), self.theme_combo.currentData())

    def _test_connection(self) -> None:
        key = self.api_key.text().strip()
        base = self.base_url.text().strip()
        if not key:
            self._set_test_status("请先填写 API Key", "#DC2626")
            return
        self.btn_test.setEnabled(False)
        self._set_test_status("正在测试连接…", "#2563EB")
        self._test_worker = _TestWorker(key, base)
        self._test_worker.result.connect(self._on_test_result)
        self._test_worker.start()

    def _set_test_status(self, text: str, color: str) -> None:
        self.lbl_test_status.setText(text)
        self.lbl_test_status.setStyleSheet(f"font-size: 12px; color: {color};")

    def _on_test_result(self, msg: str) -> None:
        self.btn_test.setEnabled(True)
        if msg == "ok":
            self._set_test_status("连接成功", "#16A34A")
        else:
            self._set_test_status(msg, "#DC2626")

    def values(self) -> dict:
        return {
            "api_key": self.api_key.text().strip(),
            "base_url": self.base_url.text().strip(),
            "llm_model": self.llm_model.currentData(),
            "summary_mode": self.summary_mode.currentData(),
            "whisper_model": self.whisper_model.currentData(),
            "language": self.language.currentData(),
            "hf_endpoint": self.hf_endpoint.text().strip(),
            "theme": self.theme_combo.currentData(),
        }
