from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

try:
    from youtube_transcript_api import (
        NoTranscriptFound,
        TranscriptsDisabled,
        VideoUnavailable,
        YouTubeTranscriptApi,
    )
except ImportError:
    NoTranscriptFound = Exception
    TranscriptsDisabled = Exception
    VideoUnavailable = Exception
    YouTubeTranscriptApi = None


PREFERRED_LANGUAGES = ["ja", "en"]
TRANSCRIPT_TEXT_PATH = Path("transcript.txt")
SEGMENTS_JSON_PATH = Path("segments.json")


class AppError(Exception):
    """Base class for user-facing application errors."""


class InvalidYouTubeUrlError(AppError):
    """Raised when the given URL cannot be parsed as a YouTube video URL."""


class TranscriptUnavailableError(AppError):
    """Raised when a transcript is not available for the requested video."""


class TranscriptFetchError(AppError):
    """Raised when transcript fetching fails for a reason other than no transcript."""


def extract_video_id(url: str) -> str:
    """Extract an 11-character YouTube video ID from supported URL formats."""
    parsed = urlparse(url.strip())
    host = parsed.netloc.lower()
    path_parts = [part for part in parsed.path.split("/") if part]

    if parsed.scheme not in {"http", "https"} or not host:
        raise InvalidYouTubeUrlError("URL形式が不正です。http:// または https:// のYouTube URLを指定してください。")

    if host in {"www.youtube.com", "youtube.com", "m.youtube.com"}:
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        elif len(path_parts) >= 2 and path_parts[0] == "shorts":
            video_id = path_parts[1]
        elif len(path_parts) >= 2 and path_parts[0] == "embed":
            video_id = path_parts[1]
        else:
            raise InvalidYouTubeUrlError("対応しているYouTube URLは watch / shorts / embed 形式です。")
    elif host == "youtu.be":
        if not path_parts:
            raise InvalidYouTubeUrlError("短縮URLに video_id が含まれていません。")
        video_id = path_parts[0]
    else:
        raise InvalidYouTubeUrlError("YouTubeのURLではありません。")

    if len(video_id) != 11:
        raise InvalidYouTubeUrlError("video_id を正しく抽出できませんでした。URLを確認してください。")

    return video_id


def fetch_transcript(video_id: str) -> list[dict[str, Any]]:
    """Fetch a transcript, preferring manual captions but accepting generated ones."""
    if YouTubeTranscriptApi is None:
        raise TranscriptFetchError(
            "youtube-transcript-api がインストールされていません。`pip install -r requirements.txt` を実行してください。"
        )

    try:
        transcript_api = YouTubeTranscriptApi()
        list_transcripts = getattr(transcript_api, "list", None)
        if callable(list_transcripts):
            transcript_list = list_transcripts(video_id)
        else:
            # Backward compatibility for older youtube-transcript-api releases.
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)

        for language_code in PREFERRED_LANGUAGES:
            try:
                transcript = transcript_list.find_transcript([language_code])
                return transcript.fetch()
            except NoTranscriptFound:
                pass

            try:
                generated = transcript_list.find_generated_transcript([language_code])
                return generated.fetch()
            except NoTranscriptFound:
                pass

        raise TranscriptUnavailableError(
            "字幕が見つかりませんでした。日本語・英語の手動字幕、自動生成字幕のいずれも利用できない可能性があります。"
        )
    except (TranscriptsDisabled, NoTranscriptFound) as exc:
        raise TranscriptUnavailableError(
            "この動画では字幕が利用できません。字幕が無効か、公開されていない可能性があります。"
        ) from exc
    except VideoUnavailable as exc:
        raise TranscriptFetchError("動画にアクセスできません。公開動画かどうか、URLが正しいかを確認してください。") from exc
    except AppError:
        raise
    except Exception as exc:
        raise TranscriptFetchError(f"字幕取得中に予期しないエラーが発生しました: {exc}") from exc


def _segment_value(segment: Any, key: str, default: Any) -> Any:
    """Read transcript data from either dict-like or object-like segment items."""
    if isinstance(segment, dict):
        return segment.get(key, default)
    return getattr(segment, key, default)


def normalize_segments(segments: list[Any]) -> list[dict[str, Any]]:
    """Convert transcript items into a stable JSON-serializable structure."""
    normalized: list[dict[str, Any]] = []

    for segment in segments:
        normalized.append(
            {
                "start": _segment_value(segment, "start", 0.0),
                "duration": _segment_value(segment, "duration", 0.0),
                "text": _segment_value(segment, "text", ""),
            }
        )

    return normalized


def transcript_text(segments: list[dict[str, Any]]) -> str:
    """Join transcript segments into plain text."""
    return "\n".join(segment["text"].strip() for segment in segments if segment.get("text", "").strip())


def save_outputs(segments: list[dict[str, Any]]) -> None:
    """Write transcript text and JSON segments to disk."""
    text = transcript_text(segments)
    TRANSCRIPT_TEXT_PATH.write_text(text, encoding="utf-8")
    SEGMENTS_JSON_PATH.write_text(
        json.dumps(segments, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def build_preview(text: str, limit: int = 200) -> str:
    """Build a short preview for console output."""
    if len(text) <= limit:
        return text
    return f"{text[:limit]}..."


def run(url: str) -> int:
    """Run the CLI application."""
    try:
        video_id = extract_video_id(url)
        raw_segments = fetch_transcript(video_id)
        segments = normalize_segments(raw_segments)
        save_outputs(segments)

        text = transcript_text(segments)
        preview = build_preview(text)

        print(f"video_id: {video_id}")
        print("字幕プレビュー:")
        print(preview or "(字幕テキストは空でした)")
        print(f"保存先: {TRANSCRIPT_TEXT_PATH} / {SEGMENTS_JSON_PATH}")
        return 0
    except InvalidYouTubeUrlError as exc:
        print(f"URLエラー: {exc}", file=sys.stderr)
    except TranscriptUnavailableError as exc:
        print(f"字幕なし: {exc}", file=sys.stderr)
    except TranscriptFetchError as exc:
        print(f"字幕取得失敗: {exc}", file=sys.stderr)
    except Exception as exc:
        print(f"ライブラリ例外: {exc}", file=sys.stderr)

    return 1


def main(argv: list[str]) -> int:
    """CLI entry point."""
    if len(argv) != 2:
        print('使い方: python app.py "https://www.youtube.com/watch?v=XXXXXXXXXXX"', file=sys.stderr)
        return 1

    return run(argv[1])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
