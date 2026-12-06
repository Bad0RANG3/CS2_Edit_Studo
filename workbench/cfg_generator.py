"""Generate and synchronize hlae.cfg and ffmpeg.cfg with CS2 cfg directory."""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

from .config_manager import REPO_ROOT


def generate_hlae_cfg(cfg: dict[str, Any]) -> str:
    h = cfg.get("hlae", {})
    record_dir = cfg.get("paths", {}).get("record_dir", str(REPO_ROOT / "records")).rstrip("\\/")

    fps = int(h.get("fps", 240))
    fov = int(h.get("fov", 90))
    campath_enabled = 1 if h.get("campath_enabled", True) else 0
    campath_hold = 1 if h.get("campath_hold", False) else 0
    record_campath = 1 if h.get("record_campath", True) else 0
    reshade_enabled = 1 if h.get("reshade_enabled", True) else 0
    sv_specnoclip = int(h.get("sv_specnoclip", 0))
    observer_crosshair = int(h.get("observer_crosshair", 0))
    voice_val = -1 if h.get("voice_enabled", True) else 0

    depth_val = int(h.get("depth_val", 1024))
    stream_raw = bool(h.get("stream_raw", True))
    stream_depth = bool(h.get("stream_depth", True))
    stream_matte_entity = bool(h.get("stream_matte_entity", False))
    stream_matte_world = bool(h.get("stream_matte_world", False))

    radar_lock = bool(h.get("radar_circle_lock", True))
    radar_scale = float(h.get("radar_scale", 0.35))
    radar_icon_min = float(h.get("radar_icon_scale_min", 0.40))

    bind_start = str(h.get("bind_rec_start", "uparrow")).strip() or "uparrow"
    bind_end = str(h.get("bind_rec_end", "downarrow")).strip() or "downarrow"

    lines = [
        "// ═══════════════════════════════════════════════════════════════",
        "//   CS2 HLAE Moviemaking Workbench — 自动生成的录制配置",
        "// ═══════════════════════════════════════════════════════════════",
        "",
        "// 实现 HLAE 录制",
        'alias rec          "demo_timescale 1; fps_max 0; echo >>> HLAE录制开始; mirv_streams record start";',
        'alias rec_end      "fps_max 0; mirv_streams record end; echo >>> HLAE录制结束";',
        'alias checkSetting "echo;echo [当前录制FPS]; mirv_streams record fps; echo";',
        "",
        "// ─────────────────────────  HLAE 核心设置 ─────────────────────────",
        "sv_cheats                   1          // 开启作弊 (Demo/本地)",
        f"sv_specnoclip               {sv_specnoclip}          // 运镜平滑 <0.关闭 1.开启>",
        f"cl_show_observer_crosshair  {observer_crosshair}          // 显示玩家准星 <0.否 1.好友及队友 2.所有人>",
        "cl_clock_correction         0          // 修复 Demo 卡顿",
        f"tv_listen_voice_indices     {voice_val}         // 玩家语音",
        f"tv_listen_voice_indices_h   {voice_val}         // 玩家语音 32bit",
        f"mirv_campath enabled        {campath_enabled}          // 镜头运动路径",
        f"mirv_campath hold           {campath_hold}          // 镜头首尾是否保持",
        f"mirv_input fov              {fov}         // 默认运镜 FOV",
        f'mirv_streams record name   "{record_dir}" // 录制输出目录',
        f"mirv_reshade enabled        {reshade_enabled}          // ReShade 画面重塑联动",
        f"mirv_streams record campath enabled {record_campath}  // 录制时记录镜头机位",
        f"mirv_streams record fps     {fps}        // 录制帧率",
        "",
        "// ─────────────────────────  录制通道 (Streams) ─────────────────────",
    ]

    if stream_raw:
        lines.append("mirv_streams add normal raw            // 原始层")
    if stream_depth:
        lines.append("mirv_streams add depth depth           // 深度层")
        lines.append(f"mirv_streams edit depth depthVal {depth_val}  // 深度范围 建议 1024 / 2048")
    if stream_matte_entity:
        lines.append("mirv_streams add matteEntity matteEntity // 绿幕人物层")
    if stream_matte_world:
        lines.append("mirv_streams add matteWorld matteWorld   // 绿幕场景层")

    lines.append("")
    if radar_lock:
        lines.extend(
            [
                "// ─────────────────────────  雷达与纯净画面设置 ───────────────────",
                "cl_spec_show_bindings 0                // 关闭底部观战按键提示",
                "spec_show_xray 0                       // 关闭 X 射线透视",
                "cl_demo_predict 0                      // 关闭实况回放 (消除右上角禁用提示)",
                "mirv_panorama panelstyle panelId=trueview_row opacity=0 // 隐藏右上角实况回放提示(保留击杀提示)",
                "r_show_build_info 0                    // 隐藏左下角版本水印",
                "cl_hud_telemetry_frametime_show 0      // 隐藏右上角帧时间/FPS 统计",
                "cl_hud_telemetry_ping_show 0           // 隐藏右上角延迟统计",
                "cl_hud_telemetry_net_misdelivery_show 0 // 隐藏右上角丢包提示",
                "cl_radar_show_all_players_when_spectating 0 // 观战/Demo 雷达仅显示己方视野内玩家",
                "mp_radar_showall 0                     // 雷达不强制显示全图敌人",
                f"cl_radar_icon_scale_min {radar_icon_min:.6f}",
                f"cl_radar_scale {radar_scale:.6f}",
                "cl_radar_scale_dynamic 0",
                "cl_radar_square_always 0",
                "cl_radar_square_when_spectating 0",
                "",
            ]
        )

    lines.extend(
        [
            "// ─────────────────────────  按键绑定 ──────────────────────────────",
            f'bind {bind_start}   "rec;demo_resume;checkSetting";   // 开始 HLAE 录制并显示通道/帧率',
            f'bind {bind_end} "rec_end;demo_pause";             // 暂停 Demo 并结束录制',
        ]
    )

    if h.get("enable_campath_binds", False):
        b_add = str(h.get("bind_campath_add", "f5")).strip() or "f5"
        b_clr = str(h.get("bind_campath_clear", "f6")).strip() or "f6"
        b_pause = str(h.get("bind_demo_pause", "f7")).strip() or "f7"
        lines.extend(
            [
                f'bind {b_add}    "mirv_campath add; echo >>> 已添加运镜关键帧";',
                f'bind {b_clr}    "mirv_campath clear; echo >>> 已清空运镜路径";',
                f'bind {b_pause}  "demo_togglepause";',
            ]
        )

    lines.extend(
        [
            "",
            f'echo "──── 开始 HLAE 录制 : {bind_start}"',
            f'echo "──── 结束 HLAE 录制 : {bind_end}"',
            f'echo "──── 录制目录       : {record_dir}"',
            f'echo "──── 录制 FPS       : {fps} | ReShade: {reshade_enabled}"',
        ]
    )
    return "\n".join(lines) + "\n"


def update_ffmpeg_default_preset(preset_cmd: str) -> Path:
    ffmpeg_cfg = REPO_ROOT / "ffmpeg.cfg"
    if not ffmpeg_cfg.exists():
        raise FileNotFoundError("找不到 ffmpeg.cfg。")
    text = ffmpeg_cfg.read_text(encoding="utf-8", errors="ignore")
    clean_cmd = re.sub(r"[^a-zA-Z0-9_]", "", preset_cmd) or "c1"
    # Replace the last non-empty command line (default preset)
    new_text = re.sub(
        r"(// 设定默认使用的预设[^\n]*\n)([a-zA-Z0-9_]+;?)\s*$",
        rf"\g<1>{clean_cmd};\n",
        text,
        flags=re.MULTILINE,
    )
    ffmpeg_cfg.write_text(new_text, encoding="utf-8")
    return ffmpeg_cfg


def sync_cfgs(cfg: dict[str, Any], deploy_to_cs2: bool = True) -> dict[str, Any]:
    hlae_content = generate_hlae_cfg(cfg)
    repo_hlae = REPO_ROOT / "hlae.cfg"
    repo_hlae.write_text(hlae_content, encoding="utf-8")

    default_preset = cfg.get("hlae", {}).get("default_ffmpeg_preset", "c1")
    repo_ffmpeg = update_ffmpeg_default_preset(default_preset)

    deployed_paths: list[str] = []
    cs2_dir = cfg.get("paths", {}).get("cs2_dir", "")
    if deploy_to_cs2 and cs2_dir:
        cs2_cfg_dir = Path(cs2_dir) / "game" / "csgo" / "cfg"
        if cs2_cfg_dir.exists():
            dst_hlae = cs2_cfg_dir / "hlae.cfg"
            dst_ffmpeg = cs2_cfg_dir / "ffmpeg.cfg"
            shutil.copy2(repo_hlae, dst_hlae)
            shutil.copy2(repo_ffmpeg, dst_ffmpeg)
            deployed_paths = [str(dst_hlae), str(dst_ffmpeg)]

    return {
        "ok": True,
        "repo_hlae": str(repo_hlae),
        "repo_ffmpeg": str(repo_ffmpeg),
        "deployed_paths": deployed_paths,
        "hlae_preview": hlae_content,
    }
