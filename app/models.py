from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Segment:
    """单条字幕片段，start/end 单位为秒。"""

    start: float
    end: float
    text: str


@dataclass
class TranscriptResult:
    language: str
    duration: float
    segments: list[Segment] = field(default_factory=list)

    @property
    def full_text(self) -> str:
        return "\n".join(s.text for s in self.segments)


@dataclass
class ReviewItem:
    """AI 提炼出的一条修改意见。"""

    title: str
    time_range: str
    problem: str
    suggestion: str
    priority: str = "中"


@dataclass
class Task:
    """当前处理任务的状态。"""

    video_path: str = ""
    wav_path: str = ""
    transcript: Optional[TranscriptResult] = None
    items: list[ReviewItem] = field(default_factory=list)


@dataclass
class Record:
    """一条处理记录（完整快照，可离线回顾）。"""

    id: str
    video_name: str
    video_path: str
    created_at: str
    duration: float = 0.0
    language: str = ""
    wav_path: str = ""
    segments: list[Segment] = field(default_factory=list)
    items: list[ReviewItem] = field(default_factory=list)
    followup: list[dict] = field(default_factory=list)
