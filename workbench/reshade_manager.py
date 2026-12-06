"""ReShade preset parsing, editing, depth buffer setup, and CS2 synchronization."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from .config_manager import PRESETS_RESHADE_DIR

PRESET_META: dict[str, dict[str, Any]] = {
    "00_Bad0RANG3_CS2_SSR.ini": {
        "title": "作者私货 · CS2 SSR 质感反射",
        "tag": "🔥 作者自用",
        "desc": "Bad0RANG3 自调私货预设：qUINT_ssr 屏幕空间高光反射 + Colourfulness (0.64) 鲜活通透色彩，武器金属/地面反光质感拉满。",
        "colors": ["#1e2a3a", "#6d5dfc", "#4ecdc4", "#ff6b6b"],
    },
    "01_Cinematic_TealOrange.ini": {
        "title": "电影青橙调色",
        "tag": "电影感",
        "desc": "经典青橙对比色调 + MXAO 环境光遮蔽 + 柔美暗角，适合 Fragmovie 集锦大片。",
        "colors": ["#0f2933", "#1e6070", "#d97b38", "#f4b976"],
    },
    "02_Fragmovie_Crisp.ini": {
        "title": "集锦锐利通透",
        "tag": "高清晰",
        "desc": "LumaSharpen 锐化 + Clarity 局部微对比 + 鲜明自然饱和度，画面干脆利落。",
        "colors": ["#18202c", "#2d4c6b", "#4ca3dd", "#e8f1f8"],
    },
    "03_Moody_Noir.ini": {
        "title": "暗黑情绪大片",
        "tag": "暗黑风",
        "desc": "压暗黑位 + 低饱和冷调 + 胶片颗粒 + 强化阴影，适合慢动作情绪剪辑。",
        "colors": ["#0b0d12", "#202733", "#4b5a6e", "#9aa8ba"],
    },
    "04_DOF_Showcase.ini": {
        "title": "景深特写展示",
        "tag": "景深/饰品",
        "desc": "自动景深虚化 + 柔和泛光 + MXAO，专为刀具/皮肤检视与运镜特写打造。",
        "colors": ["#1b1526", "#4c3575", "#9b6bc2", "#f2c6de"],
    },
    "05_Clean_Natural.ini": {
        "title": "干净自然增强",
        "tag": "轻量",
        "desc": "轻量 SMAA 抗锯齿 + 细微色阶与锐化，保留 CS2 原汁原味同时提升观感。",
        "colors": ["#1b2420", "#3a5a4a", "#78a68a", "#dcebe0"],
    },
}

DEPTH_PROFILES: dict[str, dict[str, str]] = {
    "nvidia": {
        "RESHADE_DEPTH_LINEARIZATION_FAR_PLANE": "256",
        "RESHADE_DEPTH_INPUT_IS_UPSIDE_DOWN": "0",
        "RESHADE_DEPTH_INPUT_IS_REVERSED": "0",
        "RESHADE_DEPTH_INPUT_IS_LOGARITHMIC": "1",
    },
    "amd": {
        "RESHADE_DEPTH_LINEARIZATION_FAR_PLANE": "1000",
        "RESHADE_DEPTH_INPUT_IS_UPSIDE_DOWN": "0",
        "RESHADE_DEPTH_INPUT_IS_REVERSED": "0",
        "RESHADE_DEPTH_INPUT_IS_LOGARITHMIC": "0",
    },
}


def _safe_preset_path(filename: str) -> Path:
    clean = Path(filename).name
    if not clean.lower().endswith(".ini"):
        clean += ".ini"
    PRESETS_RESHADE_DIR.mkdir(parents=True, exist_ok=True)
    return PRESETS_RESHADE_DIR / clean


def parse_ini_preset(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    preprocessor: dict[str, str] = {}
    techniques: list[str] = []
    sorting: list[str] = []
    sections: dict[str, dict[str, str]] = {}
    current_section: str | None = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(";") or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current_section = line[1:-1].strip()
            sections.setdefault(current_section, {})
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip()
            if current_section is None:
                if k == "PreprocessorDefinitions":
                    for item in v.split(","):
                        if "=" in item:
                            pk, pv = item.split("=", 1)
                            preprocessor[pk.strip()] = pv.strip()
                elif k == "Techniques":
                    techniques = [t.strip() for t in v.split(",") if t.strip()]
                elif k == "TechniqueSorting":
                    sorting = [t.strip() for t in v.split(",") if t.strip()]
            else:
                sections[current_section][k] = v

    all_techs = list(dict.fromkeys(sorting + techniques))
    meta = PRESET_META.get(
        path.name,
        {
            "title": path.stem.replace("_", " "),
            "tag": "自定义",
            "desc": "用户自定义 ReShade 预设",
            "colors": ["#1f2937", "#374151", "#6b7280", "#d1d5db"],
        },
    )

    return {
        "filename": path.name,
        "meta": meta,
        "preprocessor": preprocessor,
        "techniques": techniques,
        "all_techniques": all_techs,
        "sections": sections,
        "raw": text,
    }


def serialize_ini_preset(data: dict[str, Any]) -> str:
    pre = data.get("preprocessor", {})
    pre_str = ",".join(f"{k}={v}" for k, v in pre.items())
    techs = data.get("techniques", [])
    all_techs = data.get("all_techniques", techs)
    for t in techs:
        if t not in all_techs:
            all_techs.append(t)

    lines = [
        f"PreprocessorDefinitions={pre_str}",
        f"Techniques={','.join(techs)}",
        f"TechniqueSorting={','.join(all_techs)}",
        "",
    ]

    for sec_name, params in data.get("sections", {}).items():
        lines.append(f"[{sec_name}]")
        for k, v in params.items():
            lines.append(f"{k}={v}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def list_presets() -> list[dict[str, Any]]:
    PRESETS_RESHADE_DIR.mkdir(parents=True, exist_ok=True)
    result = []
    for p in sorted(PRESETS_RESHADE_DIR.glob("*.ini")):
        result.append(parse_ini_preset(p))
    return result


def save_preset(filename: str, data: dict[str, Any]) -> dict[str, Any]:
    path = _safe_preset_path(filename)
    if "raw" in data and isinstance(data["raw"], str) and data.get("save_raw"):
        path.write_text(data["raw"], encoding="utf-8")
    else:
        content = serialize_ini_preset(data)
        path.write_text(content, encoding="utf-8")
    return parse_ini_preset(path)


def delete_preset(filename: str) -> bool:
    path = _safe_preset_path(filename)
    if path.exists():
        path.unlink()
        return True
    return False


def apply_preset_to_cs2(cs2_dir: str, filename: str, gpu_vendor: str = "nvidia") -> dict[str, Any]:
    """Copy preset to <CS2>/game/bin/win64/ and update ReShade.ini PresetPath."""
    if not cs2_dir:
        raise FileNotFoundError("请先配置 CS2 安装目录。")
    win64 = Path(cs2_dir) / "game" / "bin" / "win64"
    if not win64.exists():
        raise FileNotFoundError(f"找不到 CS2 win64 目录: {win64}")

    src = _safe_preset_path(filename)
    if not src.exists():
        raise FileNotFoundError(f"找不到预设文件: {filename}")

    # Apply GPU vendor depth buffer preprocessor definitions if requested
    parsed = parse_ini_preset(src)
    if gpu_vendor in DEPTH_PROFILES:
        parsed["preprocessor"].update(DEPTH_PROFILES[gpu_vendor])
        src.write_text(serialize_ini_preset(parsed), encoding="utf-8")

    presets_dest_dir = win64 / "reshade-presets"
    presets_dest_dir.mkdir(parents=True, exist_ok=True)
    dest_file = presets_dest_dir / src.name
    shutil.copy2(src, dest_file)

    # Update ReShade.ini if present, or create a minimal one pointing to the preset
    reshade_ini = win64 / "ReShade.ini"
    rel_preset = f".\\reshade-presets\\{src.name}"
    if reshade_ini.exists():
        lines = reshade_ini.read_text(encoding="utf-8", errors="ignore").splitlines()
        in_general = False
        updated = False
        out: list[str] = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("[") and stripped.endswith("]"):
                if in_general and not updated:
                    out.append(f"PresetPath={rel_preset}")
                    updated = True
                in_general = stripped.lower() == "[general]"
            elif in_general and stripped.lower().startswith("presetpath="):
                out.append(f"PresetPath={rel_preset}")
                updated = True
                continue
            out.append(line)
        if not updated:
            if not any(l.strip().lower() == "[general]" for l in out):
                out.append("[GENERAL]")
            out.append(f"PresetPath={rel_preset}")
        reshade_ini.write_text("\n".join(out) + "\n", encoding="utf-8")
    else:
        reshade_ini.write_text(
            f"[GENERAL]\nPresetPath={rel_preset}\nPerformanceMode=0\n",
            encoding="utf-8",
        )

    return {
        "ok": True,
        "dest_file": str(dest_file),
        "reshade_ini": str(reshade_ini),
        "gpu_vendor": gpu_vendor,
    }
