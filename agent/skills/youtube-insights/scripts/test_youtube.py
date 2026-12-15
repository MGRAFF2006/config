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


    def test_video_cli_window_and_full_recording(self):
        import sys
        import types
        from youtube import main
        with TemporaryDirectory() as work, patch.dict(sys.modules, {"yt_dlp": types.SimpleNamespace()}):
            provider = sys.modules["yt_dlp"]
            with patch.object(provider, "YoutubeDL", create=True) as client, patch("youtube.save_video") as save:
                info = dict(title="fixture", channel="test", duration=1000)
                client.return_value.__enter__.return_value.extract_info.return_value = info
                target = Path(work) / "movie.mp4"
                for mode, extra, start, end in [
                    ("--clip", [], 47, 167), ("--clip", ["--start", "10", "--end", "30"], 10, 30),
                    ("--video", [], 0, 1000)
                ]:
                    argv = ["reader", "https://youtu.be/abcdefghijk?t=92", mode, str(target), *extra]
                    with patch.object(sys, "argv", argv):
                        main()
                    if mode == "--video":
                        save.assert_called_once_with(info, start, end, target, whole=True)
                    else:
                        save.assert_called_once_with(info, start, end, target)
                    save.reset_mock()

    def test_partial_download_cleanup_and_existing_output(self):
        from youtube import save_video
        info = dict(url="fixture", acodec="aac")
        with TemporaryDirectory() as work, patch("youtube.subprocess.run") as run:
            target = Path(work) / "video.mp4"

            def partial(cmd, **kwargs):
                if cmd[0] == "ffmpeg":
                    Path(cmd[-1]).write_bytes(b"partial")
                    return subprocess.CompletedProcess(cmd, 0)
                tracks = b'{"streams":[{"codec_type":"video","duration":"1"},{"codec_type":"audio","duration":"5"}]}'
                return subprocess.CompletedProcess(cmd, 0, tracks)

            run.side_effect = partial
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                save_video(info, 0, 5, target)
            self.assertEqual(list(Path(work).iterdir()), [])
            run.side_effect = subprocess.TimeoutExpired("ffmpeg", 120)
            with self.assertRaisesRegex(ValueError, "timed out"):
                save_video(info, 0, 5, target)
            self.assertEqual(list(Path(work).iterdir()), [])
            target.write_bytes(b"keep")
            with self.assertRaisesRegex(ValueError, "new MP4"):
                save_video(info, 0, 5, target)
            self.assertEqual(target.read_bytes(), b"keep")

    def test_local_mp4_tracks(self):
        import json
        import shutil
        from youtube import save_video
        if not all(shutil.which(name) for name in ("ffmpeg", "ffprobe")):
            self.skipTest("FFmpeg and ffprobe needed for media integration")
        encoders = subprocess.check_output(["ffmpeg", "-hide_banner", "-encoders"])
        if b"libx264 " not in encoders:
            self.skipTest("FFmpeg built without libx264")
        with TemporaryDirectory() as work:
            folder = Path(work)
            video = folder / "picture.mp4"
            audio = folder / "sound.aac"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=96x64:d=3",
                            "-c:v", "libx264", str(video)], check=True)
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=duration=4",
                            "-c:a", "aac", str(audio)], check=True)
            info = {"requested_formats": [dict(url=str(video), acodec="none"),
                                          dict(url=str(audio), acodec="aac")]}
            target = folder / "clip.mp4"
            save_video(info, 1, 2, target)
            data = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                            "stream=codec_name,duration", "-of", "json", str(target)])
            streams = json.loads(data)["streams"]
            self.assertEqual([s["codec_name"] for s in streams], ["h264", "aac"])
            for stream in streams:
                self.assertAlmostEqual(float(stream["duration"]), 1, delta=0.1)
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                save_video(info, 0, 4, folder / "short.mp4")
            self.assertFalse((folder / "short.mp4").exists())
            save_video(info["requested_formats"][0], 0, 3, folder / "silent.mp4")
            mux = folder / "fractional.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=96x64:d=3.12",
                            "-f", "lavfi", "-i", "sine=duration=3.12", "-c:v", "libx264",
                            "-c:a", "aac", str(mux)], check=True)
            for declared in (3, 4):
                with self.subTest(declared=declared):
                    full = folder / f"full{declared}.mp4"
                    # The recording length may be rounded and codec metadata missing.
                    save_video(dict(url=str(mux), duration=declared), 0, declared, full, whole=True)
                    data = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                                    "stream=codec_name,duration", "-of", "json", str(full)])
                    streams = json.loads(data)["streams"]
                    self.assertEqual([s["codec_name"] for s in streams], ["h264", "aac"])
                    for stream in streams:
                        self.assertAlmostEqual(float(stream["duration"]), 3.12, delta=0.05)


if __name__ == "__main__":
    unittest.main()
