"""深色科技风主题系统：蓝黑底 + 霓虹蓝紫渐变。"""

from string import Template

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPolygonF
from PySide6.QtWidgets import QProxyStyle, QStyle, QToolButton

# ───────────────────────────── 色板 ─────────────────────────────

DARK = {
    "bg": "#0E1320",
    "surface": "#161D2E",
    "surface_alt": "#1B2438",
    "table_alt": "#141B2C",
    "header_bg": "#131A2A",
    "border": "#2A3852",
    "border_strong": "#3D4D6E",
    "text": "#E6EBF5",
    "text_secondary": "#97A1B5",
    "text_muted": "#6F7C96",
    "primary": "#3D8BFF",
    "primary_hover": "#5B9FFF",
    "primary_active": "#2D74E0",
    "primary_bg": "#1B2C4E",
    "primary_bg_hover": "#223762",
    "tab_selected_bg": "rgba(61, 139, 255, 0.16)",
    "tab_hover_bg": "rgba(61, 139, 255, 0.08)",
    "accent2": "#8B7CFF",
    "success": "#34D399",
    "warning": "#FBBF24",
    "danger": "#F87171",
    "danger_hover": "#FC9898",
    "tooltip_bg": "#243048",
    "tooltip_text": "#E6EBF5",
}

LIGHT = {
    "bg": "#F3F5F9",
    "surface": "#FFFFFF",
    "surface_alt": "#F6F8FB",
    "table_alt": "#F8FAFC",
    "header_bg": "#F8FAFC",
    "border": "#E5E9F0",
    "border_strong": "#C9D2E0",
    "text": "#1F2733",
    "text_secondary": "#5B6472",
    "text_muted": "#98A2B3",
    "primary": "#2563EB",
    "primary_hover": "#3B82F6",
    "primary_active": "#1D4ED8",
    "primary_bg": "#EBF1FE",
    "primary_bg_hover": "#DCE7FD",
    "tab_selected_bg": "rgba(37, 99, 235, 0.10)",
    "tab_hover_bg": "rgba(37, 99, 235, 0.05)",
    "accent2": "#7C5CFC",
    "success": "#16A34A",
    "warning": "#F59E0B",
    "danger": "#DC2626",
    "danger_hover": "#B91C1C",
    "tooltip_bg": "#1F2733",
    "tooltip_text": "#F3F5F9",
}

PALETTES = {"light": LIGHT, "dark": DARK}

_current_theme = "dark"

# ───────────────────────────── QSS 模板 ─────────────────────────────

_QSS_TEMPLATE = Template("""
/* ══ 全局 ══ */
QWidget {
    font-family: "Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", sans-serif;
    font-size: 13px;
    color: $text;
}
QMainWindow { background-color: $bg; }
QDialog { background-color: $bg; }

/* ══ 工具栏 ══ */
QToolBar {
    background-color: $surface;
    border: none;
    border-bottom: 1px solid $border;
    padding: 4px 10px;
    spacing: 2px;
}
QToolBar::separator {
    width: 1px;
    margin: 6px 10px;
    background-color: $border;
}
QToolBar QToolButton {
    background: transparent;
    border: none;
    border-radius: 7px;
    padding: 5px 12px;
    color: $text_secondary;
    font-size: 13px;
    font-weight: 500;
}
QToolBar QToolButton:hover { background-color: $primary_bg; color: $primary; }
QToolBar QToolButton:pressed,
QToolBar QToolButton:checked { background-color: $primary_bg_hover; color: $primary; }
QToolBar QToolButton:disabled { color: $text_muted; }
QToolBar QToolButton::menu-indicator {
    width: 10px;
    height: 10px;
    subcontrol-origin: padding;
    subcontrol-position: center right;
    right: 5px;
}

/* ══ 标签页（下划线式）══ */
QTabWidget::pane {
    border: 1px solid $border;
    border-radius: 10px;
    background-color: $surface;
}
QTabBar { background: transparent; }
QTabBar::tab {
    background: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 7px 7px 0 0;
    padding: 9px 24px;
    margin-right: 2px;
    color: $text_secondary;
    font-size: 13px;
    font-weight: 500;
}
QTabBar::tab:hover { color: $primary; background-color: $tab_hover_bg; }
QTabBar::tab:selected {
    color: $primary;
    border-bottom: 2px solid $primary;
    background-color: $tab_selected_bg;
    font-weight: 600;
}

/* ══ 按钮 ══ */
QPushButton {
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                      stop:0 $primary, stop:1 $primary_active);
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 7px 20px;
    font-size: 13px;
    font-weight: 500;
}
QPushButton:hover { background-color: $primary_hover; }
QPushButton:pressed { background-color: $primary_active; }
QPushButton:disabled { background-color: $border; color: $text_muted; }

QPushButton#primaryBtn {
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                      stop:0 $primary, stop:1 $primary_active);
    color: #FFFFFF;
    border: none;
    border-radius: 18px;
    padding: 7px 20px;
    font-size: 13px;
    font-weight: 600;
}
QPushButton#primaryBtn:hover {
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                      stop:0 $primary_hover, stop:1 $primary);
}
QPushButton#primaryBtn:pressed { background-color: $primary_active; }

QPushButton#secondaryBtn,
QPushButton#controlBtn {
    background-color: $surface_alt;
    color: $text_secondary;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 6px 16px;
    font-weight: normal;
}
QPushButton#secondaryBtn:hover,
QPushButton#controlBtn:hover {
    background-color: $primary_bg;
    border-color: $primary;
    color: $primary;
}
QPushButton#secondaryBtn:pressed,
QPushButton#controlBtn:pressed { background-color: $primary_bg_hover; }

QPushButton#dangerBtn { background-color: $danger; color: #FFFFFF; }
QPushButton#dangerBtn:hover { background-color: $danger_hover; }

QDialogButtonBox QPushButton {
    background-color: $surface_alt;
    color: $text_secondary;
    border: 1px solid $border;
    font-weight: normal;
}
QDialogButtonBox QPushButton:hover {
    background-color: $primary_bg;
    border-color: $primary;
    color: $primary;
}

/* ══ 侧边栏 ══ */
QWidget#infoPanel {
    background-color: $surface;
    border: 1px solid $border;
    border-radius: 12px;
}
QWidget#infoPanel QLabel { background: transparent; }
QWidget#infoPanel QLabel#fileLabel {
    color: $text;
    font-size: 13px;
    font-weight: 600;
}
QWidget#infoPanel QLabel#fileIcon { font-size: 16px; }
QWidget#infoPanel QLabel#infoLabel { color: $text_secondary; font-size: 12px; }
QWidget#infoPanel QLabel#queueLabel {
    color: $primary;
    font-size: 12px;
    font-weight: 500;
}
QWidget#infoPanel QLabel#tipLabel {
    color: $text_muted;
    font-size: 11px;
    line-height: 1.6;
}

QPushButton#sidebarToggle {
    background: transparent;
    border: none;
    border-radius: 6px;
    color: $text_secondary;
    font-size: 14px;
    padding: 2px;
}
QPushButton#sidebarToggle:hover { background: $primary_bg; color: $primary; }

/* ══ 进度条 ══ */
QProgressBar {
    border: none;
    border-radius: 7px;
    background-color: $border;
    color: $text_secondary;
    font-size: 11px;
    height: 14px;
    text-align: center;
}
QProgressBar::chunk {
    border-radius: 7px;
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                      stop:0 $primary, stop:1 $accent2);
}

/* ══ 状态栏 ══ */
QStatusBar {
    background-color: $surface;
    border-top: 1px solid $border;
    color: $text_secondary;
    font-size: 12px;
}
QStatusBar::item { border: none; }

/* ══ 滚动区域 ══ */
QScrollArea { border: none; background-color: transparent; }
QScrollArea > QWidget > QWidget { background-color: transparent; }

/* ══ 滚动条 ══ */
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical {
    background: $border_strong;
    border-radius: 4px;
    min-height: 32px;
}
QScrollBar::handle:vertical:hover { background: $text_muted; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal {
    background: $border_strong;
    border-radius: 4px;
    min-width: 32px;
}
QScrollBar::handle:horizontal:hover { background: $text_muted; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

/* ══ 字幕列表 ══ */
QListWidget, QListView {
    border: 1px solid $border;
    border-radius: 8px;
    background-color: $surface;
    outline: none;
}
QListWidget::item {
    padding: 6px 12px;
    border: none;
    color: $text;
    border-left: 3px solid transparent;
}
QListWidget::item:hover { background-color: $surface_alt; }
QListWidget::item:selected {
    background-color: $primary_bg;
    border-left: 3px solid $primary;
    color: $text;
}
QListWidget::item:selected:hover { background-color: $primary_bg_hover; }

/* ══ 表格 ══ */
QTableWidget, QTableView {
    border: 1px solid $border;
    border-radius: 8px;
    background-color: $surface;
    alternate-background-color: $table_alt;
    gridline-color: $border;
    outline: none;
}
QTableWidget::item { padding: 6px 8px; border: none; }
QTableWidget::item:selected { background-color: $primary_bg; color: $text; }
QHeaderView::section {
    background-color: $header_bg;
    border: none;
    border-bottom: 1px solid $border;
    border-right: 1px solid $border;
    padding: 9px 10px;
    color: $text_secondary;
    font-weight: 600;
    font-size: 12px;
}
QHeaderView::section:first { border-top-left-radius: 8px; }
QHeaderView::section:last { border-top-right-radius: 8px; border-right: none; }

/* ══ 输入框 ══ */
QLineEdit, QTextEdit, QPlainTextEdit {
    border: 1px solid $border;
    border-radius: 8px;
    padding: 7px 12px;
    background-color: $bg;
    color: $text;
    selection-background-color: $primary;
    selection-color: #FFFFFF;
    placeholder-text-color: $text_muted;
}
QLineEdit:hover, QTextEdit:hover, QPlainTextEdit:hover { border-color: $border_strong; }
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border-color: $primary;
    background-color: $bg;
}

/* ══ 下拉框（箭头由 ThemeProxyStyle 绘制）══ */
QComboBox {
    border: 1px solid $border;
    border-radius: 8px;
    padding: 5px 10px;
    background-color: $bg;
    color: $text;
    min-width: 90px;
}
QComboBox:hover { border-color: $border_strong; }
QComboBox:focus { border-color: $primary; }
QComboBox QAbstractItemView {
    border: 1px solid $border;
    border-radius: 8px;
    background-color: $surface;
    outline: none;
    padding: 4px;
    selection-background-color: $primary_bg;
    selection-color: $text;
}
QComboBox QAbstractItemView::item { padding: 6px 10px; border-radius: 5px; }

/* ══ 滑块 ══ */
QSlider::groove:horizontal {
    height: 4px;
    background: $border;
    border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                stop:0 $primary, stop:1 $accent2);
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #FFFFFF;
    border: 2px solid $primary;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}
QSlider::handle:horizontal:hover { background: $primary_hover; }

/* ══ 分隔条 ══ */
QSplitter::handle { background: transparent; }
QSplitter::handle:hover { background: $primary_bg; }
QSplitter::handle:horizontal { width: 5px; }
QSplitter::handle:vertical { height: 5px; }

/* ══ 文本浏览 ══ */
QTextBrowser {
    border: 1px solid $border;
    border-radius: 8px;
    background-color: $surface;
    color: $text;
}

/* ══ 分组框 ══ */
QGroupBox {
    border: 1px solid $border;
    border-radius: 10px;
    background-color: $surface;
    margin-top: 14px;
    padding-top: 10px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    top: -8px;
    padding: 0 8px;
    color: $text_secondary;
    background-color: $bg;
    font-size: 12px;
}

/* ══ 复选框 ══ */
QCheckBox { spacing: 8px; color: $text; }
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid $border_strong;
    border-radius: 4px;
    background-color: $surface_alt;
}
QCheckBox::indicator:hover { border-color: $primary; }
QCheckBox::indicator:checked {
    background-color: $primary;
    border-color: $primary;
}
QCheckBox::indicator:checked:hover { background-color: $primary_hover; }

/* ══ 菜单 ══ */
QMenu {
    background-color: $surface;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 6px;
}
QMenu::item {
    padding: 7px 26px 7px 12px;
    border-radius: 6px;
    color: $text;
}
QMenu::item:selected { background-color: $primary_bg; color: $primary; }
QMenu::item:disabled { color: $text_muted; }
QMenu::separator { height: 1px; background: $border; margin: 5px 8px; }

/* ══ 工具提示 ══ */
QToolTip {
    background-color: $tooltip_bg;
    color: $tooltip_text;
    border: 1px solid $border;
    border-radius: 6px;
    padding: 5px 9px;
    font-size: 12px;
}

/* ══ 总结卡片 ══ */
QFrame#chatPanel {
    background-color: $surface;
    border: 1px solid $border;
    border-radius: 12px;
}
QFrame#chatPanel QLabel { background: transparent; }
QFrame#cardFrame {
    background-color: $surface;
    border: 1px solid $border;
    border-radius: 12px;
}
QFrame#cardFrame:hover {
    background-color: $surface_alt;
    border-color: $primary;
}
QFrame#cardFrame QLabel { background: transparent; }
QFrame#cardAccent {
    border: none;
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                      stop:0 $primary, stop:1 $accent2);
    border-radius: 11px 11px 0 0;
    min-height: 5px;
    max-height: 5px;
}

/* ══ 聊天气泡 ══ */
QFrame#bubbleUser {
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                      stop:0 $primary, stop:1 $primary_active);
    border-radius: 12px;
}
QFrame#bubbleUser QLabel { color: #FFFFFF; background: transparent; }
QFrame#bubbleAi {
    background-color: $surface_alt;
    border: 1px solid $border;
    border-radius: 12px;
}
QFrame#bubbleAi QLabel { color: $text; background: transparent; }
QFrame#bubbleThinking {
    background-color: $surface_alt;
    border: 1px dashed $border_strong;
    border-radius: 12px;
}
QFrame#bubbleThinking QLabel { color: $text_muted; background: transparent; }

/* ══ 通用文字层级 ══ */
QLabel#muted { color: $text_muted; font-size: 12px; }
QLabel#secondary { color: $text_secondary; font-size: 12px; }
QLabel#accent { color: $primary; }
QLabel#emptyHint { color: $text_muted; font-size: 14px; }
QLabel#timeLink { color: $primary; font-size: 12px; }
QLabel#timeLink:hover { color: $primary_hover; }
QPushButton#timeLinkBtn {
    background: transparent;
    border: none;
    color: $primary;
    font-size: 12px;
    font-weight: 500;
    text-align: left;
    padding: 2px 0;
}
QPushButton#timeLinkBtn:hover { color: $primary_hover; }
QPushButton#timeLinkBtn:pressed { color: $primary_active; }

/* ══ 拖拽导入提示 ══ */
QWidget#dragOverlay {
    background-color: rgba(8, 12, 22, 0.60);
}
QFrame#dragHint {
    background-color: $surface;
    border: 3px dashed $primary;
    border-radius: 16px;
}
QFrame#dragHint QLabel {
    background: transparent;
    border: none;
    color: $text;
    font-size: 16px;
    font-weight: 600;
}

/* ══ 支持作者 / 关于 ══ */
QLabel#headline { font-size: 15px; font-weight: 600; color: $text; }
QFrame#qrPage {
    background-color: $surface_alt;
    border: 1px solid $border;
    border-radius: 12px;
}
QPushButton#sponsorBtn {
    background-color: $surface_alt;
    color: $text_secondary;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: normal;
}
QPushButton#sponsorBtn:hover {
    background-color: $primary_bg;
    border-color: $primary;
    color: $primary;
}

/* ══ 帮助窗口 ══ */
QListWidget#chapterList {
    border: 1px solid $border;
    border-radius: 8px;
    background-color: $surface;
    outline: none;
}
QListWidget#chapterList::item {
    padding: 9px 14px;
    border: none;
    border-radius: 6px;
    color: $text_secondary;
    font-size: 13px;
}
QListWidget#chapterList::item:hover { background-color: $surface_alt; color: $text; }
QListWidget#chapterList::item:selected {
    background-color: $primary_bg;
    border-left: 3px solid $primary;
    color: $primary;
}
QTextBrowser#helpBrowser {
    border: 1px solid $border;
    border-radius: 8px;
    background-color: $surface;
    padding: 6px;
}
QTextBrowser#helpBrowser h2 { color: $text; font-size: 17px; }
QTextBrowser#helpBrowser h3 { color: $primary; font-size: 14px; }
QTextBrowser#helpBrowser a { color: $primary; }
""")


# ───────────────────────────── 接口 ─────────────────────────────

class ThemeProxyStyle(QProxyStyle):
    """Fusion 基座 + 自绘下拉箭头，颜色跟随主题。"""

    def __init__(self, theme: str = "dark"):
        super().__init__("Fusion")
        self.theme = theme

    def drawPrimitive(self, element, option, painter, widget=None):
        if element == QStyle.PrimitiveElement.PE_IndicatorButtonDropDown:
            color = QColor(PALETTES[self.theme]["text_secondary"])
            r = option.rect
            x = r.center().x()
            y = r.center().y() - 2
            painter.save()
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            painter.drawPolygon(
                QPolygonF([QPointF(x - 5, y), QPointF(x + 5, y), QPointF(x, y + 5)])
            )
            painter.restore()
            return
        if element == QStyle.PrimitiveElement.PE_IndicatorArrowDown and (
            isinstance(widget, QToolButton) and widget.menu() is not None
        ):
            pal = PALETTES[self.theme]
            enabled = widget.isEnabled()
            color = QColor(pal["text_secondary"] if enabled else pal["text_muted"])
            r = option.rect
            x = r.center().x()
            y = r.center().y() - 2
            painter.save()
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            painter.drawPolygon(
                QPolygonF([QPointF(x - 4, y), QPointF(x + 4, y), QPointF(x, y + 4)])
            )
            painter.restore()
            return
        super().drawPrimitive(element, option, painter, widget)


def qss_for(theme: str) -> str:
    palette = PALETTES.get(theme, DARK)
    return _QSS_TEMPLATE.substitute(palette)


def apply_theme(app, theme: str = "dark") -> None:
    """应用主题到 QApplication：设置 Fusion proxy style + 全局 QSS。"""
    global _current_theme
    theme = theme if theme in PALETTES else "dark"
    _current_theme = theme
    app.setStyle(ThemeProxyStyle(theme))
    app.setStyleSheet(qss_for(theme))


def get_palette() -> dict:
    """返回当前主题色板，供代码内动态取色。"""
    return PALETTES[_current_theme]


def current_theme() -> str:
    """返回当前主题名：'light' 或 'dark'。"""
    return _current_theme
