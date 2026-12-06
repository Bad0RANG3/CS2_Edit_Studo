"""One-click environment setup, persistent user-CFG backup, and full clean CS2 restore."""

from __future__ import annotations

import io
import json
import re
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

from . import blur_manager, cfg_generator, config_manager, demo_manager, gameinfo_manager, reshade_manager, skin_catalog

BACKUP_ROOT = config_manager.REPO_ROOT / "backups"
USERDATA_BACKUP_DIR = BACKUP_ROOT / "userdata_vcfg"
MANIFEST_FILE = BACKUP_ROOT / "userdata_manifest.json"


def _download(url: str, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 CS2-HLAE-Studio"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def find_steam_userdata_cfgs(cs2_dir: str) -> list[Path]:
    if not cs2_dir:
        return []
    p = Path(cs2_dir)
    steam_root = None
    for parent in p.parents:
        if (parent / "userdata").exists():
            steam_root = parent
            break
    if not steam_root:
        return []
    files: list[Path] = []
    for uid_dir in (steam_root / "userdata").iterdir():
        cfg_dir = uid_dir / "730" / "local" / "cfg"
        if cfg_dir.exists():
            for pattern in ("cs2_user_convars_*.vcfg", "cs2_user_keys_*.vcfg"):
                files.extend(cfg_dir.glob(pattern))
    return files


def ensure_persistent_user_backup(cs2_dir: str, force: bool = False) -> int:
    """Save clean user Steam CS2 vcfg files to backups/userdata_vcfg/ before HLAE touches them."""
    if MANIFEST_FILE.exists() and not force:
        try:
            m = json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))
            if isinstance(m, dict) and m:
                return len(m)
        except Exception:
            pass

    USERDATA_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    files = find_steam_userdata_cfgs(cs2_dir)
    manifest: dict[str, str] = {}
    for idx, f in enumerate(files):
        try:
            uid = f.parents[2].name
            bname = f"{uid}__{f.name}"
            shutil.copy2(f, USERDATA_BACKUP_DIR / bname)
            manifest[bname] = str(f)
        except OSError:
            continue
    if manifest:
        MANIFEST_FILE.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(manifest)


def restore_persistent_user_backup() -> int:
    if not MANIFEST_FILE.exists():
        return 0
    try:
        manifest = json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))
    except Exception:
        return 0
    restored = 0
    for bname, orig_path in manifest.items():
        src = USERDATA_BACKUP_DIR / bname
        dst = Path(orig_path)
        if src.exists() and dst.parent.exists():
            try:
                shutil.copy2(src, dst)
                restored += 1
            except OSError:
                continue
    return restored


def set_reshade_active(cs2_dir: str, active: bool) -> str:
    """Enable (dxgi.dll) or safely park (dxgi.dll.disabled) ReShade so VAC matchmaking stays 100% pure."""
    if not cs2_dir:
        return "no_cs2_dir"
    win64 = Path(cs2_dir) / "game" / "bin" / "win64"
    dll = win64 / "dxgi.dll"
    parked = win64 / "dxgi.dll.disabled"
    if active:
        if not dll.exists() and parked.exists():
            parked.rename(dll)
            return "enabled_from_parked"
        return "already_enabled" if dll.exists() else "not_installed"
    else:
        if dll.exists():
            if parked.exists():
                parked.unlink()
            dll.rename(parked)
            return "parked"
        return "already_parked" if parked.exists() else "not_installed"


def _install_reshade_shaders(win64: Path) -> int:
    """Download and install crosire/reshade-shaders (SweetFX/standard) and martymcmodding/qUINT (SSR/MXAO/DOF)."""
    shaders_dir = win64 / "reshade-shaders" / "Shaders"
    textures_dir = win64 / "reshade-shaders" / "Textures"
    shaders_dir.mkdir(parents=True, exist_ok=True)
    textures_dir.mkdir(parents=True, exist_ok=True)

    repos = [
        "https://github.com/crosire/reshade-shaders/archive/refs/heads/slim.zip",
        "https://github.com/martymcmodding/qUINT/archive/refs/heads/master.zip",
    ]
    installed = 0
    for url in repos:
        try:
            zbytes = _download(url, timeout=120)
            with zipfile.ZipFile(io.BytesIO(zbytes)) as zf:
                for name in zf.namelist():
                    if name.endswith("/"):
                        continue
                    lower = name.lower()
                    if "/shaders/" in lower and lower.endswith((".fx", ".fxh")):
                        dst = shaders_dir / Path(name).name
                        dst.write_bytes(zf.read(name))
                        installed += 1
                    elif "/textures/" in lower:
                        dst = textures_dir / Path(name).name
                        dst.write_bytes(zf.read(name))
        except Exception:
            continue
    return installed


def _install_blur_silently(target_dir: Path) -> str:
    """Download f0e/blur Windows installer and silently install into target_dir (includes VapourSynth/SVP/RIFE)."""
    target_dir.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request("https://github.com/f0e/blur/releases/latest", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        tag = r.geturl().rstrip("/").split("/")[-1]
    installer_url = f"https://github.com/f0e/blur/releases/download/{tag}/blur-Windows-Installer-x64.exe"
    exe_bytes = _download(installer_url, timeout=240)
    with tempfile.NamedTemporaryFile(suffix=".exe", prefix="blur_setup_", delete=False) as tf:
        tf.write(exe_bytes)
        installer_path = Path(tf.name)
    try:
        subprocess.run(
            [
                str(installer_path),
                "/VERYSILENT",
                "/SUPPRESSMSGBOXES",
                "/NORESTART",
                f"/DIR={target_dir}",
            ],
            check=True,
            timeout=300,
        )
    finally:
        try:
            installer_path.unlink(missing_ok=True)
        except Exception:
            pass

    cli = target_dir / "blur-cli.exe"
    if cli.exists():
        return str(cli)
    return blur_manager.detect_blur_cli("")


def _copy_tree_contents(src_dir: Path, dst_dir: Path) -> None:
    dst_dir.mkdir(parents=True, exist_ok=True)
    for item in src_dir.iterdir():
        target = dst_dir / item.name
        if item.is_dir():
            shutil.copytree(item, target, dirs_exist_ok=True)
        else:
            shutil.copy2(item, target)


def one_click_setup(cfg: dict[str, Any]) -> dict[str, Any]:
    """Unified in-project setup: integrate HLAE, FFmpeg, Blur, ReShade & records strictly inside project dir."""
    steps: list[str] = []
    tools_dir = config_manager.TOOLS_DIR
    tools_dir.mkdir(parents=True, exist_ok=True)

    # 1. Auto-detect CS2 path
    env = config_manager.detect_environment(cfg)
    if not cfg["paths"].get("cs2_dir") and env["detected_paths"].get("cs2_dir"):
        cfg["paths"]["cs2_dir"] = env["detected_paths"]["cs2_dir"]

    cs2_dir = cfg["paths"].get("cs2_dir", "").strip()
    if not cs2_dir or not (Path(cs2_dir) / "game" / "bin" / "win64" / "cs2.exe").exists():
        raise FileNotFoundError("未找到 CS2 安装目录，请先在「总览与启动」中填写 CS2 路径。")

    win64 = Path(cs2_dir) / "game" / "bin" / "win64"

    # Unify record_dir inside project if still pointing to legacy default or empty
    rec_raw = str(cfg["paths"].get("record_dir", "")).strip()
    if not rec_raw or rec_raw.lower() == r"d:\record":
        rec_raw = str(config_manager.REPO_ROOT / "records")
        cfg["paths"]["record_dir"] = rec_raw
    record_dir = Path(rec_raw)
    record_dir.mkdir(parents=True, exist_ok=True)
    steps.append(f"录制目录已统一至项目内: {record_dir}")

    # 2. Integrate HLAE strictly inside tools/hlae/
    hlae_dir = tools_dir / "hlae"
    hlae_exe = hlae_dir / "HLAE.exe"
    if not hlae_exe.exists():
        existing_hlae = None
        for cand in [Path(cfg["paths"].get("hlae_exe") or ""), *config_manager._find_hlae_candidates()]:
            if cand and str(cand) and cand.exists() and cand.resolve() != hlae_exe.resolve():
                existing_hlae = cand
                break
        if existing_hlae:
            hlae_dir.mkdir(parents=True, exist_ok=True)
            for item in existing_hlae.parent.iterdir():
                if item.name.lower() == "ffmpeg":
                    continue
                target = hlae_dir / item.name
                if item.is_dir():
                    shutil.copytree(item, target, dirs_exist_ok=True)
                else:
                    shutil.copy2(item, target)
            steps.append(f"已归集本机 HLAE 至项目目录: {hlae_exe}")
        else:
            hlae_dir.mkdir(parents=True, exist_ok=True)
            zbytes = _download("https://github.com/advancedfx/advancedfx/releases/download/v2.193.2/hlae_2_193_2.zip")
            with zipfile.ZipFile(io.BytesIO(zbytes)) as zf:
                zf.extractall(hlae_dir)
            steps.append(f"已自动下载并集成 HLAE -> {hlae_exe}")
    else:
        steps.append(f"HLAE 已集成在项目内: {hlae_exe}")
    cfg["paths"]["hlae_exe"] = str(hlae_exe)

    # 3. Integrate FFmpeg strictly inside tools/hlae/ffmpeg/bin/ (required by HLAE mirv_streams!)
    ffmpeg_bin = hlae_dir / "ffmpeg" / "bin"
    ffmpeg_exe = ffmpeg_bin / "ffmpeg.exe"
    if not ffmpeg_exe.exists():
        existing_ff = None
        for cand in [Path(cfg["paths"].get("ffmpeg_exe") or ""), *config_manager._find_ffmpeg_candidates()]:
            if cand and str(cand) and cand.exists() and cand.resolve() != ffmpeg_exe.resolve():
                existing_ff = cand
                break
        if existing_ff:
            ffmpeg_bin.mkdir(parents=True, exist_ok=True)
            shutil.copy2(existing_ff, ffmpeg_exe)
            ffprobe = existing_ff.with_name("ffprobe.exe")
            if ffprobe.exists():
                shutil.copy2(ffprobe, ffmpeg_bin / "ffprobe.exe")
            steps.append(f"已归集本机 FFmpeg 至项目目录: {ffmpeg_exe}")
        else:
            ff_bytes = _download(
                "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip",
                timeout=180,
            )
            ffmpeg_bin.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(io.BytesIO(ff_bytes)) as zf:
                for name in zf.namelist():
                    if name.endswith("/bin/ffmpeg.exe") or name.endswith("/bin/ffprobe.exe"):
                        (ffmpeg_bin / Path(name).name).write_bytes(zf.read(name))
            steps.append(f"已自动下载并集成 FFmpeg -> {ffmpeg_exe}")
    else:
        steps.append(f"FFmpeg 已集成在项目内: {ffmpeg_exe}")
    cfg["paths"]["ffmpeg_exe"] = str(ffmpeg_exe)

    # 4. Ensure ReShade + Addon + Shaders (cached in tools/reshade/ & synced to CS2 win64)
    rs_cache = tools_dir / "reshade"
    rs_cache.mkdir(parents=True, exist_ok=True)
    rs_state = set_reshade_active(cs2_dir, True)
    if rs_state == "not_installed":
        cached_dll = rs_cache / "dxgi.dll"
        if cached_dll.exists():
            shutil.copy2(cached_dll, win64 / "dxgi.dll")
            steps.append("已从项目内 tools/reshade 部署 ReShade")
        else:
            html = _download("https://reshade.me/").decode("utf-8", errors="ignore")
            m = re.search(r'href="([^"]*ReShade_Setup_[^"]*_Addon\.exe)"', html, re.IGNORECASE)
            if m:
                rs_url = m.group(1)
                if rs_url.startswith("/"):
                    rs_url = "https://reshade.me" + rs_url
                exe_bytes = _download(rs_url)
                idx = exe_bytes.find(b"PK\x03\x04")
                if idx != -1:
                    with zipfile.ZipFile(io.BytesIO(exe_bytes[idx:])) as zf:
                        for name in zf.namelist():
                            if name.lower().endswith("reshade64.dll"):
                                dll_bytes = zf.read(name)
                                cached_dll.write_bytes(dll_bytes)
                                (win64 / "dxgi.dll").write_bytes(dll_bytes)
                                steps.append("已自动下载并集成 ReShade (Full Add-on Support)")
                                break
    else:
        if (win64 / "dxgi.dll").exists() and not (rs_cache / "dxgi.dll").exists():
            shutil.copy2(win64 / "dxgi.dll", rs_cache / "dxgi.dll")
        steps.append("ReShade 已激活就绪")

    # 5. Ensure ReShade_advancedfx x64 addon & Shaders (SweetFX + qUINT SSR)
    addon_path = win64 / "ReShade_advancedfx.addon"
    cached_addon = rs_cache / "ReShade_advancedfx.addon"
    if not addon_path.exists():
        if cached_addon.exists():
            shutil.copy2(cached_addon, addon_path)
        else:
            zbytes = _download(
                "https://github.com/advancedfx/ReShade_advancedfx/releases/download/v1.4.1/ReShade_advancedfx_1_4_1.zip"
            )
            with zipfile.ZipFile(io.BytesIO(zbytes)) as zf:
                addon_bytes = zf.read("x64/ReShade_advancedfx.addon")
                cached_addon.write_bytes(addon_bytes)
                addon_path.write_bytes(addon_bytes)
        steps.append("已集成 ReShade_advancedfx x64 插件")
    elif not cached_addon.exists():
        shutil.copy2(addon_path, cached_addon)

    ssr_shader = win64 / "reshade-shaders" / "Shaders" / "qUINT_ssr.fx"
    if not ssr_shader.exists():
        cnt = _install_reshade_shaders(win64)
        steps.append(f"已自动安装 ReShade 着色器包 (SweetFX + qUINT, {cnt} 个文件)")
    else:
        steps.append("ReShade 着色器库 (SweetFX + qUINT SSR) 已就绪")

    # 5.5 Integrate Blur (f0e/blur) strictly inside tools/blur/
    blur_dir = tools_dir / "blur"
    blur_cli_local = blur_dir / "blur-cli.exe"
    if not blur_cli_local.exists():
        existing_blur = blur_manager.detect_blur_cli(cfg["paths"].get("blur_exe", ""))
        if existing_blur and Path(existing_blur).exists() and Path(existing_blur).resolve() != blur_cli_local.resolve():
            blur_dir.mkdir(parents=True, exist_ok=True)
            src_root = Path(existing_blur).parent
            shutil.copy2(existing_blur, blur_cli_local)
            if (src_root / "lib").exists():
                shutil.copytree(src_root / "lib", blur_dir / "lib", dirs_exist_ok=True)
            steps.append(f"已归集本机 Blur 引擎至项目目录: {blur_cli_local}")
        else:
            installed_cli = _install_blur_silently(blur_dir)
            if installed_cli:
                steps.append(f"已自动下载并集成 Blur 动态模糊引擎 -> {installed_cli}")
            else:
                steps.append("Blur 自动安装未完成，请稍后重试")
    else:
        steps.append(f"Blur 动态模糊引擎已集成在项目内: {blur_cli_local}")
    if blur_cli_local.exists():
        cfg["paths"]["blur_exe"] = str(blur_cli_local)

    # 6. Backup user's clean CS2 convars/keys persistently
    backed_up = ensure_persistent_user_backup(cs2_dir, force=False)
    steps.append(f"已保护个人 CS2 设置备份 ({backed_up} 个文件)")

    # 7. Sync full 2226+ skin catalog if not cached
    if not skin_catalog.CACHE_FILE.exists():
        try:
            sres = skin_catalog.sync_online_catalog()
            steps.append(f"已同步官方全量皮肤库 ({sres['count']} 款)")
        except Exception:
            steps.append("跳过在线皮肤库同步（将使用内置精选库）")

    # 8. Deploy CFG + VPKs (pov.vpk + hide_spec_hints.vpk) + ReShade preset + Demo aliases
    vpks = list(cfg["skins"].get("enabled_vpks", ["pov.vpk"]))
    for builtin_vpk in ("pov.vpk", "hide_spec_hints.vpk"):
        if builtin_vpk not in vpks and (
            (config_manager.REPO_ROOT / builtin_vpk).exists()
            or (config_manager.PRESETS_SKINS_DIR / builtin_vpk).exists()
        ):
            vpks.append(builtin_vpk)
    cfg["skins"]["enabled_vpks"] = vpks
    cfg = config_manager.save_config(cfg)

    cfg_generator.sync_cfgs(cfg, deploy_to_cs2=True)
    gameinfo_manager.apply_vpks_to_cs2(cs2_dir, vpks)
    active_rs = cfg["reshade"].get("active_preset", "00_Bad0RANG3_CS2_SSR.ini")
    reshade_manager.apply_preset_to_cs2(cs2_dir, active_rs, cfg["reshade"].get("gpu_vendor", "nvidia"))
    demo_manager.sync_demo_aliases_cfg(cs2_dir)
    steps.append(f"已同步 CFG、ReShade ({active_rs}) 与 VPK ({', '.join(vpks)})")

    return {
        "ok": True,
        "steps": steps,
        "config": cfg,
        "env": config_manager.detect_environment(cfg),
    }


def restore_clean_cs2(cfg: dict[str, Any]) -> dict[str, Any]:
    """One-click restore CS2 to 100% pure vanilla state for VAC matchmaking."""
    cs2_dir = cfg.get("paths", {}).get("cs2_dir", "").strip()
    actions: list[str] = []

    if cs2_dir:
        try:
            gi_res = gameinfo_manager.restore_gameinfo(cs2_dir)
            actions.append(f"gameinfo.gi 已还原纯净 ({gi_res['mode']})")
        except Exception as e:
            actions.append(f"gameinfo.gi 跳过: {e}")

        rs_state = set_reshade_active(cs2_dir, False)
        if rs_state in ("parked", "already_parked"):
            actions.append("ReShade 已安全停用 (dxgi.dll → dxgi.dll.disabled)")

    restored_cfgs = restore_persistent_user_backup()
    actions.append(f"已还原个人 CS2 键位/雷达设置 ({restored_cfgs} 个文件)")

    return {
        "ok": True,
        "actions": actions,
        "restored_cfgs": restored_cfgs,
        "env": config_manager.detect_environment(cfg),
    }
