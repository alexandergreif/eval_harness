"""Fetch YouTube transcripts for the harness-engineering videos.

Usage: python scripts/fetch_transcripts.py
Outputs: raw/research/anthropic-harness-transcript.txt
         raw/research/openai-harness-transcript.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    NoTranscriptFound,
    TranscriptsDisabled,
)

VIDEOS = [
    ("K4-flzsPraE", "anthropic-harness-transcript.txt"),
    ("am_oeAoUhew", "openai-harness-transcript.txt"),
]

OUT_DIR = Path(__file__).resolve().parent.parent / "raw" / "research"


def fetch(video_id: str) -> str:
    api = YouTubeTranscriptApi()
    try:
        fetched = api.fetch(video_id, languages=["en", "en-US", "en-GB", "de"])
    except (NoTranscriptFound, TranscriptsDisabled) as exc:
        return f"[ERROR fetching {video_id}: {type(exc).__name__}: {exc}]"
    return "\n".join(snippet.text for snippet in fetched)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for vid, fname in VIDEOS:
        print(f"Fetching {vid} -> {fname}", file=sys.stderr)
        text = fetch(vid)
        (OUT_DIR / fname).write_text(text, encoding="utf-8")
        print(f"  wrote {len(text):,} chars", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
