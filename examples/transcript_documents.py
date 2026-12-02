"""Turn native caption dataset rows into documents with video and time citations."""
import json
import math
from pathlib import Path
import re

VIDEO = re.compile(r"https://(?:www\.)?tiktok\.com(/@[A-Za-z0-9_.]+/(?:video|photo)/([0-9]{10,20}))/?(?:[?#].*)?", re.I)


def text(value):
    return value.strip() if isinstance(value, str) else ""


def seconds(value):
    return type(value) in (int, float) and 0 <= value < 1e9 and math.isfinite(value)


def records(rows):
    """Yield (ID, text, metadata) for each usable caption segment or untimed transcript."""
    if not isinstance(rows, list):
        raise ValueError("Expected a JSON array exported from TikTok Transcripts.")
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        match = VIDEO.fullmatch(text(row.get("videoUrl")))
        if not match:
            continue
        video_id = match[2]
        if row.get("videoId") is not None and str(row["videoId"]) != video_id:
            continue
        track = text(row.get("language")) or "und"
        base = {
            "source": "https://www.tiktok.com" + match[1],
            "video_id": video_id,
            "language": track,
            "caption_source": text(row.get("captionSource")),
            "author": text(row.get("authorUsername")),
            "posted_at": text(row.get("postedAt")),
        }
        prefix = f"tiktok:{video_id}:{track}"
        segments = row.get("segments")
        timed = False
        if isinstance(segments, list):
            for index, segment in enumerate(segments):
                if not isinstance(segment, dict):
                    continue
                start, end = segment.get("start"), segment.get("end")
                body = text(segment.get("text"))
                if not (body and seconds(start) and seconds(end) and start <= end):
                    continue
                timed = True
                key = f"{prefix}:{index}:{start:.3f}-{end:.3f}"
                if key not in seen:
                    seen.add(key)
                    yield key, body, dict(base, start_seconds=start, end_seconds=end)
        body = text(row.get("transcript"))
        key = f"{prefix}:full"
        if not timed and body and key not in seen:
            seen.add(key)
            yield key, body, base


def read_records(path):
    return records(json.loads(Path(path).read_text(encoding="utf-8")))
