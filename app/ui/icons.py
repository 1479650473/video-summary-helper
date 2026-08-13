"""自绘线性图标：工具栏/播放控制/应用图标，颜色统一跟随主题。"""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)


def _canvas(size: int) -> tuple[QPixmap, QPainter]:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    return pm, p


def _line_pen(p: QPainter, color: str, size: int, width_ratio: float = 0.11) -> None:
    pen = QPen(QColor(color))
    pen.setWidthF(max(1.4, size * width_ratio))
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)


def icon_folder(color: str, size: int = 48) -> QIcon:
    pm, p = _canvas(size)
    _line_pen(p, color, size)
    w = size
    top = QRectF(w * 0.08, w * 0.28, w * 0.84, w * 0.56)
    tab = QRectF(w * 0.08, w * 0.24, w * 0.30, w * 0.12)
    p.drawRoundedRect(top, w * 0.06, w * 0.06)
    p.drawRoundedRect(tab, w * 0.04, w * 0.04)
    p.end()
    return QIcon(pm)


def icon_refresh(color: str, size: int = 48) -> QIcon:
    pm, p = _canvas(size)
    _line_pen(p, color, size)
    w = size
    rect = QRectF(w * 0.16, w * 0.16, w * 0.62, w * 0.62)
    p.drawArc(rect, 30 * 16, 300 * 16)
    head = QPolygonF(
        [
            QPointF(w * 0.86, w * 0.26),
            QPointF(w * 0.86, w * 0.46),
            QPointF(w * 0.66, w * 0.36),
        ]
    )
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawPolygon(head)
    p.end()
    return QIcon(pm)


def icon_stop(color: str, size: int = 48) -> QIcon:
    pm, p = _canvas(size)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    w = size
    p.drawRoundedRect(QRectF(w * 0.28, w * 0.28, w * 0.44, w * 0.44), w * 0.06, w * 0.06)
    p.end()
    return QIcon(pm)


def icon_export(color: str, size: int = 48) -> QIcon:
    pm, p = _canvas(size)
    w = size
    _line_pen(p, color, size)
    tray = QRectF(w * 0.16, w * 0.42, w * 0.68, w * 0.40)
    p.drawRoundedRect(tray, w * 0.05, w * 0.05)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    shaft = QPolygonF(
        [
            QPointF(w * 0.50, w * 0.10),
            QPointF(w * 0.50, w * 0.36),
            QPointF(w * 0.38, w * 0.26),
        ]
    )
    p.drawPolygon(shaft)
    p.drawRoundedRect(QRectF(w * 0.44, w * 0.07, w * 0.12, w * 0.06), 2, 2)
    p.end()
    return QIcon(pm)


def make_gear_icon(size: int = 48, color: str = "#97A1B5") -> QIcon:
    pm, p = _canvas(size)
    c = QColor(color)
    w = size
    cx = cy = w / 2
    outer = w * 0.40
    inner = w * 0.27
    hole = w * 0.10
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    for i in range(8):
        angle = i * 45
        p.save()
        p.translate(cx, cy)
        p.rotate(angle)
        p.drawRoundedRect(
            QRectF(-w * 0.045, -w * 0.36, w * 0.09, w * 0.18), 2, 2
        )
        p.restore()
    p.drawEllipse(QRectF(cx - outer, cy - outer, outer * 2, outer * 2))
    p.setCompositionMode(QPainter.CompositionMode_Clear)
    p.drawEllipse(QRectF(cx - inner, cy - inner, inner * 2, inner * 2))
    p.setCompositionMode(QPainter.CompositionMode_SourceOver)
    p.setBrush(c)
    p.drawEllipse(QRectF(cx - hole, cy - hole, hole * 2, hole * 2))
    p.end()
    return QIcon(pm)


def icon_info(color: str, size: int = 48) -> QIcon:
    pm, p = _canvas(size)
    _line_pen(p, color, size)
    w = size
    p.drawEllipse(QRectF(w * 0.12, w * 0.12, w * 0.76, w * 0.76))
    p.drawLine(QPointF(w * 0.5, w * 0.42), QPointF(w * 0.5, w * 0.5))
    p.drawLine(QPointF(w * 0.5, w * 0.5), QPointF(w * 0.5, w * 0.66))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawEllipse(QRectF(w * 0.44, w * 0.30, w * 0.12, w * 0.12))
    p.end()
    return QIcon(pm)


def icon_play(color: str, size: int = 48) -> QIcon:
    pm, p = _canvas(size)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    w = size
    p.drawPolygon(
        QPolygonF(
            [
                QPointF(w * 0.34, w * 0.20),
                QPointF(w * 0.34, w * 0.80),
                QPointF(w * 0.80, w * 0.50),
            ]
        )
    )
    p.end()
    return QIcon(pm)


def icon_pause(color: str, size: int = 48) -> QIcon:
    pm, p = _canvas(size)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    w = size
    p.drawRoundedRect(QRectF(w * 0.24, w * 0.18, w * 0.18, w * 0.64), w * 0.04, w * 0.04)
    p.drawRoundedRect(QRectF(w * 0.58, w * 0.18, w * 0.18, w * 0.64), w * 0.04, w * 0.04)
    p.end()
    return QIcon(pm)


def icon_skip(direction: str, color: str, size: int = 48) -> QIcon:
    pm, p = _canvas(size)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    w = size
    bar_x = w * 0.16 if direction == "back" else w * 0.66
    p.drawRoundedRect(
        QRectF(bar_x, w * 0.20, w * 0.11, w * 0.60), w * 0.03, w * 0.03
    )
    if direction == "back":
        pts = [
            QPointF(w * 0.72, w * 0.26),
            QPointF(w * 0.72, w * 0.74),
            QPointF(w * 0.30, w * 0.50),
        ]
    else:
        pts = [
            QPointF(w * 0.28, w * 0.26),
            QPointF(w * 0.28, w * 0.74),
            QPointF(w * 0.70, w * 0.50),
        ]
    p.drawPolygon(QPolygonF(pts))
    p.end()
    return QIcon(pm)


def icon_volume(color: str, size: int = 48) -> QIcon:
    pm, p = _canvas(size)
    _line_pen(p, color, size, 0.12)
    w = size
    body = QPolygonF(
        [
            QPointF(w * 0.24, w * 0.34),
            QPointF(w * 0.42, w * 0.34),
            QPointF(w * 0.62, w * 0.18),
            QPointF(w * 0.62, w * 0.82),
            QPointF(w * 0.42, w * 0.66),
            QPointF(w * 0.24, w * 0.66),
        ]
    )
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawPolygon(body)
    _line_pen(p, color, size, 0.10)
    p.drawArc(QRectF(w * 0.52, w * 0.26, w * 0.30, w * 0.48), -60 * 16, 120 * 16)
    p.end()
    return QIcon(pm)


def make_app_icon(size: int = 256) -> QIcon:
    """蓝紫渐变圆角底 + 白色「视」字，窗口/任务栏图标。"""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QColor("#3D8BFF"))
    grad.setColorAt(1.0, QColor("#7C5CFC"))
    path = QPainterPath()
    radius = size * 0.18
    path.addRoundedRect(QRectF(0, 0, size, size), radius, radius)
    p.fillPath(path, grad)

    font = QFont("Microsoft YaHei", int(size * 0.42))
    font.setBold(True)
    p.setFont(font)
    p.setPen(QColor("#FFFFFF"))
    p.drawText(QRectF(0, 0, size, size), Qt.AlignCenter, "视")
    p.end()
    return QIcon(pm)


def icon_heart(color: str, size: int = 48) -> QIcon:
    pm, p = _canvas(size)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    w = size
    path = QPainterPath()
    path.moveTo(w * 0.50, w * 0.88)
    path.cubicTo(w * 0.14, w * 0.60, w * 0.10, w * 0.28, w * 0.30, w * 0.22)
    path.cubicTo(w * 0.40, w * 0.19, w * 0.47, w * 0.28, w * 0.50, w * 0.38)
    path.cubicTo(w * 0.53, w * 0.28, w * 0.60, w * 0.19, w * 0.70, w * 0.22)
    path.cubicTo(w * 0.90, w * 0.28, w * 0.86, w * 0.60, w * 0.50, w * 0.88)
    p.drawPath(path)
    p.end()
    return QIcon(pm)


def icon_help(color: str, size: int = 48) -> QIcon:
    pm, p = _canvas(size)
    _line_pen(p, color, size)
    w = size
    p.drawEllipse(QRectF(w * 0.12, w * 0.12, w * 0.76, w * 0.76))
    p.drawArc(QRectF(w * 0.30, w * 0.26, w * 0.26, w * 0.22), 20 * 16, 230 * 16)
    p.drawLine(QPointF(w * 0.50, w * 0.50), QPointF(w * 0.50, w * 0.62))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawEllipse(QRectF(w * 0.44, w * 0.70, w * 0.12, w * 0.12))
    p.end()
    return QIcon(pm)


def tool_icons(palette: dict) -> dict:
    """当前主题下工具栏图标集合。"""
    col = palette["text_secondary"]
    return {
        "import": icon_folder(col),
        "retranscribe": icon_refresh(col),
        "stop": icon_stop(col),
        "export": icon_export(col),
        "settings": make_gear_icon(color=col),
        "about": icon_info(col),
        "support": icon_heart(col),
        "help": icon_help(col),
    }


def player_icons(palette: dict) -> dict:
    """当前主题下播放控制图标集合。"""
    col = palette["text_secondary"]
    return {
        "play": icon_play("#FFFFFF"),
        "pause": icon_pause("#FFFFFF"),
        "back": icon_skip("back", col),
        "fwd": icon_skip("fwd", col),
        "volume": icon_volume(col),
    }
