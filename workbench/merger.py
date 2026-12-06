"""Scan HLAE recording directories and merge raw video + audio.wav via FFmpeg."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

VIDEO_CANDIDATES = ("raw.mp4", "raw.mov", "normal.mp4", "normal.mov")


def scan_takes(record_dir: str) -> list[dict[str, Any]]:
    root = Path(record_dir)
    if not root.exists() or not root.is_dir():
        return []

    takes: list[dict[str, Any]] = []

    def _inspect_dir(d: Path) -> None:
        audio = d / "audio.wav"
        if not audio.exists():
            return
        video: Path | None = None
        for name in VIDEO_CANDIDATES:
            cand = d / name
            if cand.exists():
                video = cand
                break
        if video is None:
            for ext in ("*.mp4", "*.mov", "*.mkv"):
                found = [p for p in d.glob(ext) if not p.name.startswith("output")]
                if found:
                    video = found[0]
                    break
        if video is None:
            return

        output_path = d / "output.mp4"
        output_exists = output_path.exists()
        blur_path = d / "output_blur.mp4"
        blur_exists = blur_path.exists()
        takes.append(
            {
                "name": d.name if d != root else "(根目录)",
                "dir": str(d),
                "video": str(video),
                "video_name": video.name,
                "video_size_mb": round(video.stat().st_size / (1024 * 1024), 2),
                "audio": str(audio),
                "audio_size_mb": round(audio.stat().st_size / (1024 * 1024), 2),
                "output_exists": output_exists,
                "output_path": str(output_path),
                "blur_exists": blur_exists,
                "blur_path": str(blur_path),
                "mtime": int(video.stat().st_mtime),
            }
        )

    _inspect_dir(root)
    for child in sorted(root.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        if child.is_dir():
            _inspect_dir(child)

    return takes


def merge_take(
    ffmpeg_exe: str,
    take_dir: str,
    video_name: str = "",
    audio_codec: str = "aac",
    audio_bitrate: str = "192k",
    output_name: str = "output.mp4",
) -> dict[str, Any]:
    ff = Path(ffmpeg_exe)
    if not ff.exists():
        raise FileNotFoundError(f"找不到 FFmpeg: {ffmpeg_exe}")

    d = Path(take_dir)
    audio = d / "audio.wav"
    if not audio.exists():
        raise FileNotFoundError(f"找不到音频文件: {audio}")

    video = (d / video_name) if video_name else None
    if not video or not video.exists():
        for name in VIDEO_CANDIDATES:
            cand = d / name
            if cand.exists():
                video = cand
                break
    if not video or not video.exists():
        raise FileNotFoundError(f"在 {take_dir} 中找不到视频文件")

    clean_out = Path(output_name).name or "output.mp4"
    out_path = d / clean_out

    cmd = [
        str(ff),
        "-y",
        "-i",
        str(video),
        "-i",
        str(audio),
        "-c:v",
        "copy",
    ]
    if audio_codec == "flac":
        cmd.extend(["-c:a", "flac"])
    elif audio_codec == "copy":
        cmd.extend(["-c:a", "copy"])
    else:
        cmd.extend(["-c:a", "aac", "-b:a", audio_bitrate])

    cmd.extend(["-shortest", str(out_path)])

    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg 合并失败 (code {proc.returncode}):\n{proc.stderr[-800:]}")

    return {
        "ok": True,
        "output": str(out_path),
        "size_mb": round(out_path.stat().st_size / (1024 * 1024), 2) if out_path.exists() else 0,
        "cmd": subprocess.list2cmdline(cmd),
    }
