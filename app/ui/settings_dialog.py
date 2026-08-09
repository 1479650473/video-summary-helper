from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
)


class SettingsDialog(QDialog):
    def __init__(self, settings: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("设置")
        self.setMinimumWidth(460)

        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.api_key = QLineEdit(settings.get("api_key", ""))
        self.api_key.setEchoMode(QLineEdit.Password)
        self.api_key.setPlaceholderText("sk-...")
        form.addRow("DeepSeek API Key", self.api_key)

        self.base_url = QLineEdit(settings.get("base_url", ""))
        form.addRow("API 地址", self.base_url)

        self.llm_model = QComboBox()
        for model_id, desc in [
            ("deepseek-v4-flash", "V4 Flash：1元/百万输入，2元/百万输出，性价比高（推荐）"),
            ("deepseek-v4-pro", "V4 Pro：3元/百万输入，6元/百万输出，分析更深"),
        ]:
            self.llm_model.addItem(f"{model_id} — {desc}", model_id)
        idx = self.llm_model.findData(settings.get("llm_model", "deepseek-v4-flash"))
        self.llm_model.setCurrentIndex(max(idx, 0))
        form.addRow("总结模型", self.llm_model)

        from app.services.summarizer import MODES, DEFAULT_MODE

        self.summary_mode = QComboBox()
        for mode_id, cfg in MODES.items():
            self.summary_mode.addItem(cfg["name"], mode_id)
        idx = self.summary_mode.findData(settings.get("summary_mode", DEFAULT_MODE))
        self.summary_mode.setCurrentIndex(max(idx, 0))
        form.addRow("总结模式", self.summary_mode)

        whisper_hint = QLabel(
            "切换模型后需点击「重新识别」重新转写；新模型首次使用自动下载"
        )
        whisper_hint.setStyleSheet("color: gray; font-size: 11px;")
        whisper_hint.setWordWrap(True)
        self.whisper_model = QComboBox()
        for model_id, desc in [
            ("small", "small（约460MB）：速度最快，适合语速正常、噪音较小的普通会议/课堂录像"),
            ("medium", "medium（约1.5GB）：推荐，中文识别更准，适合学术术语较多的内容"),
            ("large-v3", "large-v3（约3GB）：高精度，适合口音重、嘈杂、术语密集的视频，速度最慢"),
        ]:
            self.whisper_model.addItem(desc, model_id)
        idx = self.whisper_model.findData(settings.get("whisper_model", "small"))
        self.whisper_model.setCurrentIndex(max(idx, 0))
        form.addRow("语音识别模型", self.whisper_model)
        form.addRow("", whisper_hint)

        self.language = QComboBox()
        self.language.addItems(["zh", "auto", "en"])
        self.language.setCurrentText(settings.get("language", "zh"))
        form.addRow("识别语言", self.language)

        self.hf_endpoint = QLineEdit(settings.get("hf_endpoint", "https://hf-mirror.com"))
        form.addRow("模型下载镜像", self.hf_endpoint)
        layout.addLayout(form)

        tip = QLabel(
            "DeepSeek API Key 获取：https://platform.deepseek.com 注册后创建，"
            "需充值少量余额（总结一次视频约几分钱）。Key 仅保存在本机 settings.json。"
        )
        tip.setWordWrap(True)
        tip.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(tip)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self) -> dict:
        return {
            "api_key": self.api_key.text().strip(),
            "base_url": self.base_url.text().strip(),
            "llm_model": self.llm_model.currentData(),
            "summary_mode": self.summary_mode.currentData(),
            "whisper_model": self.whisper_model.currentData(),
            "language": self.language.currentText(),
            "hf_endpoint": self.hf_endpoint.text().strip(),
        }
