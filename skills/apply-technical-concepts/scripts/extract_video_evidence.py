#!/usr/bin/env python3
"""Prepare timestamped transcript and frame evidence for technical videos.

This script performs media acquisition and deterministic frame extraction only.
It intentionally does not run OCR or interpret image contents.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence, TypeVar
from urllib.parse import urlparse


VIDEO_EXTENSIONS = {
    ".avi",
    ".m4v",
    ".mkv",
    ".mov",
    ".mp4",
    ".mpeg",
    ".mpg",
    ".webm",
}
TRANSCRIPT_EXTENSIONS = {".srt", ".vtt"}
TIMING_RE = re.compile(
    r"^\s*((?:\d{1,2}:)?\d{2}:\d{2}[.,]\d{3})\s+-->\s+"
    r"((?:\d{1,2}:)?\d{2}:\d{2}[.,]\d{3})"
)
SHOWINFO_TIME_RE = re.compile(r"\bpts_time:([+\-\d.eE]+)")
HTML_TAG_RE = re.compile(r"<[^>]+>")
CROP_RE = re.compile(r"^(\d+):(\d+):(\d+):(\d+)$")
T = TypeVar("T")


class EvidenceError(RuntimeError):
    """A user-actionable evidence extraction failure."""


def print_stage(message: str) -> None:
    print(f"[video-evidence] {message}", flush=True)


def run_capture(args: Sequence[str], purpose: str) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        list(args),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        if len(detail) > 4000:
            detail = detail[-4000:]
        raise EvidenceError(f"{purpose} failed (exit {result.returncode}).\n{detail}")
    return result


def require_tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise EvidenceError(
            f"Required executable '{name}' was not found on PATH. Install it and retry."
        )
    return path


def yt_dlp_command() -> list[str]:
    executable = shutil.which("yt-dlp")
    if executable:
        return [executable]

    probe = subprocess.run(
        [sys.executable, "-m", "yt_dlp", "--version"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )
    if probe.returncode == 0:
        return [sys.executable, "-m", "yt_dlp"]

    raise EvidenceError(
        "URL input requires yt-dlp. Install the 'yt-dlp' executable or the "
        "Python package (`python -m pip install yt-dlp`) and retry."
    )


def is_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def parse_timecode(value: str | float | int) -> float:
    if isinstance(value, (float, int)):
        seconds = float(value)
    else:
        text = value.strip().replace(",", ".")
        try:
            if ":" not in text:
                seconds = float(text)
            else:
                parts = text.split(":")
                if len(parts) > 3:
                    raise ValueError
                numbers = [float(part) for part in parts]
                seconds = 0.0
                for number in numbers:
                    seconds = seconds * 60.0 + number
        except ValueError as exc:
            raise EvidenceError(f"Invalid timestamp: {value!r}") from exc
    if seconds < 0:
        raise EvidenceError(f"Timestamp must not be negative: {value!r}")
    return seconds


def format_timecode(seconds: float, separator: str = ":") -> str:
    total_ms = max(0, round(seconds * 1000))
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    whole_seconds, milliseconds = divmod(remainder, 1000)
    return (
        f"{hours:02d}{separator}{minutes:02d}{separator}{whole_seconds:02d}."
        f"{milliseconds:03d}"
    )


def timestamp_label(seconds: float) -> str:
    return format_timecode(seconds, separator="-").replace(".", "-")


def validate_crop(value: str | None) -> str | None:
    if value is None:
        return None
    match = CROP_RE.fullmatch(value)
    if not match:
        raise EvidenceError("Crop must use WIDTH:HEIGHT:X:Y with non-negative integers.")
    width, height, _x, _y = (int(part) for part in match.groups())
    if width == 0 or height == 0:
        raise EvidenceError("Crop width and height must be greater than zero.")
    return value


def clean_caption_text(lines: Iterable[str]) -> str:
    text = " ".join(line.strip() for line in lines if line.strip())
    text = HTML_TAG_RE.sub("", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def parse_transcript(path: Path) -> list[dict[str, Any]]:
    lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    cues: list[dict[str, Any]] = []
    index = 0
    while index < len(lines):
        match = TIMING_RE.match(lines[index])
        if not match:
            index += 1
            continue

        start = parse_timecode(match.group(1))
        end = parse_timecode(match.group(2))
        index += 1
        text_lines: list[str] = []
        while index < len(lines) and lines[index].strip():
            text_lines.append(lines[index])
            index += 1
        text = clean_caption_text(text_lines)
        if text:
            if cues and cues[-1]["text"] == text and start <= cues[-1]["end"] + 0.5:
                cues[-1]["end"] = max(cues[-1]["end"], end)
                cues[-1]["end_time"] = format_timecode(cues[-1]["end"])
            else:
                cues.append(
                    {
                        "start": start,
                        "end": end,
                        "start_time": format_timecode(start),
                        "end_time": format_timecode(end),
                        "text": text,
                    }
                )
        index += 1
    return cues


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    os.replace(temporary, path)


def relative_path(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def probe_media(media_path: Path) -> dict[str, Any]:
    ffprobe = require_tool("ffprobe")
    result = run_capture(
        [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "format=duration,format_name:stream=index,codec_type,codec_name,width,height",
            "-of",
            "json",
            str(media_path),
        ],
        "Media inspection",
    )
    payload = json.loads(result.stdout)
    video_stream = next(
        (stream for stream in payload.get("streams", []) if stream.get("codec_type") == "video"),
        {},
    )
    duration_text = payload.get("format", {}).get("duration")
    return {
        "duration_seconds": float(duration_text) if duration_text else None,
        "format": payload.get("format", {}).get("format_name"),
        "video_codec": video_stream.get("codec_name"),
        "width": video_stream.get("width"),
        "height": video_stream.get("height"),
    }


def find_video_file(media_dir: Path) -> Path:
    candidates = [
        path
        for path in media_dir.glob("source.*")
        if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS
    ]
    if not candidates:
        raise EvidenceError("yt-dlp completed but no downloaded video file was found.")
    return max(candidates, key=lambda path: path.stat().st_size)


def download_video(
    url: str, media_dir: Path, language: str, max_height: int
) -> tuple[Path, dict[str, Any]]:
    media_dir.mkdir(parents=True, exist_ok=True)
    output_template = str(media_dir / "source.%(ext)s")
    format_selector = (
        f"bv*[height<={max_height}]+ba/b[height<={max_height}]/best[height<={max_height}]/best"
    )
    command = yt_dlp_command() + [
        "--no-playlist",
        "--write-info-json",
        "--write-subs",
        "--write-auto-subs",
        "--sub-langs",
        language,
        "--sub-format",
        "vtt",
        "--merge-output-format",
        "mp4",
        "-f",
        format_selector,
        "-o",
        output_template,
        url,
    ]
    print_stage("Downloading video and available captions")
    run_capture(command, "Video download")
    media_path = find_video_file(media_dir)

    metadata: dict[str, Any] = {}
    info_files = sorted(media_dir.glob("source.info.json"))
    if info_files:
        raw = json.loads(info_files[0].read_text(encoding="utf-8"))
        for key in ("id", "title", "uploader", "channel", "webpage_url", "duration"):
            if raw.get(key) is not None:
                metadata[key] = raw[key]
    return media_path, metadata


def transcript_candidates(media_path: Path, search_dir: Path) -> list[Path]:
    candidates: list[Path] = []
    for extension in (".vtt", ".srt"):
        direct = media_path.with_suffix(extension)
        if direct.exists():
            candidates.append(direct)
        candidates.extend(sorted(search_dir.glob(f"{media_path.stem}*{extension}")))

    unique: dict[Path, None] = {}
    for candidate in candidates:
        if candidate.is_file():
            unique[candidate.resolve()] = None
    return list(unique)


def choose_transcript(candidates: Sequence[Path]) -> Path | None:
    if not candidates:
        return None

    def preference(path: Path) -> tuple[int, int, str]:
        name = path.name.lower()
        english = 0 if re.search(r"(?:^|[.\-_])en(?:[.\-_]|$)", name) else 1
        vtt = 0 if path.suffix.lower() == ".vtt" else 1
        return english, vtt, name

    return sorted(candidates, key=preference)[0]


def copy_transcript(source: Path, transcript_dir: Path) -> Path:
    transcript_dir.mkdir(parents=True, exist_ok=True)
    destination = transcript_dir / f"transcript{source.suffix.lower()}"
    if source.resolve() != destination.resolve():
        shutil.copy2(source, destination)
    return destination


def transcribe_with_faster_whisper(
    media_path: Path, transcript_dir: Path, model_name: str
) -> tuple[Path, str | None]:
    try:
        from faster_whisper import WhisperModel  # type: ignore[import-not-found]
    except ImportError as exc:
        raise EvidenceError(
            "No captions were found and faster-whisper is unavailable. Install it with "
            "`python -m pip install faster-whisper`, supply --transcript, or use "
            "--transcribe captions to keep a frames-only result."
        ) from exc

    transcript_dir.mkdir(parents=True, exist_ok=True)
    destination = transcript_dir / "transcript.vtt"
    print_stage(f"Transcribing audio with faster-whisper model '{model_name}'")
    model = WhisperModel(model_name, device="auto", compute_type="default")
    segments, info = model.transcribe(str(media_path), vad_filter=True)
    with destination.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write("WEBVTT\n\n")
        for segment in segments:
            handle.write(
                f"{format_timecode(float(segment.start))} --> "
                f"{format_timecode(float(segment.end))}\n"
            )
            handle.write(segment.text.strip() + "\n\n")
    return destination, getattr(info, "language", None)


def prepare_transcript(
    media_path: Path,
    search_dir: Path,
    output_root: Path,
    supplied: Path | None,
    transcribe_mode: str,
    whisper_model: str,
    warnings: list[str],
) -> dict[str, Any] | None:
    transcript_path: Path | None = None
    transcript_source: str | None = None
    language: str | None = None

    if supplied:
        if not supplied.is_file() or supplied.suffix.lower() not in TRANSCRIPT_EXTENSIONS:
            raise EvidenceError("--transcript must point to an existing VTT or SRT file.")
        transcript_path = copy_transcript(supplied, output_root / "transcript")
        transcript_source = "supplied"
    elif transcribe_mode not in {"none", "whisper"}:
        candidate = choose_transcript(transcript_candidates(media_path, search_dir))
        if candidate:
            transcript_path = copy_transcript(candidate, output_root / "transcript")
            transcript_source = "captions"

    if transcript_path is None and transcribe_mode in {"auto", "whisper"}:
        try:
            transcript_path, language = transcribe_with_faster_whisper(
                media_path, output_root / "transcript", whisper_model
            )
            transcript_source = "faster-whisper"
        except EvidenceError as exc:
            if transcribe_mode == "whisper":
                raise
            warnings.append(str(exc))

    if transcript_path is None:
        warnings.append(
            "No transcript is available. Do not treat this evidence bundle as a complete "
            "technical account of the video."
        )
        return None

    cues = parse_transcript(transcript_path)
    transcript_json = output_root / "transcript" / "transcript.json"
    write_json(transcript_json, cues)
    if not cues:
        warnings.append(
            f"Transcript file {transcript_path.name} was found, but no timed cues could be parsed."
        )
    return {
        "source": transcript_source,
        "language": language,
        "cue_count": len(cues),
        "path": str(transcript_path.resolve()),
        "relative_path": relative_path(transcript_path, output_root),
        "segments_path": str(transcript_json.resolve()),
        "segments_relative_path": relative_path(transcript_json, output_root),
    }


def extract_single_frame(
    media_path: Path, timestamp: float, destination: Path, crop: str | None = None
) -> None:
    ffmpeg = require_tool("ffmpeg")
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{timestamp:.3f}",
        "-i",
        str(media_path),
        "-map",
        "0:v:0",
    ]
    if crop:
        command.extend(["-vf", f"crop={crop}"])
    command.extend(["-frames:v", "1", "-q:v", "2", "-y", str(destination)])
    run_capture(command, f"Frame extraction at {format_timecode(timestamp)}")
    if not destination.exists():
        raise EvidenceError(
            f"FFmpeg produced no frame at {format_timecode(timestamp)}. The timestamp may "
            "be outside the video duration."
        )


def uniform_subset(items: Sequence[T], limit: int) -> list[T]:
    if limit <= 0:
        return []
    if len(items) <= limit:
        return list(items)
    if limit == 1:
        return [items[0]]
    indexes = {
        round(position * (len(items) - 1) / (limit - 1)) for position in range(limit)
    }
    return [items[index] for index in sorted(indexes)]


def extract_scene_frames(
    media_path: Path,
    output_root: Path,
    threshold: float,
    max_frames: int,
    warnings: list[str],
) -> list[dict[str, Any]]:
    ffmpeg = require_tool("ffmpeg")
    scene_dir = output_root / "frames" / "scene"
    scene_dir.mkdir(parents=True, exist_ok=True)

    first_frame = scene_dir / "scene_0000_00-00-00-000.jpg"
    extract_single_frame(media_path, 0.0, first_frame)
    records: list[dict[str, Any]] = [
        {
            "timestamp_seconds": 0.0,
            "timestamp": format_timecode(0.0),
            "path": str(first_frame.resolve()),
            "relative_path": relative_path(first_frame, output_root),
            "selection": "first-frame",
        }
    ]

    print_stage(f"Detecting scene changes at threshold {threshold}")
    with tempfile.TemporaryDirectory(prefix="video-scenes-") as temporary_name:
        temporary = Path(temporary_name)
        pattern = temporary / "scene_%06d.jpg"
        result = run_capture(
            [
                ffmpeg,
                "-hide_banner",
                "-loglevel",
                "info",
                "-i",
                str(media_path),
                "-map",
                "0:v:0",
                "-vf",
                f"select=gt(scene\\,{threshold}),showinfo",
                "-fps_mode",
                "vfr",
                "-q:v",
                "2",
                "-y",
                str(pattern),
            ],
            "Scene-change extraction",
        )
        frames = sorted(temporary.glob("scene_*.jpg"))
        times = [float(value) for value in SHOWINFO_TIME_RE.findall(result.stderr)]
        if len(frames) != len(times):
            warnings.append(
                "FFmpeg scene timestamps did not perfectly match the emitted frame count; "
                "unmatched frames were omitted."
            )
        candidates = [
            (frame, timestamp)
            for frame, timestamp in zip(frames, times)
            if timestamp > 0.05
        ]
        selected = uniform_subset(candidates, max(0, max_frames - 1))
        for sequence, (source, timestamp) in enumerate(selected, start=1):
            destination = scene_dir / (
                f"scene_{sequence:04d}_{timestamp_label(timestamp)}.jpg"
            )
            shutil.copy2(source, destination)
            records.append(
                {
                    "timestamp_seconds": timestamp,
                    "timestamp": format_timecode(timestamp),
                    "path": str(destination.resolve()),
                    "relative_path": relative_path(destination, output_root),
                    "selection": "scene-change",
                }
            )
        if len(candidates) > len(selected):
            warnings.append(
                f"Scene detection found {len(candidates)} changes; {len(selected)} were "
                "retained with uniform temporal coverage."
            )
    return records


def load_manifest(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise EvidenceError(f"Manifest does not exist: {path}")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 1 or not manifest.get("media", {}).get("path"):
        raise EvidenceError(f"Unsupported or incomplete evidence manifest: {path}")
    return manifest


def save_manifest(path: Path, manifest: dict[str, Any]) -> None:
    manifest["updated_at"] = datetime.now(timezone.utc).isoformat()
    write_json(path, manifest)


def prepare_evidence(args: argparse.Namespace) -> Path:
    output_root = Path(args.output).expanduser().resolve()
    if is_url(args.source):
        # Fail before creating an evidence directory when URL support is unavailable.
        yt_dlp_command()
    if output_root.exists() and not output_root.is_dir():
        raise EvidenceError(f"Output path exists and is not a directory: {output_root}")
    if output_root.exists() and any(output_root.iterdir()):
        raise EvidenceError(
            f"Output directory is not empty: {output_root}. Choose a fresh directory."
        )
    output_root.mkdir(parents=True, exist_ok=True)
    warnings: list[str] = []

    if is_url(args.source):
        source_kind = "url"
        media_path, source_metadata = download_video(
            args.source, output_root / "media", args.language, args.max_height
        )
        transcript_search_dir = output_root / "media"
    else:
        source_kind = "local-file"
        media_path = Path(args.source).expanduser().resolve()
        if not media_path.is_file():
            raise EvidenceError(f"Local video does not exist: {media_path}")
        if media_path.suffix.lower() not in VIDEO_EXTENSIONS:
            warnings.append(
                f"Unrecognized video extension '{media_path.suffix}'. FFmpeg compatibility "
                "will determine whether extraction succeeds."
            )
        source_metadata = {}
        transcript_search_dir = media_path.parent

    supplied_transcript = (
        Path(args.transcript).expanduser().resolve() if args.transcript else None
    )
    transcript = prepare_transcript(
        media_path=media_path,
        search_dir=transcript_search_dir,
        output_root=output_root,
        supplied=supplied_transcript,
        transcribe_mode=args.transcribe,
        whisper_model=args.whisper_model,
        warnings=warnings,
    )
    media_probe = probe_media(media_path)
    scene_frames = extract_scene_frames(
        media_path,
        output_root,
        args.scene_threshold,
        args.max_scene_frames,
        warnings,
    )

    manifest = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": {
            "input": args.source,
            "kind": source_kind,
            **source_metadata,
        },
        "media": {
            "path": str(media_path.resolve()),
            "relative_path": (
                relative_path(media_path, output_root)
                if source_kind == "url"
                else None
            ),
            **media_probe,
        },
        "transcript": transcript,
        "frames": {
            "scene": scene_frames,
            "targeted": [],
            "bursts": [],
        },
        "warnings": warnings,
    }
    manifest_path = output_root / "manifest.json"
    write_json(manifest_path, manifest)
    print_stage(f"Evidence manifest: {manifest_path}")
    print_stage(
        f"Prepared {len(scene_frames)} scene frames and "
        f"{transcript['cue_count'] if transcript else 0} transcript cues"
    )
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    return manifest_path


def add_targeted_frames(
    manifest_path: Path, timestamps: Sequence[str], crop: str | None
) -> list[Path]:
    manifest = load_manifest(manifest_path)
    output_root = manifest_path.resolve().parent
    media_path = Path(manifest["media"]["path"])
    crop = validate_crop(crop)
    frame_dir = output_root / "frames" / "targeted"
    created: list[Path] = []
    for value in timestamps:
        timestamp = parse_timecode(value)
        suffix = "_crop" if crop else ""
        destination = frame_dir / f"frame_{timestamp_label(timestamp)}{suffix}.jpg"
        extract_single_frame(media_path, timestamp, destination, crop)
        entry = {
            "timestamp_seconds": timestamp,
            "timestamp": format_timecode(timestamp),
            "crop": crop,
            "path": str(destination.resolve()),
            "relative_path": relative_path(destination, output_root),
            "selection": "requested",
        }
        manifest["frames"].setdefault("targeted", []).append(entry)
        created.append(destination)
    save_manifest(manifest_path, manifest)
    return created


def unique_directory(base: Path) -> Path:
    if not base.exists():
        base.mkdir(parents=True)
        return base
    counter = 2
    while True:
        candidate = Path(f"{base}_{counter}")
        if not candidate.exists():
            candidate.mkdir(parents=True)
            return candidate
        counter += 1


def add_burst(
    manifest_path: Path, center_value: str, window: float, fps: float
) -> list[Path]:
    if window <= 0 or fps <= 0:
        raise EvidenceError("Burst --window and --fps must be greater than zero.")
    manifest = load_manifest(manifest_path)
    output_root = manifest_path.resolve().parent
    media_path = Path(manifest["media"]["path"])
    center = parse_timecode(center_value)
    start = max(0.0, center - window / 2.0)
    ffmpeg = require_tool("ffmpeg")
    burst_dir = unique_directory(
        output_root / "frames" / "bursts" / f"burst_{timestamp_label(center)}"
    )
    pattern = burst_dir / "frame_%05d.jpg"
    print_stage(
        f"Extracting {window:g}s burst around {format_timecode(center)} at {fps:g} fps"
    )
    run_capture(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{start:.3f}",
            "-i",
            str(media_path),
            "-t",
            f"{window:.3f}",
            "-map",
            "0:v:0",
            "-vf",
            f"fps={fps}",
            "-q:v",
            "2",
            "-start_number",
            "0",
            "-y",
            str(pattern),
        ],
        "Burst extraction",
    )
    created = sorted(burst_dir.glob("frame_*.jpg"))
    if not created:
        raise EvidenceError("FFmpeg produced no burst frames. Check the requested timestamp.")
    entries = []
    for index, path in enumerate(created):
        timestamp = start + index / fps
        entries.append(
            {
                "timestamp_seconds": timestamp,
                "timestamp": format_timecode(timestamp),
                "path": str(path.resolve()),
                "relative_path": relative_path(path, output_root),
            }
        )
    manifest["frames"].setdefault("bursts", []).append(
        {
            "center_seconds": center,
            "center": format_timecode(center),
            "window_seconds": window,
            "fps": fps,
            "frames": entries,
        }
    )
    save_manifest(manifest_path, manifest)
    return created


def run_self_test() -> None:
    ffmpeg = require_tool("ffmpeg")
    print_stage("Running synthetic end-to-end self-test")
    with tempfile.TemporaryDirectory(prefix="technical-video-self-test-") as temporary_name:
        temporary = Path(temporary_name)
        video = temporary / "sample.mp4"
        transcript = temporary / "sample.vtt"
        run_capture(
            [
                ffmpeg,
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=c=red:s=640x360:d=1:r=24",
                "-f",
                "lavfi",
                "-i",
                "color=c=blue:s=640x360:d=1:r=24",
                "-f",
                "lavfi",
                "-i",
                "color=c=green:s=640x360:d=1:r=24",
                "-filter_complex",
                "[0:v][1:v][2:v]concat=n=3:v=1:a=0,format=yuv420p[v]",
                "-map",
                "[v]",
                "-c:v",
                "mpeg4",
                "-q:v",
                "2",
                "-y",
                str(video),
            ],
            "Synthetic video creation",
        )
        transcript.write_text(
            "WEBVTT\n\n"
            "00:00:00.000 --> 00:00:01.000\nThe first state is red.\n\n"
            "00:00:01.000 --> 00:00:02.000\nThe second state is blue.\n\n"
            "00:00:02.000 --> 00:00:03.000\nThe final state is green.\n",
            encoding="utf-8",
        )
        args = argparse.Namespace(
            source=str(video),
            output=str(temporary / "evidence"),
            transcript=None,
            transcribe="auto",
            whisper_model="small",
            language="en.*,en",
            max_height=1080,
            scene_threshold=0.10,
            max_scene_frames=10,
        )
        manifest_path = prepare_evidence(args)
        targeted = add_targeted_frames(manifest_path, ["00:00:01.500"], None)
        cropped = add_targeted_frames(
            manifest_path, ["00:00:01.500"], "320:180:0:0"
        )
        burst = add_burst(manifest_path, "00:00:01.500", window=1.0, fps=2.0)
        manifest = load_manifest(manifest_path)
        assert manifest["transcript"]["cue_count"] == 3
        assert len(manifest["frames"]["scene"]) >= 3
        assert targeted and all(path.is_file() for path in targeted)
        assert cropped and all(path.is_file() for path in cropped)
        assert burst and all(path.is_file() for path in burst)
    print("SELF-TEST PASSED")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Extract timestamped transcript and full-resolution frame evidence without OCR."
        )
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    prepare = subparsers.add_parser(
        "prepare", help="Download/reference a video and create its initial evidence bundle."
    )
    prepare.add_argument("source", help="Accessible HTTP(S) video URL or local video path.")
    prepare.add_argument("--output", required=True, help="Fresh evidence output directory.")
    prepare.add_argument("--transcript", help="Optional VTT or SRT transcript path.")
    prepare.add_argument(
        "--transcribe",
        choices=("auto", "captions", "whisper", "none"),
        default="auto",
        help="Transcript strategy (default: auto).",
    )
    prepare.add_argument(
        "--whisper-model", default="small", help="faster-whisper model for fallback."
    )
    prepare.add_argument(
        "--language", default="en.*,en", help="yt-dlp subtitle language selector."
    )
    prepare.add_argument(
        "--max-height", type=int, default=1080, help="Maximum URL video height."
    )
    prepare.add_argument(
        "--scene-threshold",
        type=float,
        default=0.25,
        help="FFmpeg scene-change threshold from 0 to 1.",
    )
    prepare.add_argument(
        "--max-scene-frames",
        type=int,
        default=80,
        help="Maximum initial scene frames, including the first frame.",
    )

    frame = subparsers.add_parser("frame", help="Extract exact full-resolution frames.")
    frame.add_argument("manifest", help="Path to an evidence manifest.json.")
    frame.add_argument(
        "--at", action="append", required=True, help="Timestamp; repeat for multiple frames."
    )
    frame.add_argument(
        "--crop", help="Optional FFmpeg crop in WIDTH:HEIGHT:X:Y integer form."
    )

    burst = subparsers.add_parser("burst", help="Extract a dense frame sequence.")
    burst.add_argument("manifest", help="Path to an evidence manifest.json.")
    burst.add_argument("--center", required=True, help="Center timestamp.")
    burst.add_argument("--window", type=float, default=8.0, help="Window size in seconds.")
    burst.add_argument("--fps", type=float, default=2.0, help="Frames per second.")

    subparsers.add_parser("self-test", help="Run a local synthetic end-to-end test.")
    return parser


def validate_prepare_args(args: argparse.Namespace) -> None:
    if not 0.0 <= args.scene_threshold <= 1.0:
        raise EvidenceError("--scene-threshold must be between 0 and 1.")
    if args.max_scene_frames < 1:
        raise EvidenceError("--max-scene-frames must be at least 1.")
    if args.max_height < 144:
        raise EvidenceError("--max-height must be at least 144.")


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            validate_prepare_args(args)
            prepare_evidence(args)
        elif args.command == "frame":
            created = add_targeted_frames(
                Path(args.manifest).expanduser().resolve(), args.at, args.crop
            )
            for path in created:
                print(path)
        elif args.command == "burst":
            created = add_burst(
                Path(args.manifest).expanduser().resolve(),
                args.center,
                args.window,
                args.fps,
            )
            for path in created:
                print(path)
        elif args.command == "self-test":
            run_self_test()
        else:
            parser.error(f"Unknown command: {args.command}")
    except EvidenceError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
