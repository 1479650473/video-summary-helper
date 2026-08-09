from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH

from app.models import ReviewItem, Segment

PRIORITY_RANK = {"高": 0, "中": 1, "低": 2}


def _sorted(items: list[ReviewItem]) -> list[ReviewItem]:
    return sorted(items, key=lambda it: PRIORITY_RANK.get(it.priority, 9))


def _fmt_ts(seconds: float) -> str:
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"


def export_transcript_txt(
    segments: list[Segment], out_path: str, video_name: str = ""
) -> None:
    """导出字幕为纯文本：逐行 [mm:ss] 内容。"""
    lines = []
    if video_name:
        lines.append(f"来源视频：{video_name}\n")
    lines += [f"[{_fmt_ts(s.start)}] {s.text}" for s in segments]
    Path(out_path).write_text("\n".join(lines), encoding="utf-8")


def build_followup_section(followup: list[dict]) -> list[str]:
    """把追问记录（[{"role","content"}]）转成文档章节文本。"""
    if not followup:
        return []
    lines = ["---", "", "## 追问记录", ""]
    for msg in followup:
        role = "我" if msg.get("role") == "user" else "AI"
        lines.append(f"- **{role}**：{msg.get('content', '')}")
    return lines + [""]


def export_markdown(
    items: list[ReviewItem],
    out_path: str,
    video_name: str = "",
    followup: list[dict] | None = None,
    labels: dict | None = None,
    export_title: str = "论文修改意见摘要",
) -> None:
    labels = labels or {
        "title": "标题",
        "time": "视频位置",
        "desc": "问题",
        "action": "修改建议",
        "priority": "优先级",
    }
    lines = [f"# {export_title}", ""]
    if video_name:
        lines += [f"来源视频：{video_name}", ""]
    lines += [f"共 {len(items)} 条", "", "---", ""]
    for i, it in enumerate(_sorted(items), 1):
        lines += [
            f"## {i}. {it.title}",
            "",
            f"- **{labels['priority']}**：{it.priority}",
            f"- **{labels['time']}**：{it.time_range}",
            f"- **{labels['desc']}**：{it.problem}",
            f"- **{labels['action']}**：{it.suggestion}",
            "",
            "---",
            "",
        ]
    if followup:
        lines += build_followup_section(followup)
    Path(out_path).write_text("\n".join(lines), encoding="utf-8")


def export_docx(
    items: list[ReviewItem],
    out_path: str,
    video_name: str = "",
    followup: list[dict] | None = None,
    labels: dict | None = None,
    export_title: str = "论文修改意见摘要",
) -> None:
    labels = labels or {
        "title": "标题",
        "time": "视频位置",
        "desc": "问题",
        "action": "修改建议",
        "priority": "优先级",
    }
    doc = Document()
    h = doc.add_heading(export_title, level=1)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if video_name:
        p = doc.add_paragraph(f"来源视频：{video_name}")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph(f"共 {len(items)} 条")

    for i, it in enumerate(_sorted(items), 1):
        doc.add_heading(f"{i}. {it.title}", level=2)
        table = doc.add_table(rows=4, cols=2)
        table.style = "Light Grid Accent 1"
        rows = [
            (labels["priority"], it.priority),
            (labels["time"], it.time_range),
            (labels["desc"], it.problem),
            (labels["action"], it.suggestion),
        ]
        for (label, value), row in zip(rows, table.rows):
            row.cells[0].text = label
            row.cells[0].width = docx_cm(2.5)
            row.cells[1].text = value
        doc.add_paragraph()

    if followup:
        doc.add_heading("追问记录", level=2)
        for msg in followup:
            role = "我" if msg.get("role") == "user" else "AI"
            p = doc.add_paragraph()
            run = p.add_run(f"{role}：")
            run.bold = True
            p.add_run(msg.get("content", ""))
    doc.save(out_path)


def docx_cm(cm: float):
    from docx.shared import Cm

    return Cm(cm)
