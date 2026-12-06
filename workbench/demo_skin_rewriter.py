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

# Exact Source 2 CS2 knife (defindex -> (weapon_subclass_name, vmdl_path))
CS2_KNIFE_MODELS: dict[int, tuple[str, str]] = {
    42: ("weapon_knife", "weapons/models/knife/knife_default_ct/weapon_knife_default_ct.vmdl"),
    59: ("weapon_knife_t", "weapons/models/knife/knife_default_t/weapon_knife_default_t.vmdl"),
    500: ("weapon_bayonet", "weapons/models/knife/knife_bayonet/weapon_knife_bayonet.vmdl"),
    503: ("weapon_knife_css", "weapons/models/knife/knife_css/weapon_knife_css.vmdl"),
    505: ("weapon_knife_flip", "weapons/models/knife/knife_flip/weapon_knife_flip.vmdl"),
    506: ("weapon_knife_gut", "weapons/models/knife/knife_gut/weapon_knife_gut.vmdl"),
    507: ("weapon_knife_karambit", "weapons/models/knife/knife_karambit/weapon_knife_karambit.vmdl"),
    508: ("weapon_knife_m9_bayonet", "weapons/models/knife/knife_m9/weapon_knife_m9.vmdl"),
    509: ("weapon_knife_tactical", "weapons/models/knife/knife_tactical/weapon_knife_tactical.vmdl"),
    512: ("weapon_knife_falchion", "weapons/models/knife/knife_falchion/weapon_knife_falchion.vmdl"),
    514: ("weapon_knife_survival_bowie", "weapons/models/knife/knife_bowie/weapon_knife_bowie.vmdl"),
    515: ("weapon_knife_butterfly", "weapons/models/knife/knife_butterfly/weapon_knife_butterfly.vmdl"),
    516: ("weapon_knife_push", "weapons/models/knife/knife_push/weapon_knife_push.vmdl"),
    517: ("weapon_knife_cord", "weapons/models/knife/knife_cord/weapon_knife_cord.vmdl"),
    518: ("weapon_knife_canis", "weapons/models/knife/knife_canis/weapon_knife_canis.vmdl"),
    519: ("weapon_knife_ursus", "weapons/models/knife/knife_ursus/weapon_knife_ursus.vmdl"),
    520: ("weapon_knife_gypsy_jackknife", "weapons/models/knife/knife_navaja/weapon_knife_navaja.vmdl"),
    521: ("weapon_knife_outdoor", "weapons/models/knife/knife_outdoor/weapon_knife_outdoor.vmdl"),
    522: ("weapon_knife_stiletto", "weapons/models/knife/knife_stiletto/weapon_knife_stiletto.vmdl"),
    523: ("weapon_knife_widowmaker", "weapons/models/knife/knife_talon/weapon_knife_talon.vmdl"),
    525: ("weapon_knife_skeleton", "weapons/models/knife/knife_skeleton/weapon_knife_skeleton.vmdl"),
    526: ("weapon_knife_kukri", "weapons/models/knife/knife_kukri/weapon_knife_kukri.vmdl"),
}


def _murmur2_32(data: bytes, seed: int = 0x31415926) -> int:
    m = 0x5BD1E995
    h = (seed ^ len(data)) & 0xFFFFFFFF
    i = 0
    while i + 4 <= len(data):
        k = int.from_bytes(data[i : i + 4], "little")
        k = (k * m) & 0xFFFFFFFF
        k ^= k >> 24
        k = (k * m) & 0xFFFFFFFF
        h = (h * m) & 0xFFFFFFFF
        h ^= k
        i += 4
    rem = len(data) - i
    if rem == 3:
        h ^= data[i + 2] << 16
    if rem >= 2:
        h ^= data[i + 1] << 8
    if rem >= 1:
        h ^= data[i]
        h = (h * m) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * m) & 0xFFFFFFFF
    h ^= h >> 15
    return h


def _murmur64b(data: bytes, seed: int = 0xEDABCDEF) -> int:
    m = 0x5BD1E995
    r = 24
    length = len(data)
    h1 = (seed ^ length) & 0xFFFFFFFF
    h2 = 0
    i = 0
    while length >= 8:
        k1 = int.from_bytes(data[i : i + 4], "little")
        k1 = (k1 * m) & 0xFFFFFFFF
        k1 ^= k1 >> r
        k1 = (k1 * m) & 0xFFFFFFFF
        h1 = (h1 * m) & 0xFFFFFFFF
        h1 ^= k1
        i += 4
        length -= 4
        k2 = int.from_bytes(data[i : i + 4], "little")
        k2 = (k2 * m) & 0xFFFFFFFF
        k2 ^= k2 >> r
        k2 = (k2 * m) & 0xFFFFFFFF
        h2 = (h2 * m) & 0xFFFFFFFF
        h2 ^= k2
        i += 4
        length -= 4
    if length >= 4:
        k1 = int.from_bytes(data[i : i + 4], "little")
        k1 = (k1 * m) & 0xFFFFFFFF
        k1 ^= k1 >> r
        k1 = (k1 * m) & 0xFFFFFFFF
        h1 = (h1 * m) & 0xFFFFFFFF
        h1 ^= k1
        i += 4
        length -= 4
    if length == 3:
        h2 ^= data[i + 2] << 16
    if length >= 2:
        h2 ^= data[i + 1] << 8
    if length >= 1:
        h2 ^= data[i]
        h2 = (h2 * m) & 0xFFFFFFFF
    h1 ^= h2 >> 18
    h1 = (h1 * m) & 0xFFFFFFFF
    h2 ^= h1 >> 22
    h2 = (h2 * m) & 0xFFFFFFFF
    h1 ^= h2 >> 17
    h1 = (h1 * m) & 0xFFFFFFFF
    h2 ^= h1 >> 19
    h2 = (h2 * m) & 0xFFFFFFFF
    return ((h1 << 32) | h2) & 0xFFFFFFFFFFFFFFFF


def _build_all_knife_variants() -> dict[str, dict[str, Any]]:
    table: dict[str, dict[str, Any]] = {}
    for def_idx, (weapon_name, vmdl_path) in CS2_KNIFE_MODELS.items():
        table[str(def_idx)] = {
            "subclass_token": _murmur2_32(weapon_name.encode("ascii")),
            "model_resource_handle": str(_murmur64b(vmdl_path.encode("ascii"))),
            "mapping_source": {
                "kind": "versioned",
                "patch_versions": [0],
                "source": "source2_murmur_deterministic",
            },
        }
    return table


BUILTIN_KNIFE_VARIANTS = _build_all_knife_variants()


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

    merged_knives = {
        k: {**dict(v), "observed_in_demo": False}
        for k, v in BUILTIN_KNIFE_VARIANTS.items()
    }
    for k, v in (raw.get("knife_variants") or {}).items():
        merged_knives[str(k)] = {
            "subclass_token": int(v["subclass_token"]),
            "model_resource_handle": str(v["model_resource_handle"]),
            "mapping_source": {"kind": "observed_in_input"},
            "observed_in_demo": True,
        }

    return {
        "ok": True,
        "demo_path": str(p),
        "demo_name": p.name,
        "players": players,
        "knife_variants": merged_knives,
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

        if kind == "knife":
            kdef = str(rep.get("definition_index") or ent.get("source_definition_index") or "")
            if not rep.get("knife_variant") and kdef in BUILTIN_KNIFE_VARIANTS:
                rep["knife_variant"] = dict(BUILTIN_KNIFE_VARIANTS[kdef])

        normalized_rewrites.append(r)

    clean_players = [{k: v for k, v in pl.items() if k != "name_hint"} for pl in players]
    config_payload = {
        "schema_version": 1,
        "players": clean_players,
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
