"""帮助窗口：软件介绍 + 使用教程 + 常见问题，附手动检查更新。"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
)

from app import config

_INTRO = """
<h2 style='margin:0'>视频内容总结助手 v{version}</h2>
<p style='color:$secondary'>一款 Windows 桌面工具：<b>视频/录音 → 字幕 → AI 总结 → 导出文档</b></p>
<h3>核心能力</h3>
<ul>
<li>本地 Whisper 语音识别：免费、离线、隐私安全，视频/音频不上传任何服务器</li>
<li>DeepSeek V4 AI 总结：论文修改意见 / 通用视频总结 / 学习笔记三种模式</li>
<li>字幕与视频播放器同步：播放高亮当前句、点击跳转、双击修正错字</li>
<li>对话式追问：围绕总结内容继续提问，随文档一并导出</li>
<li>处理记录自动留存：每次处理的完整快照，可随时载入回顾</li>
</ul>
<h3>技术栈</h3>
<p>faster-whisper (ASR) · DeepSeek V4 (LLM) · PySide6 (GUI)</p>
<p>开源协议：Apache License 2.0 · 作者：SiYuan-Chen</p>
<p>觉得好用欢迎点击右上角「支持作者」打赏支持 \U0001F9E7</p>
"""

_QUICKSTART = """
<h2>快速上手（4 步）</h2>
<ol>
<li><b>导入视频 / 录音</b><br>点工具栏「导入视频/录音」，或直接把文件拖进窗口。支持 mp4 / mkv / mov / webm / mp3 / wav 等，可多选批量处理。</li>
<li><b>等待转写字幕</b><br>程序自动提取音频并转写（状态栏显示进度）。首次使用某识别模型会自动下载一次。</li>
<li><b>生成 AI 总结</b><br>切到「AI 总结」页点「生成修改意见」，等待 DeepSeek 返回结构化意见卡片；可在下方继续追问。</li>
<li><b>导出文档</b><br>工具栏「导出 ▾」：导出字幕 (.txt)、修改意见 (.md / .docx)。</li>
</ol>
<p><b>小贴士：</b>识别效果不理想时，在「设置」切换更大识别模型，再点「重新识别」重跑。</p>
"""

_FEATURES = """
<h2>功能说明</h2>
<h3>字幕浏览</h3>
<ul>
<li>播放视频时，字幕随进度<b>自动高亮</b>当前句（深色底白字）</li>
<li>点击任意字幕可跳转到对应时间点</li>
<li><b>双击字幕可修正错字</b>，修改即时生效</li>
<li>不兼容编码的视频（如腾讯会议 VP9/AV1）自动转码，首次会多等几分钟</li>
</ul>
<h3>AI 总结</h3>
<ul>
<li>三种模式：论文修改意见（标题/优先级/时间段/问题/建议）、通用视频总结（要点/行动项）、学习笔记（概念/结论/考点延伸）</li>
<li>每条意见含标题、优先级、视频时间段、内容与延伸</li>
<li>追问对话为聊天气泡界面，历史追问会随总结一并导出</li>
</ul>
<h3>批量处理</h3>
<p>一次选择多个文件，程序串行逐个处理；「停止队列」可随时取消剩余任务。</p>
<h3>处理记录</h3>
<p>每次处理的视频自动保存完整快照，可随时载入回顾；右键删除记录（可连带删除音频）；「数据管理」可清理音频与模型文件。</p>
<h3>个性化</h3>
<ul>
<li>亮色 / 深色主题：设置中切换，即时生效</li>
<li>右下角个人水印：自动适配主题，不影响操作</li>
<li>自动更新：启动时静默检查，有新版本会提示（也可在帮助窗口手动检查）</li>
</ul>
"""

_SETTINGS = """
<h2>设置指南</h2>
<h3>DeepSeek API Key</h3>
<p>在 <a href='https://platform.deepseek.com'>platform.deepseek.com</a> 注册并创建 API Key，填入「设置」页。Key 仅保存在本机 settings.json。总结一次视频约几分钱。</p>
<h3>识别模型</h3>
<ul>
<li><b>small</b>（约 460MB）：速度快，默认推荐</li>
<li><b>medium</b>（约 1.5GB）：更准但更慢</li>
<li><b>large-v3</b>（约 3GB）：最准，适合高质量要求</li>
</ul>
<p>模型首次使用自动下载（本机缓存 → hf-mirror → 魔搭多源兜底），存于 work/models/。切换模型后点「重新识别」生效。</p>
<h3>识别语言</h3>
<p>默认为 zh（中文）。识别英文/其他语言时切换到对应语言代码。</p>
<h3>总结模型与模式</h3>
<ul>
<li>V4 Flash：便宜，推荐日常使用</li>
<li>V4 Pro：分析更深、价格更高</li>
<li>总结模式：论文修改意见 / 通用视频总结 / 学习笔记</li>
</ul>
"""

_FAQ = """
<h2>常见问题</h2>
<h3>转写太慢怎么办？</h3>
<p>默认 small 模型。视频较长时建议拆分，或换 medium 提升准确率（更慢）。</p>
<h3>模型下载失败 / 卡住？</h3>
<p>程序会自动尝试 hf-mirror 与魔搭 ModelScope 两个下载源；仍失败请检查网络后重试。</p>
<h3>视频播放黑屏 / 无声？</h3>
<p>腾讯会议部分录像为 VP9/AV1 编码，导入后自动转码（状态栏有提示，首次约多等几分钟）。</p>
<h3>识别中文不准？</h3>
<p>确认「设置 → 识别语言」为 zh；嘈杂录音建议先做音频降噪。</p>
<h3>AI 总结失败？</h3>
<p>检查 API Key 是否正确、账户是否有余额；DeepSeek 需要账户充值。</p>
<h3>数据存在哪里？</h3>
<p>全部在本机：配置 settings.json、记录 records.json、模型与音频 work/ 目录（均在程序目录下）。卸载程序不会删除这些数据，可手动清理。</p>
<h3>怎么反馈问题？</h3>
<p>在 GitHub 仓库 <a href='{repo}'>video-summary-helper</a> 提交 Issue，附上出错步骤与截图。</p>
"""

SECTIONS = [
    ("软件介绍", _INTRO),
    ("快速上手", _QUICKSTART),
    ("功能说明", _FEATURES),
    ("设置指南", _SETTINGS),
    ("常见问题", _FAQ),
]


class HelpDialog(QDialog):
    """左侧章节导航 + 右侧内容区，底部含手动检查更新。"""

    check_update_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("帮助")
        self.resize(760, 560)
        self.setAttribute(Qt.WA_DeleteOnClose)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 12)
        root.setSpacing(10)

        body = QHBoxLayout()
        body.setSpacing(10)

        self.chapters = QListWidget()
        self.chapters.setFixedWidth(150)
        self.chapters.setObjectName("chapterList")
        for name, _ in SECTIONS:
            QListWidgetItem(name, self.chapters)
        self.chapters.currentRowChanged.connect(self._show_chapter)
        body.addWidget(self.chapters)

        self.browser = QTextBrowser()
        self.browser.setObjectName("helpBrowser")
        self.browser.setOpenExternalLinks(True)
        body.addWidget(self.browser, 1)
        root.addLayout(body, 1)

        bottom = QHBoxLayout()
        self.btn_check = QPushButton("检查更新")
        self.btn_check.setObjectName("secondaryBtn")
        self.btn_check.clicked.connect(self.check_update_requested.emit)
        self.lbl_status = QLabel("")
        self.lbl_status.setObjectName("muted")
        self.lbl_status.setWordWrap(True)
        bottom.addWidget(self.btn_check)
        bottom.addWidget(self.lbl_status, 1)
        bottom.addStretch(0)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        bottom.addWidget(buttons)
        root.addLayout(bottom)

        self.chapters.setCurrentRow(0)

    def _show_chapter(self, row: int) -> None:
        name, html = SECTIONS[row]
        content = html.format(
            version=config.APP_VERSION, repo=config.REPO_URL
        )
        content = content.replace("$secondary", self._secondary_color())
        self.browser.setHtml(content)

    @staticmethod
    def _secondary_color() -> str:
        from app.ui import styles

        return styles.get_palette()["text_secondary"]

    def set_status(self, text: str, busy: bool = False) -> None:
        self.lbl_status.setText(text)
        self.btn_check.setEnabled(not busy)
