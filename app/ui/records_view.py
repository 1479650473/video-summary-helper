from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app import config
from app.models import Record
from app.ui.styles import get_palette


def _fmt_dur(sec: float) -> str:
    m = int(sec // 60)
    s = int(sec % 60)
    return f"{m}:{s:02d}" if m else f"{s:02d}"


class DataManageDialog(QDialog):
    """数据管理：勾选删除音频提取文件与识别模型。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("数据管理")
        self.setMinimumSize(520, 420)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("勾选要删除的项目（删除后不可恢复）："))

        self.tbl = QTableWidget(0, 3)
        self.tbl.setHorizontalHeaderLabels(["项目", "大小", "说明"])
        self.tbl.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tbl.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.tbl.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.tbl.verticalHeader().setVisible(False)
        self.tbl.setSelectionBehavior(QAbstractItemView.SelectRows)
        layout.addWidget(self.tbl, 1)

        self.lbl_nodata = QLabel("没有可清理的数据")
        self.lbl_nodata.setObjectName("muted")
        self.lbl_nodata.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_nodata)

        self._paths: list[str] = []
        self._load_items()

        buttons = QDialogButtonBox()
        btn_delete = buttons.addButton("删除选中", QDialogButtonBox.DestructiveRole)
        btn_delete.setObjectName("dangerBtn")
        btn_delete.clicked.connect(self._delete_selected)
        btn_close = buttons.addButton(QDialogButtonBox.Close)
        btn_close.setObjectName("secondaryBtn")
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _load_items(self) -> None:
        rows = []
        for f in sorted(config.WORK_DIR.glob("*.wav")):
            rows.append((str(f), f.stat().st_size, f"{f.name}（音频提取文件）"))
        for d in sorted(config.WORK_DIR.glob("models/*")):
            if not d.is_dir():
                continue
            total = sum(p.stat().st_size for p in d.rglob("*") if p.is_file())
            rows.append((str(d), total, f"{d.name}（识别模型，删除后需重新下载）"))
        self.tbl.setRowCount(len(rows))
        self._paths = [r[0] for r in rows]
        for i, (path, size, desc) in enumerate(rows):
            check = QTableWidgetItem("")
            check.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            check.setCheckState(Qt.Unchecked)
            check.setData(Qt.UserRole, path)
            self.tbl.setItem(i, 0, check)
            size_item = QTableWidgetItem(f"{size / 1024 / 1024:.1f} MB")
            size_item.setFlags(Qt.ItemIsEnabled)
            self.tbl.setItem(i, 1, size_item)
            desc_item = QTableWidgetItem(desc)
            desc_item.setFlags(Qt.ItemIsEnabled)
            self.tbl.setItem(i, 2, desc_item)
        if not rows:
            self.tbl.setVisible(False)
            self.lbl_nodata.setVisible(True)
        else:
            self.tbl.setVisible(True)
            self.lbl_nodata.setVisible(False)

    def _delete_selected(self) -> None:
        targets = []
        for row in range(self.tbl.rowCount()):
            item = self.tbl.item(row, 0)
            if item and item.checkState() == Qt.Checked:
                targets.append(item.data(Qt.UserRole))
        if not targets:
            QMessageBox.information(self, "提示", "请先勾选要删除的项目")
            return
        ret = QMessageBox.question(
            self, "确认删除", f"确定删除选中的 {len(targets)} 个项目吗？删除后不可恢复。"
        )
        if ret != QMessageBox.Yes:
            return
        from app.services import record_store

        records = record_store.load_records()
        changed = False
        for path in targets:
            p = Path(path)
            if p.is_file():
                p.unlink(missing_ok=True)
            elif p.is_dir():
                import shutil

                shutil.rmtree(p, ignore_errors=True)
            for rec in records:
                if rec.wav_path == path:
                    rec.wav_path = ""
                    changed = True
        if changed:
            record_store.save_records(records)
        self.accept()


class RecordsView(QWidget):
    """处理记录：表格展示历史，可载入/删除，含搜索筛选、数据管理入口。"""

    record_load_requested = Signal(str)
    record_deleted = Signal(str, bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._records: list[Record] = []
        self._search_text = ""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        top = QHBoxLayout()
        top.addWidget(QLabel("<b>处理记录</b>"))
        hint = QLabel("双击载入，右键更多操作")
        hint.setObjectName("muted")
        top.addWidget(hint)
        top.addStretch(1)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索视频名称…")
        self.search_input.setFixedWidth(200)
        self.search_input.textChanged.connect(self._on_search)
        top.addWidget(self.search_input)

        self.btn_manage = QPushButton("数据管理")
        self.btn_manage.setObjectName("secondaryBtn")
        self.btn_manage.clicked.connect(self.open_data_manage)
        top.addWidget(self.btn_manage)
        layout.addLayout(top)

        self.tbl = QTableWidget(0, 5)
        self.tbl.setHorizontalHeaderLabels(["视频", "处理时间", "时长", "字幕数", "修改意见"])
        self.tbl.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tbl.verticalHeader().setVisible(False)
        self.tbl.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tbl.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tbl.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tbl.setSortingEnabled(True)
        self.tbl.setAlternatingRowColors(True)
        self.tbl.itemDoubleClicked.connect(self._on_double_clicked)
        self.tbl.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tbl.customContextMenuRequested.connect(self._on_context_menu)
        layout.addWidget(self.tbl, 1)

        self.lbl_empty = QLabel("暂无处理记录。导入视频并完成转写后，记录会自动出现在这里。")
        self.lbl_empty.setObjectName("emptyHint")
        self.lbl_empty.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_empty)

    def set_records(self, records: list[Record]) -> None:
        self._records = records
        self._apply_filter()

    def _apply_filter(self) -> None:
        records = self._records
        if self._search_text:
            keyword = self._search_text.lower()
            records = [r for r in records if keyword in r.video_name.lower()]

        self.tbl.setSortingEnabled(False)
        self.tbl.setRowCount(len(records))
        self.lbl_empty.setVisible(not records)
        self.tbl.setVisible(bool(records))

        for i, r in enumerate(records):
            name = QTableWidgetItem(r.video_name)
            name.setData(Qt.UserRole, r.id)
            name.setToolTip(r.video_path)
            time_item = QTableWidgetItem(r.created_at)
            dur_item = QTableWidgetItem(_fmt_dur(r.duration))
            seg_item = QTableWidgetItem(str(len(r.segments)))
            item_count = QTableWidgetItem(str(len(r.items)))
            if r.items:
                item_count.setForeground(QColor(get_palette()["primary"]))
            self.tbl.setItem(i, 0, name)
            self.tbl.setItem(i, 1, time_item)
            self.tbl.setItem(i, 2, dur_item)
            self.tbl.setItem(i, 3, seg_item)
            self.tbl.setItem(i, 4, item_count)

        self.tbl.setSortingEnabled(True)

    def _on_search(self, text: str) -> None:
        self._search_text = text.strip()
        self._apply_filter()

    def _selected_id(self) -> str | None:
        row = self.tbl.currentRow()
        if row < 0:
            return None
        item = self.tbl.item(row, 0)
        return item.data(Qt.UserRole) if item else None

    def _on_double_clicked(self, item) -> None:
        record_id = self._selected_id()
        if record_id:
            self.record_load_requested.emit(record_id)

    def _on_context_menu(self, pos) -> None:
        record_id = self._selected_id()
        if not record_id:
            return
        menu = QMenu(self)
        act_load = menu.addAction("载入查看")
        act_delete = menu.addAction("删除记录…")
        action = menu.exec(self.tbl.viewport().mapToGlobal(pos))
        if action == act_load:
            self.record_load_requested.emit(record_id)
        elif action == act_delete:
            self._confirm_delete(record_id)

    def _confirm_delete(self, record_id: str) -> None:
        from app.services import record_store

        records = record_store.load_records()
        rec = record_store.find_record(records, record_id)
        if not rec:
            return
        delete_wav = False
        if rec.wav_path and Path(rec.wav_path).exists():
            ret = QMessageBox.question(
                self,
                "删除记录",
                f"删除记录「{rec.video_name}」？\n\n同时删除音频文件 {Path(rec.wav_path).name} 吗？",
                QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
            )
            if ret == QMessageBox.Cancel:
                return
            delete_wav = ret == QMessageBox.Yes
        else:
            ret = QMessageBox.question(
                self, "删除记录", f"删除记录「{rec.video_name}」？"
            )
            if ret != QMessageBox.Yes:
                return
        self.record_deleted.emit(record_id, delete_wav)

    def open_data_manage(self) -> None:
        dlg = DataManageDialog(self)
        if dlg.exec():
            self.record_deleted.emit("", False)
