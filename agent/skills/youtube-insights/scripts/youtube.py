#!/usr/bin/env python3
"""Read captions or save a frame, clip or recording from public YouTube videos."""

import argparse
import json
import logging
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit


def seconds(value):
    if re.fullmatch(r"[0-9]+s?", value):
        return int(value.rstrip("s"))
    if re.fullmatch(r"[0-9]+:(?:[0-5][0-9]:)?[0-5][0-9]", value):
        total = 0
        for part in value.split(":"):
            total = total * 60 + int(part)
        return total
    match = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", value)
    if value and match:
        h, m, s = map(int, match.groups("0"))
        return h * 3600 + m * 60 + s
    raise ValueError("Use seconds, 1m30s, MM:SS or HH:MM:SS.")


def video_link(url):
    parsed = urlsplit(url)
    query = parse_qs(parsed.query)
    path = parsed.path.strip("/").split("/")
    video = ""
    if parsed.scheme in ("https", "http"):
        if parsed.hostname == "youtu.be" and len(path) == 1:
            video = path[0]
        elif parsed.hostname in ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"):
            if path == ["watch"]:
                video = query.get("v", [""])[0]
            elif len(path) == 2 and path[0] in ("shorts", "embed", "live"):
                video = path[1]
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video):
        raise ValueError("Expected a single YouTube video link.")
    marker = query.get("t") or query.get("start") or parse_qs(parsed.fragment).get("t")
    return f"https://www.youtube.com/watch?v={video}", seconds(marker[0]) if marker else None


def timestamp(t):
    t = int(t)
    return f"{t // 3600:02}:{t // 60 % 60:02}:{t % 60:02}"


def window(marker, start, end, duration):
    if marker is not None and start is None:
        start, default_end = max(0, marker - 45), marker + 75
    else:
        start = start or 0
        default_end = start + 900
    end = min(duration, end if end is not None else default_end)
    if end <= start:
        raise ValueError("End must follow start.")
    return start, end


def tracks(info, language):
    # Exclude automatic translations. YouTube exposes the original ASR track twice.
    available = {}
    for kind, field in (("manual", "subtitles"), ("automatic", "automatic_captions")):
        for code, formats in (info.get(field) or {}).items():
            if kind == "automatic" and not code.endswith("-orig"):
                continue
            code = code.removesuffix("-orig")
            for fmt in formats:
                if fmt["ext"] == "json3":
                    available[kind, code] = fmt["url"]
                    break
    preferred = language or info.get("language") or "en"

    def rank(key):
        kind, code = key
        same = code.split("-")[0] == preferred.split("-")[0]
        return (not same, kind != "manual", code != preferred, code not in ("en", "de"))

    for kind, code in sorted(available, key=rank):
        if not language or language.split("-")[0] == code.split("-")[0]:
            yield kind, code, available[kind, code]


def caption_rows(events, start, end):
    for event in events:
        if not isinstance(event, dict) or not isinstance(event.get("tStartMs"), (int, float)):
            raise ValueError("Unreadable caption timing. Request subtitles or a clip.")
        ms = event["tStartMs"]
        if ms >= end * 1000 or ms + max(1, event.get("dDurationMs", 0)) <= start * 1000:
            continue
        text = "".join(s.get("utf8", "") for s in event.get("segs", []))
        text = " ".join(text.split())
        if text:
            yield f"[{timestamp(ms // 1000)}] {text}"


def captions(ydl, info, language, start, end):
    from yt_dlp.networking.exceptions import RequestError

    choices = list(tracks(info, language))
    if not choices:
        raise ValueError("No matching captions. Try another language, a frame or supplied subtitles.")
    for kind, code, url in choices[:2]:
        try:
            with ydl.urlopen(url) as response:
                events = json.load(response)["events"]
            if events:
                break
        except (RequestError, OSError, ValueError, KeyError):
            continue
    else:
        raise ValueError("YouTube did not return usable captions. Request subtitles or a clip.")
    print(f"{kind} captions ({code}), {timestamp(start)}–{timestamp(end)}")
    rows = list(caption_rows(events, start, end))
    if not rows:
        raise ValueError("No captions in this interval. Try a wider range or inspect a frame.")
    print("\n".join(rows))


def frame(info, at, output):
    if output.exists():
        raise ValueError("Choose a new JPEG path.")
    if not output.parent.is_dir():
        raise ValueError("Choose an existing temporary directory for the JPEG.")
    # A direct stream may be unavailable even when the HLS stream works.
    for protocol in ("https", "m3u8_native"):
        formats = [f for f in info.get("formats") or [] if f["protocol"] == protocol
                   and f.get("vcodec") != "none" and 0 < (f.get("height") or 0) <= 1080]
        if not formats:
            continue
        stream = min(formats, key=lambda f: abs(f["height"] - 720))
        agent = (stream.get("http_headers") or {}).get("User-Agent")
        headers = ["-user_agent", agent] if agent else []
        try:
            result = subprocess.run([
                "ffmpeg", "-nostdin", "-loglevel", "error", "-ss", str(at),
                *headers, "-i", stream["url"],
                "-frames:v", "1", "-f", "image2pipe", "-vcodec", "mjpeg", "pipe:1",
            ], capture_output=True, timeout=30)
        except subprocess.TimeoutExpired:
            continue
        except FileNotFoundError:
            raise ValueError("Frames require FFmpeg. Use captions or request a screenshot.") from None
        if result.returncode == 0 and result.stdout:
            with output.open("xb") as file:
                file.write(result.stdout)
            print(f"Frame at {timestamp(at)} saved to {output}")
            return
    raise ValueError("Could not read the frame. Check the time or request a screenshot.")


# The combined stream is often only 360p, too small for on-screen text.
VIDEO_FORMAT = ("bestvideo[height<=720]+bestaudio/best[height<=720]/"
                "best[height<=1080]/bestvideo[height<=1080]+bestaudio/"
                "bestvideo[height<=1080]")


def save_video(info, start, end, output, *, whole=False):
    if output.suffix.lower() != ".mp4" or not output.parent.is_dir():
        raise ValueError("Choose an MP4 path in an existing directory.")
    if os.path.lexists(output):
        raise ValueError("Choose a new MP4 path.")
    streams = info.get("requested_formats") or [info]
    if not all(s.get("url") and not s.get("has_drm") for s in streams):
        raise ValueError("No usable public video stream. Try captions or a supplied clip.")
    args = ["ffmpeg", "-nostdin", "-loglevel", "error", "-xerror"]
    for stream in streams:
        agent = (stream.get("http_headers") or {}).get("User-Agent")
        if agent:
            args += ["-user_agent", agent]
        args += ["-ss", str(start), "-i", stream["url"]]
    seconds_requested = end - start
    audio = next((i for i, s in enumerate(streams) if s.get("acodec") not in (None, "none")), None)
    # YouTube reports whole seconds. A full download must run to EOF.
    if not whole:
        args += ["-t", str(seconds_requested)]
    args += ["-map", "0:v:0"]
    if audio is not None:
        args += ["-map", f"{audio}:a:0", "-c:a", "aac"]
    elif len(streams) == 1 and not streams[0].get("acodec"):
        args += ["-map", "0:a:0?", "-c:a", "aac"]
    args += ["-map_metadata", "-1", "-map_chapters", "-1", "-c:v", "libx264",
             "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    # A failed or interrupted transfer must never publish a partial MP4.
    with TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / "video.mp4"
        try:
            result = subprocess.run([*args, str(staged)], capture_output=True,
                                    timeout=max(120, 3 * seconds_requested))
        except FileNotFoundError:
            raise ValueError("Video downloads require FFmpeg with libx264. Try captions.") from None
        except subprocess.TimeoutExpired:
            raise ValueError("Video download timed out. Try a shorter clip.") from None
        if result.returncode or not staged.is_file():
            raise ValueError("Video download failed. Check access or try a shorter clip.")
        # Audio can run to the end of a truncated picture track, or vice versa.
        try:
            probe = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration",
                 "-of", "json", str(staged)], capture_output=True, timeout=30, check=True)
            lengths = {s["codec_type"]: float(s["duration"])
                       for s in json.loads(probe.stdout)["streams"]}
        except FileNotFoundError:
            raise ValueError("MP4 verification requires ffprobe.") from None
        except (subprocess.SubprocessError, KeyError, TypeError, ValueError):
            raise ValueError("Unable to verify downloaded video.") from None
        tolerance = 0.999 if whole else min(0.5, seconds_requested / 2)
        video_length = lengths.get("video", 0)
        if (video_length <= 0 or abs(video_length - seconds_requested) > tolerance
                or (audio is not None and "audio" not in lengths)
                or abs(lengths.get("audio", video_length) - video_length) > 0.5):
            raise ValueError("Incomplete video or audio. Check timing or try a shorter clip.")
        os.link(staged, output)
    sound = "audio included" if "audio" in lengths else "no audio selected"
    print(f"Video {timestamp(start)}–{timestamp(end)} ({sound}) saved to {output}")
    print(f"Source time = clip time + {timestamp(start)}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--lang", help="caption language code, e.g. de or en")
    parser.add_argument("--start", type=seconds, help="override link time, e.g. 2:30")
    parser.add_argument("--end", type=seconds, help="exclusive caption end")
    media = parser.add_mutually_exclusive_group()
    media.add_argument("--clip", type=Path, help="save the selected time window as MP4")
    media.add_argument("--video", type=Path, help="save the whole recording as MP4, ignoring link time")
    media.add_argument("--frame", type=Path, help="save a JPEG at --start or link time instead")
    args = parser.parse_args()
    url, marker = video_link(args.url)
    if args.lang and (args.clip or args.video or args.frame):
        parser.error("--lang only applies to captions")
    if args.frame and args.end is not None:
        parser.error("--end does not apply to a frame")
    if args.video and (args.start is not None or args.end is not None):
        parser.error("Use --clip to select a time range")
    if args.video:
        marker = None
    try:
        import yt_dlp
    except ImportError:
        sys.exit("Install yt-dlp[default] in the skill environment. See SKILL.md.")
    # Keep temporary stream URLs and extractor diagnostics out of agent output.
    logger = logging.Logger("youtube")
    logger.addHandler(logging.NullHandler())
    options = dict(logger=logger, quiet=True, no_warnings=True, noplaylist=True, socket_timeout=12,
                   js_runtimes={"node": {}, "deno": {}}, ignore_no_formats_error=True,
                   extractor_args={"youtube": {"skip": ["translated_subs"]}})
    if args.clip or args.video:
        options["format"] = VIDEO_FORMAT
    with yt_dlp.YoutubeDL(options) as ydl:
        try:
            info = ydl.extract_info(url, download=False)
        except yt_dlp.utils.DownloadError:
            sys.exit("Could not read public YouTube data. Check access or request a clip.")
        if not info or not info.get("duration") or info.get("is_live"):
            raise ValueError("Recording unavailable, live or missing duration. Request a clip.")
        duration = info["duration"]
        focus = args.start if args.start is not None else marker
        if focus is not None and focus >= duration:
            raise ValueError(f"Time outside recording ({timestamp(duration)}).")
        print(f"{info['title']} — {info.get('channel')} ({timestamp(duration)})")
        print(url + (f"&t={focus}s" if focus is not None else ""))
        if args.frame:
            frame(info, focus or 0, args.frame)
            return
        if args.video:
            save_video(info, 0, duration, args.video, whole=True)
            return
        start, end = window(marker, args.start, args.end, duration)
        if start or end < duration:
            print("Partial coverage. Request other sections with --start and --end.")
        if args.clip:
            save_video(info, start, end, args.clip)
            return
        captions(ydl, info, args.lang, start, end)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
