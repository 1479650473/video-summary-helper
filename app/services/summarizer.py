import json
import re
from typing import Callable, Optional

from openai import OpenAI

from app.models import ReviewItem

PAPER_PROMPT = """你是资深学术论文指导老师。用户会给你一段"论文修改指导视频/会议录音"的完整字幕文本（每行以 [mm:ss] 时间戳开头）。你的任务是从中提炼出所有具体的论文修改意见。

要求：
1. 只提炼与"论文修改"相关的实质内容（具体问题、具体建议、具体要求）。
2. 跳过客套话、无关闲聊、设备问题等。
3. 每条意见包含四个字段：
   - title: 一句话概括该意见（如"第三章数据来源需补充说明"）
   - time_range: 该意见对应的视频时间段，格式如 [03:25]-[04:10]（可给出多个时间段）
   - problem: 老师指出的具体问题
   - suggestion: 老师的修改建议或要求，尽量具体并保留原话关键表述
   - priority: 高/中/低（根据老师强调程度判断）
4. 严格以 JSON 对象输出，格式为：{"items":[{"title":"...","time_range":"...","problem":"...","suggestion":"...","priority":"高"}]}
5. 有多少条意见就提炼多少条，同一问题不要重复。"""

GENERAL_PROMPT = """你是视频内容分析助手。用户会给你一段视频的完整字幕文本（每行以 [mm:ss] 时间戳开头）。你的任务是从中提炼出视频的核心内容。

要求：
1. 提炼 5-12 条核心要点/金句/行动项，覆盖视频的主要内容。
2. 跳过客套话、设备调试、无关闲聊。
3. 每条包含四个字段：
   - title: 一句话概括该要点（如"供应链韧性受冲击的三个原因"）
   - time_range: 对应时间段，格式如 [03:25]-[04:10]
   - problem: 该要点的详细内容（信息、观点、论据，尽量完整）
   - suggestion: 行动项或延伸思考（无则留空字符串）
   - priority: 高/中/低（根据内容的重要程度）
4. 严格以 JSON 对象输出，格式为：{"items":[{"title":"...","time_range":"...","problem":"...","suggestion":"...","priority":"高"}]}"""

STUDY_PROMPT = """你是学习笔记助手。用户会给你一段课程/讲座视频的完整字幕文本（每行以 [mm:ss] 时间戳开头）。你的任务是把视频整理成结构化学习笔记。

要求：
1. 提炼核心概念、重要结论、典型示例、易错点，按视频讲述顺序组织。
2. 跳过寒暄、与内容无关的部分。
3. 每条包含四个字段：
   - title: 概念/结论的名称（如"深度学习中的梯度消失问题"）
   - time_range: 对应时间段，格式如 [03:25]-[04:10]
   - problem: 概念讲解/结论内容（尽量完整保留关键表述）
   - suggestion: 考点提示或延伸思考（无则留空字符串）
   - priority: 高/中/低（根据重要程度）
4. 严格以 JSON 对象输出，格式为：{"items":[{"title":"...","time_range":"...","problem":"...","suggestion":"...","priority":"高"}]}"""

MODES = {
    "paper": {
        "name": "论文修改意见",
        "prompt": PAPER_PROMPT,
        "labels": {
            "title": "标题",
            "time": "视频位置",
            "desc": "问题",
            "action": "修改建议",
            "priority": "优先级",
        },
        "export_title": "论文修改意见摘要",
    },
    "general": {
        "name": "通用视频总结",
        "prompt": GENERAL_PROMPT,
        "labels": {
            "title": "要点",
            "time": "视频位置",
            "desc": "内容",
            "action": "行动项",
            "priority": "重要性",
        },
        "export_title": "视频内容总结",
    },
    "study": {
        "name": "学习笔记",
        "prompt": STUDY_PROMPT,
        "labels": {
            "title": "概念/结论",
            "time": "视频位置",
            "desc": "讲解",
            "action": "考点/延伸",
            "priority": "重要程度",
        },
        "export_title": "学习笔记",
    },
}

DEFAULT_MODE = "paper"

FOLLOWUP_SYSTEM = """你是视频内容分析助手。之前已经根据视频字幕提炼了内容条目。
现在用户在基于这些条目继续提问，请用简洁、具体的中文回答；涉及具体位置时引用对应时间戳；如需引用字幕原文，保留原句。"""

_MAX_CHARS = 40000


def _client(settings: dict) -> OpenAI:
    return OpenAI(api_key=settings["api_key"], base_url=settings["base_url"])


def _build_user_prompt(text: str) -> str:
    return f"以下是视频字幕（每行 [mm:ss] 为时间戳）：\n\n{text}\n\n请提炼所有论文修改意见，按 JSON 输出。"


def _parse_items(content: str) -> list[ReviewItem]:
    """从模型输出中解析 items，容错处理（可能带 ```json 围栏或多余文字）。"""
    text = content.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1)
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        text = text[start : end + 1]
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return []
    items = data.get("items", []) if isinstance(data, dict) else []
    result: list[ReviewItem] = []
    for it in items:
        if not isinstance(it, dict):
            continue
        title = str(it.get("title", "")).strip()
        if not title:
            continue
        result.append(
            ReviewItem(
                title=title,
                time_range=str(it.get("time_range", "")).strip(),
                problem=str(it.get("problem", "")).strip(),
                suggestion=str(it.get("suggestion", "")).strip(),
                priority=str(it.get("priority", "中")).strip(),
            )
        )
    return result


def _chunk_text(text: str, max_chars: int = _MAX_CHARS) -> list[str]:
    """按行切分文本为不超过 max_chars 的块，避免切断字幕行。"""
    lines = text.split("\n")
    chunks: list[str] = []
    buf: list[str] = []
    size = 0
    for line in lines:
        if size + len(line) + 1 > max_chars and buf:
            chunks.append("\n".join(buf))
            buf = []
            size = 0
        buf.append(line)
        size += len(line) + 1
    if buf:
        chunks.append("\n".join(buf))
    return chunks


def summarize(
    transcript_text: str,
    settings: dict,
    progress_cb: Optional[Callable[[int, str], None]] = None,
) -> list[ReviewItem]:
    """把字幕文本发送给 LLM，按当前模式返回结构化条目列表。"""
    if not settings.get("api_key"):
        raise ValueError("请先在设置中配置 DeepSeek API Key")

    mode = MODES.get(settings.get("summary_mode", DEFAULT_MODE), MODES[DEFAULT_MODE])
    client = _client(settings)
    chunks = _chunk_text(transcript_text)
    total = len(chunks)

    all_items: list[ReviewItem] = []
    for i, chunk in enumerate(chunks):
        if progress_cb:
            progress_cb(int(i / total * 90) + 1, f"正在分析第 {i + 1}/{total} 段…")
        resp = client.chat.completions.create(
            model=settings["llm_model"],
            messages=[
                {"role": "system", "content": mode["prompt"]},
                {"role": "user", "content": _build_user_prompt(chunk)},
            ],
            temperature=0.3,
            response_format={"type": "json_object"},
        )
        items = _parse_items(resp.choices[0].message.content or "")
        all_items.extend(items)

    if progress_cb:
        progress_cb(100, "分析完成")
    return all_items


def ask_followup(
    transcript_text: str,
    items: list[ReviewItem],
    history: list[dict],
    question: str,
    settings: dict,
) -> str:
    """基于转写文本和已有条目进行追问，history 为 [{"role","content"}] 对话记录。"""
    if not settings.get("api_key"):
        raise ValueError("请先在设置中配置 DeepSeek API Key")

    items_text = "\n".join(
        f"- {it.title}（{it.time_range}）内容：{it.problem}；延伸：{it.suggestion}"
        for it in items
    )
    context = (
        f"【视频字幕（带时间戳）】\n{transcript_text[:30000]}\n\n"
        f"【已提炼的内容】\n{items_text or '（无）'}"
    )
    messages: list[dict] = [
        {"role": "system", "content": FOLLOWUP_SYSTEM},
        {"role": "user", "content": context},
        *history[-12:],
        {"role": "user", "content": question},
    ]
    client = _client(settings)
    resp = client.chat.completions.create(
        model=settings["llm_model"],
        messages=messages,
        temperature=0.3,
    )
    return resp.choices[0].message.content or ""
