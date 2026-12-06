"""Build HLAE launch arguments, auto-sync CFG/VPK, and auto-restore CS2 config on exit."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from . import cfg_generator, env_setup, gameinfo_manager

# Live session guard status exposed via /api/state
SESSION_STATE: dict[str, Any] = {
    "watching": False,
    "cs2_running": False,
    "last_restored_at": "",
    "restored_count": 0,
}

_WATCH_LOCK = threading.Lock()


def _is_cs2_running() -> bool:
    if os.name != "nt":
        return False
    try:
        out = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq cs2.exe", "/NH"],
            text=True,
            encoding="utf-8",
            errors="ignore",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return "cs2.exe" in out.lower()
    except Exception:
        return False


def _find_steam_userdata_cfgs(cs2_dir: str) -> list[Path]:
    """Locate Steam/userdata/*/730/local/cfg/cs2_user_*.vcfg files for snapshot & restore."""
    if not cs2_dir:
        return []
    p = Path(cs2_dir)
    # Walk up from .../steamapps/common/Counter-Strike Global Offensive -> Steam root
    steam_root = None
    for parent in p.parents:
        if (parent / "userdata").exists():
            steam_root = parent
            break
    if not steam_root:
        return []

    files: list[Path] = []
    userdata = steam_root / "userdata"
    for uid_dir in userdata.iterdir():
        cfg_dir = uid_dir / "730" / "local" / "cfg"
        if cfg_dir.exists():
            for pattern in ("cs2_user_convars_*.vcfg", "cs2_user_keys_*.vcfg"):
                files.extend(cfg_dir.glob(pattern))
    return files


def _snapshot_user_cfgs(cs2_dir: str) -> dict[Path, bytes]:
    snap: dict[Path, bytes] = {}
    for f in _find_steam_userdata_cfgs(cs2_dir):
        try:
            snap[f] = f.read_bytes()
        except OSError:
            continue
    return snap


def _restore_user_cfgs(snapshot: dict[Path, bytes]) -> int:
    restored = 0
    for f, content in snapshot.items():
        try:
            f.write_bytes(content)
            restored += 1
        except OSError:
            continue
    return restored


def _start_exit_watcher(cs2_dir: str, user_cfg_snapshot: dict[Path, bytes]) -> None:
    def _watch() -> None:
        with _WATCH_LOCK:
            SESSION_STATE["watching"] = True
            SESSION_STATE["cs2_running"] = False

        # 1. Wait up to 45s for cs2.exe to appear
        appeared = False
        for _ in range(45):
            if _is_cs2_running():
                appeared = True
                SESSION_STATE["cs2_running"] = True
                break
            time.sleep(1)

        # 2. Wait while cs2.exe is running
        if appeared:
            while _is_cs2_running():
                time.sleep(2.5)
            # Wait 2s for CS2 to finish flushing its vcfg files on shutdown
            time.sleep(2.0)

        # 3. Restore clean user convars/keys + clean gameinfo.gi + safely park ReShade
        restored = _restore_user_cfgs(user_cfg_snapshot)
        if cs2_dir:
            try:
                gameinfo_manager.restore_gameinfo(cs2_dir)
                restored += 1
            except Exception:
                pass
            try:
                env_setup.set_reshade_active(cs2_dir, False)
            except Exception:
                pass

        SESSION_STATE["watching"] = False
        SESSION_STATE["cs2_running"] = False
        SESSION_STATE["restored_count"] = restored
        SESSION_STATE["last_restored_at"] = datetime.now().strftime("%H:%M:%S")

    threading.Thread(target=_watch, daemon=True).start()


def build_launch_command(cfg: dict[str, Any], demo_target: str = "", auto_exec_cfgs: bool = True) -> dict[str, Any]:
    paths = cfg.get("paths", {})
    l = cfg.get("launcher", {})

    hlae_exe = paths.get("hlae_exe", "").strip()
    cs2_dir = paths.get("cs2_dir", "").strip()
    cs2_exe = str(Path(cs2_dir) / "game" / "bin" / "win64" / "cs2.exe") if cs2_dir else ""
    afx_dll = str(Path(hlae_exe).parent / "x64" / "AfxHookSource2.dll") if hlae_exe else ""

    game_args: list[str] = ["-steam"]
    if l.get("insecure", True):
        game_args.append("-insecure")
    if l.get("sv_lan", True):
        game_args.extend(["+sv_lan", "1"])
    if l.get("console", True):
        game_args.append("-console")
    if l.get("novid", True):
        game_args.append("-novid")

    width = int(l.get("width", 1920))
    height = int(l.get("height", 1080))
    if width > 0 and height > 0:
        game_args.extend(["-width", str(width), "-height", str(height)])

    if l.get("windowed", True):
        game_args.append("-windowed")
    if l.get("noborder", False):
        game_args.append("-noborder")

    extra = str(l.get("extra_args", "")).strip()
    if extra:
        game_args.extend(shlex.split(extra, posix=False))

    if auto_exec_cfgs:
        game_args.extend(["+exec", "hlae", "+exec", "ffmpeg"])

    if demo_target.strip():
        clean_demo = demo_target.strip().strip('"')
        game_args.extend(["+playdemo", clean_demo])

    cmd_line_str = " ".join(game_args)

    # HLAE customLoader CLI args
    hlae_args: list[str] = [
        hlae_exe or "HLAE.exe",
        "-customLoader",
        "-noGui",
        "-autoStart",
        "-hookDllPath",
        afx_dll or "AfxHookSource2.dll",
    ]

    # Support additional custom skin changer DLLs via repeated -hookDllPath
    custom_dlls = [d.strip() for d in l.get("custom_dlls", []) if isinstance(d, str) and d.strip()]
    for dll in custom_dlls:
        hlae_args.extend(["-hookDllPath", dll])

    hlae_args.extend(
        [
            "-programPath",
            cs2_exe or "cs2.exe",
            "-cmdLine",
            cmd_line_str,
        ]
    )

    display_cmd = subprocess.list2cmdline(hlae_args)
    return {
        "hlae_exe": hlae_exe,
        "cs2_exe": cs2_exe,
        "afx_dll": afx_dll,
        "custom_dlls": custom_dlls,
        "game_args": cmd_line_str,
        "argv": hlae_args,
        "display_cmd": display_cmd,
    }


def launch_cs2_via_hlae(cfg: dict[str, Any], demo_target: str = "", auto_exec_cfgs: bool = True) -> dict[str, Any]:
    plan = build_launch_command(cfg, demo_target=demo_target, auto_exec_cfgs=auto_exec_cfgs)

    if not plan["hlae_exe"] or not Path(plan["hlae_exe"]).exists():
        raise FileNotFoundError("找不到 HLAE.exe，请先在「总览与路径」中配置 HLAE 路径。")
    if not plan["cs2_exe"] or not Path(plan["cs2_exe"]).exists():
        raise FileNotFoundError("找不到 cs2.exe，请先在「总览与路径」中配置 CS2 安装目录。")
    if not plan["afx_dll"] or not Path(plan["afx_dll"]).exists():
        raise FileNotFoundError(f"找不到 AfxHookSource2.dll: {plan['afx_dll']}")

    missing_dlls = [d for d in plan["custom_dlls"] if not Path(d).exists()]
    if missing_dlls:
        raise FileNotFoundError(f"找不到指定的自定义 DLL: {', '.join(missing_dlls)}")

    cs2_dir = cfg.get("paths", {}).get("cs2_dir", "").strip()

    # 1. Auto-sync latest hlae.cfg & ffmpeg.cfg to CS2 before launching
    cfg_generator.sync_cfgs(cfg, deploy_to_cs2=True)

    # 2. Snapshot user's clean Steam userdata convars & binds BEFORE CS2 runs (memory + persistent)
    user_snapshot = _snapshot_user_cfgs(cs2_dir)
    if cs2_dir:
        env_setup.ensure_persistent_user_backup(cs2_dir, force=False)
        env_setup.set_reshade_active(cs2_dir, True)

    # 3. Ensure enabled VPKs are mounted in gameinfo.gi (creates backup automatically)
    if cs2_dir:
        enabled_vpks = cfg.get("skins", {}).get("enabled_vpks", [])
        if enabled_vpks:
            try:
                gameinfo_manager.apply_vpks_to_cs2(cs2_dir, enabled_vpks)
            except Exception:
                pass

    # Ensure record directory exists
    record_dir = cfg.get("paths", {}).get("record_dir", "")
    if record_dir:
        try:
            Path(record_dir).mkdir(parents=True, exist_ok=True)
        except OSError:
            pass

    # Ensure visible normal window even if server was started from a hidden console/daemon
    si = None
    creation_flags = 0
    if os.name == "nt":
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 1  # SW_SHOWNORMAL
        creation_flags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)

    proc = subprocess.Popen(
        plan["argv"],
        cwd=str(Path(plan["hlae_exe"]).parent),
        startupinfo=si,
        creationflags=creation_flags,
    )

    # 4. Start background watcher to auto-restore user CFG + clean gameinfo.gi when CS2 exits
    if not SESSION_STATE.get("watching"):
        _start_exit_watcher(cs2_dir, user_snapshot)

    companion_started = False
    l = cfg.get("launcher", {})
    companion_exe = str(l.get("companion_exe", "")).strip()
    if l.get("auto_launch_companion", False) and companion_exe and Path(companion_exe).exists():
        delay = max(0, int(l.get("companion_delay_sec", 3)))
        c_args = str(l.get("companion_args", "")).strip()

        def _delayed_companion() -> None:
            if delay > 0:
                time.sleep(delay)
            launch_companion_tool(companion_exe, c_args)

        threading.Thread(target=_delayed_companion, daemon=True).start()
        companion_started = True

    return {
        "ok": True,
        "pid": proc.pid,
        "display_cmd": plan["display_cmd"],
        "companion_scheduled": companion_started,
        "snapshot_files": len(user_snapshot),
        "auto_restore_armed": True,
    }


def launch_companion_tool(exe_path: str, args_str: str = "") -> dict[str, Any]:
    p = Path(exe_path.strip())
    if not p.exists():
        raise FileNotFoundError(f"找不到外部换肤/辅助工具: {exe_path}")
    argv = [str(p)]
    if args_str.strip():
        argv.extend(shlex.split(args_str.strip(), posix=False))
    proc = subprocess.Popen(
        argv,
        cwd=str(p.parent),
        creationflags=getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
    )
    return {"ok": True, "pid": proc.pid, "exe": str(p)}


def open_folder_in_explorer(folder_path: str) -> dict[str, Any]:
    p = Path(folder_path)
    if not p.exists():
        raise FileNotFoundError(f"目录不存在: {folder_path}")
    target = p if p.is_dir() else p.parent
    if os.name == "nt":
        os.startfile(str(target))  # type: ignore[attr-defined]
    return {"ok": True, "path": str(target)}
