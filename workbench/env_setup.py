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


def one_click_setup(cfg: dict[str, Any]) -> dict[str, Any]:
    """Auto-detect, install any missing HLAE/FFmpeg/ReShade/Shaders/Blur, backup user CFG, and deploy all."""
    steps: list[str] = []

    # 1. Auto-detect existing paths
    env = config_manager.detect_environment(cfg)
    for key in ("cs2_dir", "hlae_exe", "ffmpeg_exe", "blur_exe"):
        if not cfg["paths"].get(key) and env["detected_paths"].get(key):
            cfg["paths"][key] = env["detected_paths"][key]

    cs2_dir = cfg["paths"].get("cs2_dir", "").strip()
    if not cs2_dir or not (Path(cs2_dir) / "game" / "bin" / "win64" / "cs2.exe").exists():
        raise FileNotFoundError("未找到 CS2 安装目录，请先在「总览与启动」中填写 CS2 路径。")

    win64 = Path(cs2_dir) / "game" / "bin" / "win64"
    record_dir = Path(cfg["paths"].get("record_dir", r"D:\record"))
    record_dir.mkdir(parents=True, exist_ok=True)
    steps.append(f"录制目录就绪: {record_dir}")

    # 2. Ensure HLAE
    hlae_exe = Path(cfg["paths"].get("hlae_exe") or r"D:\HLAE\HLAE.exe")
    if not hlae_exe.exists():
        hlae_dir = hlae_exe.parent
        hlae_dir.mkdir(parents=True, exist_ok=True)
        zbytes = _download("https://github.com/advancedfx/advancedfx/releases/download/v2.193.2/hlae_2_193_2.zip")
        with zipfile.ZipFile(io.BytesIO(zbytes)) as zf:
            zf.extractall(hlae_dir)
        cfg["paths"]["hlae_exe"] = str(hlae_exe)
        steps.append(f"已自动安装 HLAE -> {hlae_exe}")
    else:
        steps.append("HLAE 已就绪")

    # 3. Ensure FFmpeg
    ffmpeg_exe = Path(cfg["paths"].get("ffmpeg_exe") or (hlae_exe.parent / "ffmpeg" / "bin" / "ffmpeg.exe"))
    if not ffmpeg_exe.exists():
        ff_bytes = _download(
            "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip",
            timeout=180,
        )
        with zipfile.ZipFile(io.BytesIO(ff_bytes)) as zf:
            for name in zf.namelist():
                if name.endswith("/bin/ffmpeg.exe") or name.endswith("/bin/ffprobe.exe"):
                    dst = ffmpeg_exe.parent / Path(name).name
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    dst.write_bytes(zf.read(name))
        cfg["paths"]["ffmpeg_exe"] = str(ffmpeg_exe)
        steps.append(f"已自动安装 FFmpeg -> {ffmpeg_exe}")
    else:
        steps.append("FFmpeg 已就绪")

    # 4. Ensure ReShade (re-enable if parked, else install)
    rs_state = set_reshade_active(cs2_dir, True)
    if rs_state == "not_installed":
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
                            (win64 / "dxgi.dll").write_bytes(zf.read(name))
                            steps.append("已自动安装 ReShade (Full Add-on Support)")
                            break
    else:
        steps.append("ReShade 已激活就绪")

    # 5. Ensure ReShade_advancedfx x64 addon & Shaders (SweetFX + qUINT SSR)
    addon_path = win64 / "ReShade_advancedfx.addon"
    if not addon_path.exists():
        zbytes = _download(
            "https://github.com/advancedfx/ReShade_advancedfx/releases/download/v1.4.1/ReShade_advancedfx_1_4_1.zip"
        )
        with zipfile.ZipFile(io.BytesIO(zbytes)) as zf:
            addon_path.write_bytes(zf.read("x64/ReShade_advancedfx.addon"))
        steps.append("已安装 ReShade_advancedfx x64 插件")

    ssr_shader = win64 / "reshade-shaders" / "Shaders" / "qUINT_ssr.fx"
    if not ssr_shader.exists():
        cnt = _install_reshade_shaders(win64)
        steps.append(f"已自动安装 ReShade 着色器包 (SweetFX + qUINT, {cnt} 个文件)")
    else:
        steps.append("ReShade 着色器库 (SweetFX + qUINT SSR) 已就绪")

    # 5.5 Ensure Blur (f0e/blur)
    blur_cli = blur_manager.detect_blur_cli(cfg["paths"].get("blur_exe", ""))
    if not blur_cli:
        blur_cli = _install_blur_silently(config_manager.REPO_ROOT / "tools" / "blur")
        if blur_cli:
            cfg["paths"]["blur_exe"] = blur_cli
            steps.append(f"已自动安装 Blur 动态模糊引擎 -> {blur_cli}")
        else:
            steps.append("Blur 自动安装未完成，请稍后重试")
    else:
        cfg["paths"]["blur_exe"] = blur_cli
        steps.append("Blur 动态模糊引擎已就绪")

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
