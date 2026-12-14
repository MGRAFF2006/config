"""Offline behavior checks for the YouTube reader."""

from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import unittest
from unittest.mock import patch

from youtube import caption_rows, frame, tracks, video_link, window


class YouTubeTest(unittest.TestCase):
    def test_share_links_keep_time_and_drop_playlist_and_tracking(self):
        canonical = "https://www.youtube.com/watch?v=abcdefghijk"
        for link in [
            canonical + "&t=90&list=PLabc",
            "https://youtu.be/abcdefghijk?si=tracking&t=1m30s",
            "https://m.youtube.com/shorts/abcdefghijk#t=90s",
            "https://youtube.com/embed/abcdefghijk?start=90",
        ]:
            self.assertEqual(video_link(link), (canonical, 90))
        for bad in ["https://youtube.com.evil/watch?v=abcdefghijk",
                    "https://youtube.com/playlist?list=PLabc", canonical + "&t=oops"]:
            with self.assertRaises(ValueError):
                video_link(bad)

    def test_time_window_and_explicit_override(self):
        self.assertEqual(window(90, None, None, 1000), (45, 165))
        self.assertEqual(window(10, None, None, 60), (0, 60))
        self.assertEqual(window(90, 0, 30, 1000), (0, 30))
        self.assertEqual(window(None, 900, None, 1100), (900, 1100))
        with self.assertRaises(ValueError):
            window(None, 10, 5, 500)

    def test_caption_overlapping_start_and_exclusive_end(self):
        events = [{"tStartMs": ms, "dDurationMs": 1500,
                   "segs": [{"utf8": "word "}, {"utf8": str(ms)}]}
                  for ms in (500, 1500, 3000)]
        self.assertEqual(list(caption_rows(events, 2, 3)), ["[00:00:01] word 1500"])

    def test_unusable_caption_timing(self):
        with self.assertRaisesRegex(ValueError, "timing"):
            list(caption_rows([{"segs": [{"utf8": "missing timestamp"}]}], 0, 10))

    def test_language_and_provenance(self):
        def track(url):
            return [{"ext": "json3", "url": url}]

        info = {"language": "de-DE", "subtitles": {"en": track("en"), "de": track("de")},
                "automatic_captions": {"de-orig": track("asr"), "fr": track("translated")}}
        self.assertEqual(next(tracks(info, None)), ("manual", "de", "de"))
        self.assertEqual(list(tracks(info, "en")), [("manual", "en", "en")])
        self.assertEqual(list(tracks(info, "fr")), [])
        del info["subtitles"]["de"]
        self.assertEqual(next(tracks(info, None)), ("automatic", "de", "asr"))

    def test_frame_fallback_and_no_overwrite(self):
        formats = [dict(protocol=p, height=720, vcodec="avc", url=p,
                        http_headers={"User-Agent": "fixture"}) for p in ("https", "m3u8_native")]
        with TemporaryDirectory() as directory, patch("youtube.subprocess.run") as run:
            target = Path(directory) / "frame.jpg"
            run.side_effect = [subprocess.TimeoutExpired("ffmpeg", 30), run.return_value]
            run.return_value.returncode = 0
            run.return_value.stdout = b"sample"
            frame({"formats": formats}, 25, target)
            self.assertIn("m3u8_native", run.call_args.args[0])
            self.assertEqual(target.read_bytes(), b"sample")
            with self.assertRaises(ValueError):
                frame({"formats": formats}, 25, target)


if __name__ == "__main__":
    unittest.main()
