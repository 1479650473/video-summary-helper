import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from app import config
from app.models import Record, ReviewItem, Segment


def _seg_to_dict(s: Segment) -> dict:
    return {"start": s.start, "end": s.end, "text": s.text}


def _item_to_dict(it: ReviewItem) -> dict:
    return {
        "title": it.title,
        "time_range": it.time_range,
        "problem": it.problem,
        "suggestion": it.suggestion,
        "priority": it.priority,
    }


def _record_to_dict(r: Record) -> dict:
    return {
        "id": r.id,
        "video_name": r.video_name,
        "video_path": r.video_path,
        "created_at": r.created_at,
        "duration": r.duration,
        "language": r.language,
        "wav_path": r.wav_path,
        "segments": [_seg_to_dict(s) for s in r.segments],
        "items": [_item_to_dict(it) for it in r.items],
        "followup": r.followup,
    }


def _record_from_dict(d: dict) -> Record:
    return Record(
        id=str(d.get("id", "")),
        video_name=str(d.get("video_name", "")),
        video_path=str(d.get("video_path", "")),
        created_at=str(d.get("created_at", "")),
        duration=float(d.get("duration", 0) or 0),
        language=str(d.get("language", "")),
        wav_path=str(d.get("wav_path", "")),
        segments=[
            Segment(
                start=float(s.get("start", 0) or 0),
                end=float(s.get("end", 0) or 0),
                text=str(s.get("text", "")),
            )
            for s in d.get("segments", [])
        ],
        items=[
            ReviewItem(
                title=str(it.get("title", "")),
                time_range=str(it.get("time_range", "")),
                problem=str(it.get("problem", "")),
                suggestion=str(it.get("suggestion", "")),
                priority=str(it.get("priority", "中")),
            )
            for it in d.get("items", [])
        ],
        followup=list(d.get("followup", [])),
    )


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def load_records() -> list[Record]:
    if not config.RECORDS_FILE.exists():
        return []
    try:
        data = json.loads(config.RECORDS_FILE.read_text(encoding="utf-8"))
        return [_record_from_dict(d) for d in data.get("records", [])]
    except (json.JSONDecodeError, OSError, TypeError, ValueError):
        return []


def save_records(records: list[Record]) -> None:
    payload = {"records": [_record_to_dict(r) for r in records]}
    config.RECORDS_FILE.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def upsert_record(record: Record, records: list[Record]) -> list[Record]:
    """同一视频路径的旧记录用新快照覆盖（保留原 id），否则追加（生成新 id）。"""
    for i, r in enumerate(records):
        if r.video_path == record.video_path:
            record.id = r.id
            records[i] = record
            return records
    if not record.id:
        record.id = uuid.uuid4().hex
    records.append(record)
    return records


def delete_record(records: list[Record], record_id: str) -> list[Record]:
    return [r for r in records if r.id != record_id]


def find_record(records: list[Record], record_id: str) -> Optional[Record]:
    for r in records:
        if r.id == record_id:
            return r
    return None
