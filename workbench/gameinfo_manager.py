"""Safe management of CS2 gameinfo.gi SearchPaths and custom VPK skin/model packs."""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

from .config_manager import PRESETS_SKINS_DIR, REPO_ROOT

MANAGED_TAG = "// [CS2_HLAE_WORKBENCH]"


def get_gameinfo_path(cs2_dir: str) -> Path | None:
    if not cs2_dir:
        return None
    p = Path(cs2_dir) / "game" / "csgo" / "gameinfo.gi"
    return p if p.exists() else None


def get_backup_path(gameinfo_path: Path) -> Path:
    return gameinfo_path.with_suffix(".gi.workbench.bak")


def list_available_vpks(cs2_dir: str = "") -> list[dict[str, Any]]:
    """Scan repo root (pov.vpk), presets/skins/, and CS2 game/csgo/ for custom VPKs."""
    items: dict[str, dict[str, Any]] = {}

    def _add(p: Path, source: str) -> None:
        name = p.name
        if name.startswith("pak01_") or name.startswith("pak02_"):
            return
        key = name.lower()
        stat = p.stat()
        existing = items.get(key)
        if existing:
            existing["sources"].append(source)
            if source == "cs2":
                existing["in_cs2"] = True
            return
        items[key] = {
            "name": name,
            "size_bytes": stat.st_size,
            "path": str(p),
            "sources": [source],
            "in_cs2": source == "cs2",
            "is_builtin": name.lower() == "pov.vpk",
        }

    root_pov = REPO_ROOT / "pov.vpk"
    if root_pov.exists():
        _add(root_pov, "repo")

    if PRESETS_SKINS_DIR.exists():
        for p in sorted(PRESETS_SKINS_DIR.glob("*.vpk")):
            _add(p, "skins_dir")

    if cs2_dir:
        csgo_dir = Path(cs2_dir) / "game" / "csgo"
        if csgo_dir.exists():
            for p in sorted(csgo_dir.glob("*.vpk")):
                _add(p, "cs2")

    return sorted(items.values(), key=lambda x: (not x["is_builtin"], x["name"].lower()))


def parse_mounted_vpks(cs2_dir: str) -> dict[str, Any]:
    gi = get_gameinfo_path(cs2_dir)
    if not gi:
        return {
            "exists": False,
            "has_backup": False,
            "mounted_vpks": [],
            "search_paths_preview": "",
        }
    text = gi.read_text(encoding="utf-8", errors="ignore")
    mounted: list[str] = []
    for m in re.finditer(r'^\s*Game\s+csgo/([^\s/"\']+\.vpk)\b', text, flags=re.MULTILINE | re.IGNORECASE):
        mounted.append(m.group(1))

    preview = ""
    sp_match = re.search(r"SearchPaths\s*\{[^}]*\}", text, flags=re.DOTALL)
    if sp_match:
        preview = sp_match.group(0)

    return {
        "exists": True,
        "path": str(gi),
        "has_backup": get_backup_path(gi).exists(),
        "mounted_vpks": mounted,
        "search_paths_preview": preview,
    }


def apply_vpks_to_cs2(cs2_dir: str, enabled_vpks: list[str]) -> dict[str, Any]:
    """Copy enabled VPKs into game/csgo/ and safely update gameinfo.gi SearchPaths."""
    gi = get_gameinfo_path(cs2_dir)
    if not gi:
        raise FileNotFoundError("找不到 CS2 的 gameinfo.gi，请先在设置中配置正确的 CS2 安装目录。")

    csgo_dir = Path(cs2_dir) / "game" / "csgo"
    copied: list[str] = []
    missing: list[str] = []

    # Copy enabled VPKs from repo or presets/skins/ into game/csgo/
    for vpk_name in enabled_vpks:
        clean_name = Path(vpk_name).name
        target = csgo_dir / clean_name
        src_candidates = [
            PRESETS_SKINS_DIR / clean_name,
            REPO_ROOT / clean_name,
        ]
        src = next((p for p in src_candidates if p.exists()), None)
        if src:
            if not target.exists() or src.stat().st_size != target.stat().st_size:
                shutil.copy2(src, target)
            copied.append(clean_name)
        elif target.exists():
            copied.append(clean_name)
        else:
            missing.append(clean_name)

    # Backup original gameinfo.gi once before first modification
    backup = get_backup_path(gi)
    if not backup.exists():
        shutil.copy2(gi, backup)

    text = gi.read_text(encoding="utf-8", errors="ignore")

    # Remove previously managed VPK lines and any standalone csgo/*.vpk lines inside SearchPaths
    lines = text.splitlines(keepends=True)
    new_lines: list[str] = []
    in_search_paths = False
    inserted = False

    for line in lines:
        if re.search(r"\bSearchPaths\b", line):
            in_search_paths = True
        if in_search_paths and "}" in line:
            in_search_paths = False

        if in_search_paths:
            # Skip existing workbench-managed lines or custom .vpk mount lines
            if MANAGED_TAG in line or re.match(r'^\s*Game\s+csgo/[^\s/"\']+\.vpk\b', line, flags=re.IGNORECASE):
                continue

            # Insert right before "Game    csgo" (not csgo_imported / csgo_core / csgo_lv)
            if not inserted and re.match(r"^\s*Game\s+csgo\s*(//.*)?$", line):
                indent_match = re.match(r"^(\s*)", line)
                indent = indent_match.group(1) if indent_match else "        "
                for vpk in copied:
                    new_lines.append(f"{indent}Game    csgo/{vpk}        {MANAGED_TAG}\n")
                inserted = True

        new_lines.append(line)

    if not inserted and copied:
        raise RuntimeError("未能在 gameinfo.gi 的 SearchPaths 中定位到 'Game    csgo' 行，已中止写入以保护原文件。")

    gi.write_text("".join(new_lines), encoding="utf-8")
    return {
        "ok": True,
        "copied": copied,
        "missing": missing,
        "backup_path": str(backup),
        "state": parse_mounted_vpks(cs2_dir),
    }


def restore_gameinfo(cs2_dir: str) -> dict[str, Any]:
    """Restore clean gameinfo.gi from backup, or strip managed VPK mount lines."""
    gi = get_gameinfo_path(cs2_dir)
    if not gi:
        raise FileNotFoundError("找不到 CS2 的 gameinfo.gi。")

    backup = get_backup_path(gi)
    if backup.exists():
        shutil.copy2(backup, gi)
        mode = "restored_from_backup"
    else:
        text = gi.read_text(encoding="utf-8", errors="ignore")
        cleaned = [
            line
            for line in text.splitlines(keepends=True)
            if MANAGED_TAG not in line and not re.match(r'^\s*Game\s+csgo/[^\s/"\']+\.vpk\b', line, flags=re.IGNORECASE)
        ]
        gi.write_text("".join(cleaned), encoding="utf-8")
        mode = "stripped_vpk_lines"

    return {
        "ok": True,
        "mode": mode,
        "state": parse_mounted_vpks(cs2_dir),
    }
