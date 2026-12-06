"""Configuration management and environment auto-detection for CS2 HLAE Workbench."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
CONFIG_FILE = REPO_ROOT / "workbench_config.json"
PRESETS_RESHADE_DIR = REPO_ROOT / "presets" / "reshade"
PRESETS_SKINS_DIR = REPO_ROOT / "presets" / "skins"

DEFAULT_CONFIG: dict[str, Any] = {
    "paths": {
        "cs2_dir": "",
        "hlae_exe": str(TOOLS_DIR / "hlae" / "HLAE.exe"),
        "ffmpeg_exe": str(TOOLS_DIR / "hlae" / "ffmpeg" / "bin" / "ffmpeg.exe"),
        "blur_exe": str(TOOLS_DIR / "blur" / "blur-cli.exe"),
        "record_dir": str(REPO_ROOT / "records"),
    },
    "launcher": {
        "width": 1920,
        "height": 1080,
        "windowed": True,
        "noborder": False,
        "insecure": True,
        "novid": True,
        "console": True,
        "sv_lan": True,
        "extra_args": "",
        "use_custom_loader": False,
        "custom_dlls": [],
        "companion_exe": "",
        "companion_args": "",
        "companion_delay_sec": 3,
        "auto_launch_companion": False,
    },
    "hlae": {
        "fps": 240,
        "fov": 90,
        "campath_enabled": True,
        "campath_hold": False,
        "record_campath": True,
        "reshade_enabled": True,
        "stream_raw": True,
        "stream_depth": True,
        "depth_val": 1024,
        "stream_matte_entity": False,
        "stream_matte_world": False,
        "sv_specnoclip": 0,
        "observer_crosshair": 0,
        "voice_enabled": True,
        "radar_circle_lock": True,
        "radar_scale": 0.35,
        "radar_icon_scale_min": 0.40,
        "bind_rec_start": "uparrow",
        "bind_rec_end": "downarrow",
        "enable_campath_binds": False,
        "bind_campath_add": "f5",
        "bind_campath_clear": "f6",
        "bind_demo_pause": "f7",
        "default_ffmpeg_preset": "c1",
    },
    "skins": {
        "enabled_vpks": ["pov.vpk"],
        "active_profile": "default",
        "export_path": "",
        "loadout": {
            "weapon_ak47": {
                "weapon_id": "weapon_ak47",
                "weapon_name": "AK-47",
                "defindex": 7,
                "skin_name": "野荷 | Wild Lotus",
                "paint_index": 724,
                "wear": 0.0042,
                "seed": 661,
                "stattrak": True,
                "stattrak_count": 1337,
                "nametag": "",
                "team": "both",
                "rarity_color": "#eb4b4b",
                "min_float": 0.0,
                "max_float": 1.0,
            },
            "weapon_awp": {
                "weapon_id": "weapon_awp",
                "weapon_name": "AWP",
                "defindex": 9,
                "skin_name": "永恒之枪 | Gungnir",
                "paint_index": 756,
                "wear": 0.0088,
                "seed": 412,
                "stattrak": False,
                "stattrak_count": 0,
                "nametag": "",
                "team": "both",
                "rarity_color": "#eb4b4b",
                "min_float": 0.0,
                "max_float": 0.6,
            },
            "weapon_knife_butterfly": {
                "weapon_id": "weapon_knife_butterfly",
                "weapon_name": "蝴蝶刀",
                "defindex": 515,
                "skin_name": "伽玛多普勒 (绿宝石) | Gamma Doppler Emerald",
                "paint_index": 568,
                "wear": 0.0066,
                "seed": 763,
                "stattrak": True,
                "stattrak_count": 999,
                "nametag": "",
                "team": "both",
                "rarity_color": "#eb4b4b",
                "min_float": 0.0,
                "max_float": 0.08,
            },
            "sporty_gloves": {
                "weapon_id": "sporty_gloves",
                "weapon_name": "运动手套",
                "defindex": 5030,
                "skin_name": "树篱迷宫 | Hedge Maze",
                "paint_index": 10038,
                "wear": 0.068,
                "seed": 500,
                "stattrak": False,
                "stattrak_count": 0,
                "nametag": "",
                "team": "both",
                "rarity_color": "#e4ae39",
                "min_float": 0.06,
                "max_float": 0.8,
            },
        },
        "profiles": {
            "default": {
                "name": "默认 POV + 顶级饰品",
                "vpks": ["pov.vpk"],
                "custom_dlls": [],
                "companion_exe": "",
                "note": "含 pov.vpk 与默认示范配装",
            }
        },
    },
    "reshade": {
        "active_preset": "00_Bad0RANG3_CS2_SSR.ini",
        "gpu_vendor": "nvidia",
        "auto_sync_on_deploy": True,
    },
    "merger": {
        "audio_bitrate": "192k",
        "audio_codec": "aac",
        "output_name": "output.mp4",
    },
    "blur": {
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
        "video_container": "mp4",
        "custom_ffmpeg_filters": "",
        "svp_preset": "weak",
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(result.get(k), dict):
            result[k] = _deep_merge(result[k], v)
        else:
            result[k] = copy.deepcopy(v)
    return result


def load_config() -> dict[str, Any]:
    if CONFIG_FILE.exists():
        try:
            with CONFIG_FILE.open("r", encoding="utf-8") as f:
                data = json.load(f)
            return _deep_merge(DEFAULT_CONFIG, data)
        except Exception:
            pass
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    detected = detect_environment(cfg)
    for key in ("cs2_dir", "hlae_exe", "ffmpeg_exe", "blur_exe"):
        if not cfg["paths"][key] and detected["detected_paths"].get(key):
            cfg["paths"][key] = detected["detected_paths"][key]
    return cfg


def save_config(cfg: dict[str, Any]) -> dict[str, Any]:
    merged = _deep_merge(DEFAULT_CONFIG, cfg)
    with CONFIG_FILE.open("w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    return merged


def _find_steam_cs2_dirs() -> list[Path]:
    candidates: list[Path] = []
    # Try Windows Registry for SteamPath
    try:
        import winreg

        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            for subkey in (r"Software\Valve\Steam", r"Software\WOW6432Node\Valve\Steam"):
                try:
                    with winreg.OpenKey(hive, subkey) as key:
                        steam_path, _ = winreg.QueryValueEx(key, "SteamPath")
                        if steam_path:
                            sp = Path(steam_path)
                            candidates.append(sp / "steamapps" / "common" / "Counter-Strike Global Offensive")
                            vdf = sp / "steamapps" / "libraryfolders.vdf"
                            if vdf.exists():
                                text = vdf.read_text(encoding="utf-8", errors="ignore")
                                import re

                                for m in re.finditer(r'"path"\s+"([^"]+)"', text):
                                    lib = Path(m.group(1).replace("\\\\", "\\"))
                                    candidates.append(lib / "steamapps" / "common" / "Counter-Strike Global Offensive")
                except OSError:
                    continue
    except ImportError:
        pass

    # Common drive guesses
    for drive in ("C", "D", "E", "F", "G"):
        candidates.extend(
            [
                Path(f"{drive}:/SteamLibrary/steamapps/common/Counter-Strike Global Offensive"),
                Path(f"{drive}:/Steam/steamapps/common/Counter-Strike Global Offensive"),
                Path(f"{drive}:/Program Files (x86)/Steam/steamapps/common/Counter-Strike Global Offensive"),
            ]
        )

    seen: set[str] = set()
    unique: list[Path] = []
    for p in candidates:
        key = str(p).lower()
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique


def _find_hlae_candidates() -> list[Path]:
    candidates: list[Path] = [
        TOOLS_DIR / "hlae" / "HLAE.exe",
    ]
    for drive in ("C", "D", "E", "F"):
        candidates.extend(
            [
                Path(f"{drive}:/Program Files (x86)/HLAE/HLAE.exe"),
                Path(f"{drive}:/Program Files (x86)/HLAE FFMPEG/HLAE.exe"),
                Path(f"{drive}:/Program Files/HLAE/HLAE.exe"),
                Path(f"{drive}:/HLAE/HLAE.exe"),
                Path(f"{drive}:/Tools/HLAE/HLAE.exe"),
                Path(f"{drive}:/CS2/HLAE/HLAE.exe"),
            ]
        )
    return candidates


def _find_ffmpeg_candidates(hlae_exe: str = "") -> list[Path]:
    candidates: list[Path] = [
        TOOLS_DIR / "hlae" / "ffmpeg" / "bin" / "ffmpeg.exe",
        TOOLS_DIR / "ffmpeg" / "bin" / "ffmpeg.exe",
    ]
    if hlae_exe:
        hp = Path(hlae_exe).parent
        candidates.append(hp / "ffmpeg" / "bin" / "ffmpeg.exe")
    for drive in ("C", "D", "E", "F"):
        candidates.extend(
            [
                Path(f"{drive}:/Program Files (x86)/HLAE FFMPEG/ffmpeg/bin/ffmpeg.exe"),
                Path(f"{drive}:/Program Files (x86)/HLAE/ffmpeg/bin/ffmpeg.exe"),
                Path(f"{drive}:/HLAE/ffmpeg/bin/ffmpeg.exe"),
                Path(f"{drive}:/ffmpeg/bin/ffmpeg.exe"),
            ]
        )
    # Check PATH
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if entry:
            candidates.append(Path(entry) / "ffmpeg.exe")
    return candidates


def detect_environment(cfg: dict[str, Any]) -> dict[str, Any]:
    paths = cfg.get("paths", {})
    detected_paths: dict[str, str] = {}

    cs2_dir = Path(paths["cs2_dir"]) if paths.get("cs2_dir") else None
    if not cs2_dir or not (cs2_dir / "game" / "bin" / "win64" / "cs2.exe").exists():
        for cand in _find_steam_cs2_dirs():
            if (cand / "game" / "bin" / "win64" / "cs2.exe").exists():
                detected_paths["cs2_dir"] = str(cand)
                if not cs2_dir:
                    cs2_dir = cand
                break

    hlae_exe = Path(paths["hlae_exe"]) if paths.get("hlae_exe") else None
    if not hlae_exe or not hlae_exe.exists():
        for cand in _find_hlae_candidates():
            if cand.exists():
                detected_paths["hlae_exe"] = str(cand)
                if not hlae_exe:
                    hlae_exe = cand
                break

    ffmpeg_exe = Path(paths["ffmpeg_exe"]) if paths.get("ffmpeg_exe") else None
    if not ffmpeg_exe or not ffmpeg_exe.exists():
        for cand in _find_ffmpeg_candidates(str(hlae_exe) if hlae_exe else ""):
            if cand.exists():
                detected_paths["ffmpeg_exe"] = str(cand)
                if not ffmpeg_exe:
                    ffmpeg_exe = cand
                break

    blur_exe = Path(paths["blur_exe"]) if paths.get("blur_exe") else None
    if not blur_exe or not blur_exe.exists():
        for cand in (
            REPO_ROOT / "tools" / "blur" / "blur-cli.exe",
            Path(r"C:\Program Files (x86)\blur\blur-cli.exe"),
            Path(r"C:\Program Files\blur\blur-cli.exe"),
            Path(os.path.expandvars(r"%LOCALAPPDATA%\blur\blur-cli.exe")),
            Path(r"D:\blur\blur-cli.exe"),
        ):
            if cand.exists():
                detected_paths["blur_exe"] = str(cand)
                if not blur_exe:
                    blur_exe = cand
                break

    cs2_exe_ok = bool(cs2_dir and (cs2_dir / "game" / "bin" / "win64" / "cs2.exe").exists())
    gameinfo_ok = bool(cs2_dir and (cs2_dir / "game" / "csgo" / "gameinfo.gi").exists())
    hlae_ok = bool(hlae_exe and hlae_exe.exists())
    afx_hook_ok = bool(hlae_exe and (hlae_exe.parent / "x64" / "AfxHookSource2.dll").exists())
    ffmpeg_ok = bool(ffmpeg_exe and ffmpeg_exe.exists())
    blur_ok = bool(blur_exe and blur_exe.exists())

    reshade_dll_ok = False
    reshade_parked = False
    reshade_ini_ok = False
    reshade_addon_ok = False
    if cs2_dir:
        win64 = cs2_dir / "game" / "bin" / "win64"
        reshade_dll_ok = any((win64 / name).exists() for name in ("dxgi.dll", "d3d11.dll", "ReShade64.dll"))
        reshade_parked = (not reshade_dll_ok) and (win64 / "dxgi.dll.disabled").exists()
        reshade_ini_ok = (win64 / "ReShade.ini").exists()
        if win64.exists():
            reshade_addon_ok = any(
                "advancedfx" in p.name.lower() or p.suffix.lower() in (".addon", ".addon64")
                for p in win64.iterdir()
                if p.is_file()
            )

    record_dir = Path(paths.get("record_dir", str(REPO_ROOT / "records")))

    return {
        "detected_paths": detected_paths,
        "status": {
            "cs2": {"ok": cs2_exe_ok, "path": str(cs2_dir) if cs2_dir else ""},
            "gameinfo": {"ok": gameinfo_ok},
            "hlae": {"ok": hlae_ok, "afx_hook": afx_hook_ok, "path": str(hlae_exe) if hlae_exe else ""},
            "ffmpeg": {"ok": ffmpeg_ok, "path": str(ffmpeg_exe) if ffmpeg_exe else ""},
            "blur": {"ok": blur_ok, "path": str(blur_exe) if blur_exe else ""},
            "reshade": {
                "ok": reshade_dll_ok or reshade_parked,
                "active": reshade_dll_ok,
                "parked": reshade_parked,
                "ini_exists": reshade_ini_ok,
                "addon_ok": reshade_addon_ok,
            },
            "record_dir": {"ok": record_dir.exists(), "path": str(record_dir)},
        },
    }
