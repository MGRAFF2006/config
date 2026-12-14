#!/usr/bin/env python3
"""Read time-coded YouTube captions or sample one frame from a public recording."""

import argparse
import json
import logging
from pathlib import Path
import re
import subprocess
import sys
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--lang", help="caption language code, e.g. de or en")
    parser.add_argument("--start", type=seconds, help="override link time, e.g. 2:30")
    parser.add_argument("--end", type=seconds, help="exclusive caption end")
    parser.add_argument("--frame", type=Path, help="save a JPEG at --start or link time instead")
    args = parser.parse_args()
    url, marker = video_link(args.url)
    if args.frame and (args.end is not None or args.lang):
        parser.error("--end and --lang only apply to captions")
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
    with yt_dlp.YoutubeDL(options) as ydl:
        try:
            info = ydl.extract_info(url, download=False)
        except yt_dlp.utils.DownloadError:
            sys.exit("Could not read public YouTube data. Check access or request a clip.")
        if not info or not info.get("duration") or info.get("is_live"):
            raise ValueError("Recording unavailable, live or missing duration. Request a clip.")
        duration = int(info["duration"])
        focus = args.start if args.start is not None else marker
        if focus is not None and focus >= duration:
            raise ValueError(f"Time outside recording ({timestamp(duration)}).")
        print(f"{info['title']} — {info.get('channel')} ({timestamp(duration)})")
        print(url + (f"&t={focus}s" if focus is not None else ""))
        if args.frame:
            frame(info, focus or 0, args.frame)
            return
        start, end = window(marker, args.start, args.end, duration)
        if start or end < duration:
            print("Partial coverage. Request other sections with --start and --end.")
        captions(ydl, info, args.lang, start, end)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
