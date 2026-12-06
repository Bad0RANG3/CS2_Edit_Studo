"""CS2 Demo Manager: scan .dem files, link external demos, generate aliases, and launch directly."""

from __future__ import annotations

import os
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

KNOWN_MAPS = [
    "mirage",
    "inferno",
    "dust2",
    "nuke",
    "overpass",
    "vertigo",
    "ancient",
    "anubis",
    "train",
    "cache",
    "cobblestone",
    "office",
    "italy",
]


def _guess_map(filename: str) -> str:
    low = filename.lower()
    for m in KNOWN_MAPS:
        if m in low:
            return f"de_{m}" if m not in ("office", "italy") else f"cs_{m}"
    return ""


def _csgo_dir(cs2_dir: str) -> Path | None:
    if not cs2_dir:
        return None
    p = Path(cs2_dir) / "game" / "csgo"
    return p if p.exists() else None


def list_demos(cs2_dir: str) -> list[dict[str, Any]]:
    csgo = _csgo_dir(cs2_dir)
    if not csgo:
        return []

    found: list[Path] = []
    found.extend(csgo.glob("*.dem"))
    replays = csgo / "replays"
    if replays.exists():
        found.extend(replays.glob("*.dem"))

    items: list[dict[str, Any]] = []
    for p in sorted(found, key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            st = p.stat()
        except OSError:
            continue
        rel = p.relative_to(csgo).as_posix()
        stem_rel = rel[:-4] if rel.lower().endswith(".dem") else rel
        items.append(
            {
                "name": p.name,
                "rel_path": rel,
                "play_target": stem_rel,
                "play_cmd": f'playdemo "{stem_rel}"',
                "full_path": str(p),
                "folder": "replays/" if p.parent.name.lower() == "replays" else "csgo/",
                "size_mb": round(st.st_size / (1024 * 1024), 1),
                "mtime": int(st.st_mtime),
                "mtime_str": datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M"),
                "map_name": _guess_map(p.name),
                "is_link": p.is_symlink(),
            }
        )

    # Assign quick alias d1, d2, ...
    for idx, item in enumerate(items, start=1):
        item["alias"] = f"d{idx}"

    return items


def link_external_demo(cs2_dir: str, source_path: str) -> dict[str, Any]:
    """Create a zero-copy hardlink/symlink (or fallback copy) of an external .dem into game/csgo/."""
    csgo = _csgo_dir(cs2_dir)
    if not csgo:
        raise FileNotFoundError("找不到 CS2 的 game/csgo 目录，请先配置 CS2 路径。")

    src = Path(source_path.strip().strip('"'))
    if not src.exists() or src.suffix.lower() != ".dem":
        raise FileNotFoundError(f"无效的 .dem 文件路径: {source_path}")

    dst = csgo / src.name
    if dst.exists():
        return {"ok": True, "mode": "already_exists", "dest": str(dst), "demos": list_demos(cs2_dir)}

    mode = "hardlink"
    try:
        os.link(src, dst)
    except OSError:
        try:
            os.symlink(src, dst)
            mode = "symlink"
        except OSError:
            shutil.copy2(src, dst)
            mode = "copied"

    return {"ok": True, "mode": mode, "dest": str(dst), "demos": list_demos(cs2_dir)}


def sync_demo_aliases_cfg(cs2_dir: str) -> dict[str, Any]:
    """Generate demos_quick.cfg in game/csgo/cfg so players can type d1/d2/... in CS2 console."""
    csgo = _csgo_dir(cs2_dir)
    if not csgo:
        return {"ok": False, "count": 0}

    demos = list_demos(cs2_dir)
    cfg_dir = csgo / "cfg"
    cfg_dir.mkdir(parents=True, exist_ok=True)

    lines = [
        "// CS2 HLAE Workbench — Demo 快捷跳转别名 (控制台输入 exec demos_quick 后直接输入 d1/d2...)",
        "",
    ]
    for d in demos:
        safe_target = d["play_target"].replace('"', "")
        lines.append(f'alias {d["alias"]} "playdemo {safe_target}"; // {d["name"]} ({d["size_mb"]} MB)')

    lines.append("")
    lines.append('echo "=== 可用 Demo 快捷指令 (输入 d1, d2... 直接播放) ==="')
    for d in demos:
        lines.append(f'echo "  {d["alias"]} -> {d["name"]} ({d["size_mb"]} MB)"')

    out_path = cfg_dir / "demos_quick.cfg"
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"ok": True, "count": len(demos), "path": str(out_path)}


def delete_demos(cs2_dir: str, full_paths: list[str]) -> dict[str, Any]:
    """Safely delete selected .dem files (and companion .dem.info) inside CS2 game/csgo/."""
    csgo = _csgo_dir(cs2_dir)
    if not csgo:
        raise FileNotFoundError("找不到 CS2 的 game/csgo 目录，请先配置 CS2 路径。")

    csgo_resolved = csgo.resolve()
    deleted: list[str] = []
    errors: list[str] = []
    freed_bytes = 0

    for raw in full_paths:
        if not raw:
            continue
        p = Path(raw)
        try:
            rp = p.resolve()
        except OSError as exc:
            errors.append(f"{raw}: {exc}")
            continue

        # Strict security guard: only allow .dem inside game/csgo or game/csgo/replays
        if not str(rp).lower().startswith(str(csgo_resolved).lower()) or rp.suffix.lower() != ".dem":
            errors.append(f"拒绝删除非 CS2 Demo 目录文件: {p.name}")
            continue

        if not rp.exists():
            continue

        try:
            freed_bytes += rp.stat().st_size
            rp.unlink()
            deleted.append(rp.name)
            info_file = Path(str(rp) + ".info")
            if info_file.exists():
                freed_bytes += info_file.stat().st_size
                info_file.unlink()
        except OSError as exc:
            errors.append(f"{rp.name}: {exc}")

    sync_demo_aliases_cfg(cs2_dir)
    return {
        "ok": True,
        "deleted": deleted,
        "deleted_count": len(deleted),
        "freed_mb": round(freed_bytes / (1024 * 1024), 1),
        "errors": errors,
        "demos": list_demos(cs2_dir),
    }
