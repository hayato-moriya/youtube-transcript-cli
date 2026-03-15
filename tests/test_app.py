import unittest
from unittest.mock import patch

from app import InvalidYouTubeUrlError, extract_video_id, fetch_transcript


class ExtractVideoIdTests(unittest.TestCase):
    def test_extract_video_id_from_watch_url(self) -> None:
        self.assertEqual(
            extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
            "dQw4w9WgXcQ",
        )

    def test_extract_video_id_from_short_url(self) -> None:
        self.assertEqual(
            extract_video_id("https://youtu.be/dQw4w9WgXcQ"),
            "dQw4w9WgXcQ",
        )

    def test_extract_video_id_from_shorts_url(self) -> None:
        self.assertEqual(
            extract_video_id("https://www.youtube.com/shorts/dQw4w9WgXcQ"),
            "dQw4w9WgXcQ",
        )

    def test_extract_video_id_from_invalid_url(self) -> None:
        with self.assertRaises(InvalidYouTubeUrlError):
            extract_video_id("https://example.com/watch?v=dQw4w9WgXcQ")

    def test_extract_video_id_from_invalid_video_id(self) -> None:
        with self.assertRaises(InvalidYouTubeUrlError):
            extract_video_id("https://www.youtube.com/watch?v=short")


class FetchTranscriptTests(unittest.TestCase):
    def test_fetch_transcript_uses_instance_list_api_when_available(self) -> None:
        class FakeTranscript:
            def fetch(self) -> list[dict[str, str]]:
                return [{"text": "hello"}]

        class FakeTranscriptList:
            def find_transcript(self, languages: list[str]) -> FakeTranscript:
                self.languages = languages
                return FakeTranscript()

        class FakeYouTubeTranscriptApi:
            def __init__(self) -> None:
                self.transcript_list = FakeTranscriptList()

            def list(self, video_id: str) -> FakeTranscriptList:
                self.video_id = video_id
                return self.transcript_list

        with patch("app.YouTubeTranscriptApi", FakeYouTubeTranscriptApi):
            self.assertEqual(fetch_transcript("dQw4w9WgXcQ"), [{"text": "hello"}])

    def test_fetch_transcript_falls_back_to_legacy_classmethod_api(self) -> None:
        class FakeTranscript:
            def fetch(self) -> list[dict[str, str]]:
                return [{"text": "legacy"}]

        class FakeTranscriptList:
            def find_transcript(self, languages: list[str]) -> FakeTranscript:
                self.languages = languages
                return FakeTranscript()

        class FakeYouTubeTranscriptApi:
            @staticmethod
            def list_transcripts(video_id: str) -> FakeTranscriptList:
                FakeYouTubeTranscriptApi.video_id = video_id
                return FakeTranscriptList()

        with patch("app.YouTubeTranscriptApi", FakeYouTubeTranscriptApi):
            self.assertEqual(fetch_transcript("dQw4w9WgXcQ"), [{"text": "legacy"}])


if __name__ == "__main__":
    unittest.main()
