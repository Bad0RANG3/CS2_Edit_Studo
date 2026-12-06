"""Motion blur integration via f0e/blur (blur-cli.exe v2.x)."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from . import config_manager

BLUR_PRESETS: dict[str, dict[str, Any]] = {
    "cs2_fragmovie_60": {
        "label": "CS2 集锦标准 (60fps · 1.0 模糊)",
        "desc": "适合 240/480fps HLAE 素材直接混合，丝滑不糊",
        "params": {
            "blur": True,
            "blur_amount": 1.0,
            "blur_output_fps": 60,
            "blur_weighting": "equal",
            "blur_gamma": 1.0,
            "interpolate": False,
            "interpolated_fps": 1200,
            "interpolation_method": "svp",
            "deduplicate": False,
            "encode_preset": "h264",
            "quality": 16,
            "gpu_decoding": True,
            "gpu_interpolation": True,
            "gpu_encoding": True,
            "timescale": False,
            "input_timescale": 1.0,
            "output_timescale": 1.0,
            "filters": False,
            "brightness": 1.0,
            "saturation": 1.0,
            "contrast": 1.0,
        },
    },
    "cs2_heavy_cinematic": {
        "label": "电影强动感 (60fps · 1.35 高斯)",
        "desc": "高斯权重 + 更强快门拖影，适合慢镜/拉枪大片",
        "params": {
            "blur": True,
            "blur_amount": 1.35,
            "blur_output_fps": 60,
            "blur_weighting": "gaussian_sym",
            "blur_gamma": 1.0,
            "interpolate": False,
            "interpolated_fps": 1200,
            "interpolation_method": "svp",
            "deduplicate": False,
            "encode_preset": "h264",
            "quality": 15,
            "gpu_decoding": True,
            "gpu_interpolation": True,
            "gpu_encoding": True,
            "timescale": False,
            "input_timescale": 1.0,
            "output_timescale": 1.0,
            "filters": False,
            "brightness": 1.0,
            "saturation": 1.05,
            "contrast": 1.02,
        },
    },
    "cs2_svp_smooth": {
        "label": "SVP 补帧 + 模糊 (60fps · 1200fps 补帧)",
        "desc": "低帧率/普通录屏先 SVP 补帧至 1200fps 再动态模糊",
        "params": {
            "blur": True,
            "blur_amount": 1.0,
            "blur_output_fps": 60,
            "blur_weighting": "equal",
            "blur_gamma": 1.0,
            "interpolate": True,
            "interpolated_fps": 1200,
            "interpolation_method": "svp",
            "deduplicate": True,
            "encode_preset": "h264",
            "quality": 16,
            "gpu_decoding": True,
            "gpu_interpolation": True,
            "gpu_encoding": True,
            "timescale": False,
            "input_timescale": 1.0,
            "output_timescale": 1.0,
            "filters": False,
            "brightness": 1.0,
            "saturation": 1.0,
            "contrast": 1.0,
        },
    },
    "cs2_crisp_120": {
        "label": "高帧清爽 (120fps · 0.85 模糊)",
        "desc": "输出 120fps 方便剪辑软件二次变速/抽帧",
        "params": {
            "blur": True,
            "blur_amount": 0.85,
            "blur_output_fps": 120,
            "blur_weighting": "equal",
            "blur_gamma": 1.0,
            "interpolate": False,
            "interpolated_fps": 1200,
            "interpolation_method": "svp",
            "deduplicate": False,
            "encode_preset": "h264",
            "quality": 16,
            "gpu_decoding": True,
            "gpu_interpolation": True,
            "gpu_encoding": True,
            "timescale": False,
            "input_timescale": 1.0,
            "output_timescale": 1.0,
            "filters": False,
            "brightness": 1.0,
            "saturation": 1.0,
            "contrast": 1.0,
        },
    },
}


def detect_blur_cli(configured: str = "") -> str:
    """Locate blur-cli.exe on this machine."""
    candidates: list[Path] = []
    if configured:
        candidates.append(Path(configured))
    candidates.extend(
        [
            config_manager.REPO_ROOT / "tools" / "blur" / "blur-cli.exe",
            Path(r"C:\Program Files (x86)\blur\blur-cli.exe"),
            Path(r"C:\Program Files\blur\blur-cli.exe"),
            Path(os.path.expandvars(r"%LOCALAPPDATA%\blur\blur-cli.exe")),
            Path(r"D:\blur\blur-cli.exe"),
        ]
    )
    for cand in candidates:
        if cand.exists() and cand.is_file():
            return str(cand)
    found = shutil.which("blur-cli") or shutil.which("blur-cli.exe")
    return found or ""


def get_blur_status(cfg: dict[str, Any]) -> dict[str, Any]:
    configured = cfg.get("paths", {}).get("blur_exe", "")
    exe = detect_blur_cli(configured)
    gui_exe = ""
    if exe:
        gui_cand = Path(exe).with_name("blur-gui.exe")
        if gui_cand.exists():
            gui_exe = str(gui_cand)
    return {
        "installed": bool(exe),
        "blur_cli": exe,
        "blur_gui": gui_exe,
        "presets": BLUR_PRESETS,
    }


def _bool_str(val: Any) -> str:
    return "true" if bool(val) else "false"


def _num_str(val: Any, default: float = 1.0) -> str:
    try:
        f = float(val)
        if f.is_integer():
            return str(int(f))
        return f"{f:.4f}".rstrip("0").rstrip(".")
    except (TypeError, ValueError):
        return str(default)


def build_blur_config_text(params: dict[str, Any]) -> str:
    """Generate a valid [blur v2.45] configuration file."""
    p = {**config_manager.DEFAULT_CONFIG["blur"], **(params or {})}
    lines = [
        "[blur v2.45]",
        "",
        "- blur",
        f"blur: {_bool_str(p.get('blur', True))}",
        f"blur amount: {_num_str(p.get('blur_amount', 1.0), 1.0)}",
        f"blur output fps: {int(p.get('blur_output_fps', 60))}",
        f"blur weighting: {str(p.get('blur_weighting', 'equal')).strip() or 'equal'}",
        f"blur gamma: {_num_str(p.get('blur_gamma', 1.0), 1.0)}",
        "",
        "- interpolation",
        f"interpolate: {_bool_str(p.get('interpolate', False))}",
        f"interpolated fps: {int(p.get('interpolated_fps', 1200))}",
        f"interpolation method: {str(p.get('interpolation_method', 'svp')).strip() or 'svp'}",
        "",
        "- pre-interpolation",
        "pre-interpolate: false",
        "pre-interpolated fps: 360",
        "",
        "- deduplication",
        f"deduplicate: {_bool_str(p.get('deduplicate', False))}",
        "deduplicate method: svp",
        "",
        "- rendering",
        f"encode preset: {str(p.get('encode_preset', 'h264')).strip() or 'h264'}",
        f"quality: {int(p.get('quality', 16))}",
        "preview: false",
        "detailed filenames: false",
        "copy dates: false",
        "",
        "- gpu acceleration",
        f"gpu decoding: {_bool_str(p.get('gpu_decoding', True))}",
        f"gpu interpolation: {_bool_str(p.get('gpu_interpolation', True))}",
        f"gpu encoding: {_bool_str(p.get('gpu_encoding', True))}",
        "",
        "- timescale",
        f"timescale: {_bool_str(p.get('timescale', False))}",
        f"input timescale: {_num_str(p.get('input_timescale', 1.0), 1.0)}",
        f"output timescale: {_num_str(p.get('output_timescale', 1.0), 1.0)}",
        "adjust timescaled audio pitch: false",
        "",
        "- filters",
        f"filters: {_bool_str(p.get('filters', False))}",
        f"brightness: {_num_str(p.get('brightness', 1.0), 1.0)}",
        f"saturation: {_num_str(p.get('saturation', 1.0), 1.0)}",
        f"contrast: {_num_str(p.get('contrast', 1.0), 1.0)}",
        "",
        "- advanced",
        f"advanced: {_bool_str(bool(str(p.get('custom_ffmpeg_filters', '')).strip()))}",
        "",
        "- advanced deduplication",
        "deduplicate range: 2",
        "deduplicate threshold: 0.001",
        "",
        "- advanced rendering",
        f"video container: {str(p.get('video_container', 'mp4')).strip() or 'mp4'}",
        f"custom ffmpeg filters: {str(p.get('custom_ffmpeg_filters', '')).strip()}",
        "debug: false",
        "",
        "- advanced blur",
        "blur weighting gaussian std dev: 1",
        "blur weighting gaussian mean: 2",
        "blur weighting gaussian bound: [0,2]",
        "",
        "- advanced interpolation",
        f"svp interpolation preset: {str(p.get('svp_preset', 'weak')).strip() or 'weak'}",
        "svp interpolation algorithm: 13",
        "interpolation block size: 8",
        "interpolation mask area: 0",
        "rife model: rife-v4.26_ensembleFalse",
        "",
        "- manual svp override",
        "manual svp: false",
        "super string: ",
        "vectors string: ",
        "smooth string: ",
        "",
    ]
    return "\r\n".join(lines)


def render_blur(
    blur_cli: str,
    input_video: str,
    params: dict[str, Any],
    output_video: str = "",
) -> dict[str, Any]:
    """Run blur-cli.exe on an input video with generated config."""
    exe = detect_blur_cli(blur_cli)
    if not exe:
        raise FileNotFoundError(
            "未检测到 blur-cli.exe！请先安装 f0e/blur (https://github.com/f0e/blur/releases) 并在路径中指定 blur-cli.exe。"
        )

    src = Path(input_video)
    if not src.exists() or not src.is_file():
        raise FileNotFoundError(f"找不到输入视频文件: {input_video}")

    ext = str(params.get("video_container", "mp4")).strip().lstrip(".") or "mp4"
    if output_video:
        out_path = Path(output_video)
        if not out_path.is_absolute():
            out_path = src.parent / out_path.name
    else:
        stem = src.stem
        if stem.endswith("_blur"):
            out_name = f"{stem}.{ext}"
        else:
            out_name = f"{stem}_blur.{ext}"
        out_path = src.parent / out_name

    cfg_text = build_blur_config_text(params)

    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".cfg",
        prefix="cs2_hlae_blur_",
        delete=False,
        encoding="utf-8",
    ) as tf:
        tf.write(cfg_text)
        cfg_path = Path(tf.name)

    try:
        cmd = [
            exe,
            "-i",
            str(src),
            "-o",
            str(out_path),
            "-c",
            str(cfg_path),
        ]
        proc = subprocess.run(
            cmd,
            cwd=str(Path(exe).parent),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
        )
        if proc.returncode != 0 or not out_path.exists():
            tail = (proc.stderr or proc.stdout or "")[-1200:]
            raise RuntimeError(f"Blur 渲染失败 (code {proc.returncode}):\n{tail}")

        return {
            "ok": True,
            "input": str(src),
            "output": str(out_path),
            "size_mb": round(out_path.stat().st_size / (1024 * 1024), 2),
            "cmd": subprocess.list2cmdline(cmd),
            "log": (proc.stdout or "")[-600:],
        }
    finally:
        try:
            cfg_path.unlink(missing_ok=True)
        except Exception:
            pass
