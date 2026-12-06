"""Offline CS2 .dem skin scanner & rewriter (0-injection, 0-hook, powered by demo-cosmetic-rewriter)."""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from . import demo_manager, skin_catalog
from .config_manager import REPO_ROOT

TOOLS_DIR = REPO_ROOT / "tools" / "demo-cosmetic-rewriter"
REWRITER_EXE = TOOLS_DIR / "demo-cosmetic-rewriter.exe"
SCANNER_EXE = TOOLS_DIR / "demo-skin-scan.exe"


def get_rewriter_status() -> dict[str, Any]:
    return {
        "ready": REWRITER_EXE.exists() and SCANNER_EXE.exists(),
        "rewriter_exe": str(REWRITER_EXE),
        "scanner_exe": str(SCANNER_EXE),
        "rewriter_ok": REWRITER_EXE.exists(),
        "scanner_ok": SCANNER_EXE.exists(),
    }


def _weapon_name_by_def(defindex: int) -> str:
    for w in skin_catalog.WEAPONS:
        if int(w["defindex"]) == int(defindex):
            return str(w["name"])
    # Default CT/T knives
    if defindex == 42:
        return "CT 默认刀"
    if defindex == 59:
        return "T 默认刀"
    if defindex in (5028, 5029):
        return "默认手套"
    return f"武器 #{defindex}"


def _skin_name_map() -> dict[tuple[int, int], dict[str, Any]]:
    cat = skin_catalog.load_catalog()
    mapping: dict[tuple[int, int], dict[str, Any]] = {}
    for s in cat.get("skins", []):
        mapping[(int(s.get("defindex", 0)), int(s.get("paint_index", 0)))] = s
    return mapping


def scan_demo_skins(demo_path: str) -> dict[str, Any]:
    if not SCANNER_EXE.exists():
        raise FileNotFoundError(f"找不到 Demo 皮肤扫描器: {SCANNER_EXE}")
    p = Path(demo_path)
    if not p.exists():
        raise FileNotFoundError(f"找不到 Demo 文件: {demo_path}")

    proc = subprocess.run(
        [str(SCANNER_EXE), "--input", str(p)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"扫描 Demo 失败: {proc.stderr[-600:] or proc.stdout[-600:]}")

    raw = json.loads(proc.stdout)
    skin_map = _skin_name_map()

    items_by_acct: dict[int, list[dict[str, Any]]] = {}
    for it in raw.get("items", []):
        acct = int(it["account_id"])
        def_idx = int(it["definition_index"])
        pk = it.get("paint_kit")
        skin_info = skin_map.get((def_idx, int(pk))) if pk is not None else None
        enriched = {
            **it,
            "weapon_name": _weapon_name_by_def(def_idx),
            "skin_name": skin_info["name"] if skin_info else (f"PaintKit #{pk}" if pk else "原皮 (Vanilla)"),
            "rarity_color": skin_info["rarity_color"] if skin_info else "#64748b",
            "image": skin_info["image"] if skin_info else "",
        }
        items_by_acct.setdefault(acct, []).append(enriched)

    players = []
    for pl in raw.get("players", []):
        acct = int(pl["account_id"])
        p_items = items_by_acct.get(acct, [])
        # Sort gloves -> knives -> weapons
        kind_order = {"glove": 0, "knife": 1, "weapon": 2}
        p_items.sort(key=lambda x: (kind_order.get(x["kind"], 9), x["definition_index"]))
        players.append({**pl, "items": p_items})

    return {
        "ok": True,
        "demo_path": str(p),
        "demo_name": p.name,
        "players": players,
        "knife_variants": raw.get("knife_variants", {}),
    }


def rewrite_demo_skins(
    cs2_dir: str,
    demo_path: str,
    output_filename: str,
    players: list[dict[str, Any]],
    rewrites: list[dict[str, Any]],
) -> dict[str, Any]:
    if not REWRITER_EXE.exists():
        raise FileNotFoundError(f"找不到 Demo 皮肤改写器: {REWRITER_EXE}")

    src = Path(demo_path)
    if not src.exists():
        raise FileNotFoundError(f"找不到源 Demo: {demo_path}")

    if not rewrites:
        raise ValueError("至少需要添加 1 条皮肤改写规则。")

    clean_out = Path(output_filename).name if output_filename.strip() else f"{src.stem}_skinned.dem"
    if not clean_out.lower().endswith(".dem"):
        clean_out += ".dem"

    out_dir = (Path(cs2_dir) / "game" / "csgo") if cs2_dir else src.parent
    out_path = out_dir / clean_out
    if out_path.resolve() == src.resolve():
        out_path = out_dir / f"{src.stem}_skinned.dem"

    # Enforce exact demo-cosmetic-rewriter validation matrix for all 5 entity modes:
    # 1) existing weapon: no materialize, no item_id, no definition_index
    # 2) vanilla weapon (0,0): materialize + synthetic item_id + definition_index + visual_state
    # 3) existing glove: no materialize, no item_id, keep definition_index
    # 4) vanilla glove (0,0): materialize + synthetic item_id + definition_index
    # 5) knife (existing or vanilla): requires definition_index + knife_variant;
    #    vanilla knife also needs materialize + synthetic item_id + visual_state
    normalized_rewrites = []
    for idx, rule in enumerate(rewrites):
        r = json.loads(json.dumps(rule))
        ent = r.get("entity") or {}
        kind = str(ent.get("kind") or "weapon")
        eid = ent.get("item_id") or {}
        eid_high = int(eid.get("high", 0))
        eid_low = int(eid.get("low", 0))
        is_vanilla = eid_high == 0 and eid_low == 0
        rep = r.setdefault("replacement", {})

        if is_vanilla:
            r["missing_fields"] = {"econ": "materialize"}
            rep_id = rep.get("item_id") or {}
            if int(rep_id.get("high", 0)) == 0 and int(rep_id.get("low", 0)) == 0:
                rep["item_id"] = {"high": 12, "low": 3_100_000_000 + idx * 101}
            if not rep.get("definition_index") and ent.get("source_definition_index"):
                rep["definition_index"] = int(ent["source_definition_index"])
            if kind in ("weapon", "knife") and not rep.get("visual_state"):
                rep["visual_state"] = {
                    "mesh_group_mask": "18446744073709551615",
                    "body_group": 0,
                }
            # Materialize does not allow stickers/charm
            rep.pop("stickers", None)
            rep.pop("charm", None)
        else:
            # Existing item -> ExistingOnly mode
            r.pop("missing_fields", None)
            rep.pop("item_id", None)
            if kind == "weapon":
                rep.pop("definition_index", None)
                rep.pop("knife_variant", None)
            elif kind == "glove":
                rep.pop("knife_variant", None)
                rep.pop("stickers", None)
                rep.pop("charm", None)
                rep.pop("visual_state", None)
            elif kind == "knife":
                rep.pop("stickers", None)
                rep.pop("charm", None)

        normalized_rewrites.append(r)

    config_payload = {
        "schema_version": 1,
        "players": players,
        "rewrites": normalized_rewrites,
    }

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(config_payload, tf, ensure_ascii=False, indent=2)
        cfg_file = Path(tf.name)

    try:
        cmd = [
            str(REWRITER_EXE),
            "rewrite",
            "--input",
            str(src),
            "--output",
            str(out_path),
            "--config",
            str(cfg_file),
            "--skip-independent-parser",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
        if proc.returncode != 0:
            raise RuntimeError(
                f"改写 Demo 失败 (code {proc.returncode}):\n{(proc.stderr or proc.stdout)[-1000:]}"
            )
    finally:
        try:
            cfg_file.unlink()
        except OSError:
            pass

    if cs2_dir:
        demo_manager.sync_demo_aliases_cfg(cs2_dir)

    return {
        "ok": True,
        "output_path": str(out_path),
        "output_name": out_path.name,
        "play_target": out_path.stem,
        "size_mb": round(out_path.stat().st_size / (1024 * 1024), 1) if out_path.exists() else 0,
        "log": proc.stdout.strip(),
        "demos": demo_manager.list_demos(cs2_dir) if cs2_dir else [],
    }
