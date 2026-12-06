"""Lightweight zero-dependency HTTP server for the CS2 HLAE Moviemaking Workbench."""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import threading
import traceback
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from . import (
    blur_manager,
    cfg_generator,
    config_manager,
    demo_manager,
    demo_skin_rewriter,
    env_setup,
    gameinfo_manager,
    launcher,
    merger,
    reshade_manager,
    skin_catalog,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"


class WorkbenchHandler(BaseHTTPRequestHandler):
    server_version = "CS2HLAEWorkbench/2.0"

    def log_message(self, format: str, *args: Any) -> None:
        # Keep terminal clean
        return

    def _send_json(self, payload: Any, status: int = 200) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def _serve_static(self, rel_path: str) -> None:
        clean = rel_path.lstrip("/") or "index.html"
        target = (STATIC_DIR / clean).resolve()
        if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.exists() or not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
            return
        ctype, _ = mimetypes.guess_type(str(target))
        if not ctype:
            ctype = "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        try:
            if path == "/api/state":
                cfg = config_manager.load_config()
                env = config_manager.detect_environment(cfg)
                cs2_dir = cfg.get("paths", {}).get("cs2_dir", "")
                self._send_json(
                    {
                        "config": cfg,
                        "env": env,
                        "vpks": gameinfo_manager.list_available_vpks(cs2_dir),
                        "gameinfo": gameinfo_manager.parse_mounted_vpks(cs2_dir),
                        "demos": demo_manager.list_demos(cs2_dir),
                        "rewriter_status": demo_skin_rewriter.get_rewriter_status(),
                        "blur_status": blur_manager.get_blur_status(cfg),
                        "session_state": launcher.SESSION_STATE,
                        "reshade_presets": reshade_manager.list_presets(),
                        "depth_profiles": reshade_manager.DEPTH_PROFILES,
                        "launch_plan": launcher.build_launch_command(cfg),
                        "hlae_preview": cfg_generator.generate_hlae_cfg(cfg),
                    }
                )
                return

            if path == "/api/demos":
                cfg = config_manager.load_config()
                self._send_json({"ok": True, "demos": demo_manager.list_demos(cfg["paths"].get("cs2_dir", ""))})
                return

            if path == "/api/demos/launch":
                cfg = config_manager.load_config()
                demo_target = qs.get("demo", [""])[0]
                auto_exec = qs.get("exec", ["1"])[0] != "0"
                res = launcher.launch_cs2_via_hlae(cfg, demo_target=demo_target, auto_exec_cfgs=auto_exec)
                self._send_json(res)
                return

            if path == "/api/merger/scan":
                cfg = config_manager.load_config()
                rec_dir = qs.get("dir", [cfg["paths"].get("record_dir", str(config_manager.REPO_ROOT / "records"))])[0]
                self._send_json({"ok": True, "dir": rec_dir, "takes": merger.scan_takes(rec_dir)})
                return

            if path == "/api/reshade/presets":
                self._send_json({"ok": True, "presets": reshade_manager.list_presets()})
                return

            if path == "/api/skins/catalog":
                self._send_json({"ok": True, **skin_catalog.load_catalog()})
                return

            if path == "/api/skins/vpks":
                cfg = config_manager.load_config()
                cs2_dir = cfg["paths"].get("cs2_dir", "")
                self._send_json(
                    {
                        "ok": True,
                        "vpks": gameinfo_manager.list_available_vpks(cs2_dir),
                        "gameinfo": gameinfo_manager.parse_mounted_vpks(cs2_dir),
                    }
                )
                return

            if path.startswith("/api/"):
                self._send_json({"ok": False, "error": f"Unknown API endpoint: {path}"}, status=404)
                return

            self._serve_static(path)
        except Exception as exc:
            self._send_json({"ok": False, "error": str(exc), "trace": traceback.format_exc()}, status=500)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()

            if path == "/api/config/save":
                saved = config_manager.save_config(body)
                env = config_manager.detect_environment(saved)
                self._send_json(
                    {
                        "ok": True,
                        "config": saved,
                        "env": env,
                        "launch_plan": launcher.build_launch_command(saved),
                        "hlae_preview": cfg_generator.generate_hlae_cfg(saved),
                    }
                )
                return

            if path == "/api/config/autodetect":
                cfg = config_manager.load_config()
                env = config_manager.detect_environment(cfg)
                for key in ("cs2_dir", "hlae_exe", "ffmpeg_exe", "blur_exe"):
                    if env["detected_paths"].get(key):
                        cfg["paths"][key] = env["detected_paths"][key]
                saved = config_manager.save_config(cfg)
                self._send_json(
                    {
                        "ok": True,
                        "config": saved,
                        "env": config_manager.detect_environment(saved),
                        "launch_plan": launcher.build_launch_command(saved),
                    }
                )
                return

            if path == "/api/env/one_click_setup":
                cfg = config_manager.save_config(body) if body else config_manager.load_config()
                res = env_setup.one_click_setup(cfg)
                self._send_json(res)
                return

            if path == "/api/env/restore_all":
                cfg = config_manager.load_config()
                res = env_setup.restore_clean_cs2(cfg)
                self._send_json(res)
                return

            if path == "/api/deploy/all":
                cfg = config_manager.save_config(body) if body else config_manager.load_config()
                cs2_dir = cfg["paths"].get("cs2_dir", "")
                results: dict[str, Any] = {}
                results["cfg"] = cfg_generator.sync_cfgs(cfg, deploy_to_cs2=True)
                if cs2_dir:
                    results["vpk"] = gameinfo_manager.apply_vpks_to_cs2(
                        cs2_dir, cfg.get("skins", {}).get("enabled_vpks", [])
                    )
                    if cfg.get("reshade", {}).get("auto_sync_on_deploy", True):
                        active_rs = cfg["reshade"].get("active_preset", "")
                        if active_rs:
                            results["reshade"] = reshade_manager.apply_preset_to_cs2(
                                cs2_dir, active_rs, cfg["reshade"].get("gpu_vendor", "nvidia")
                            )
                results["skins_loadout"] = skin_catalog.export_loadout(
                    cfg.get("skins", {}).get("loadout", {}),
                    cfg.get("skins", {}).get("export_path", ""),
                    cs2_dir,
                )
                if cs2_dir:
                    results["demos_cfg"] = demo_manager.sync_demo_aliases_cfg(cs2_dir)
                self._send_json({"ok": True, "results": results})
                return

            if path == "/api/cfg/sync":
                cfg = config_manager.save_config(body) if body else config_manager.load_config()
                res = cfg_generator.sync_cfgs(cfg, deploy_to_cs2=True)
                self._send_json(res)
                return

            if path == "/api/skins/catalog/sync":
                sync_res = skin_catalog.sync_online_catalog()
                self._send_json({**sync_res, **skin_catalog.load_catalog()})
                return

            if path == "/api/skins/loadout/export":
                cfg = config_manager.load_config()
                if "loadout" in body:
                    cfg["skins"]["loadout"] = body["loadout"]
                if "export_path" in body:
                    cfg["skins"]["export_path"] = body["export_path"]
                config_manager.save_config(cfg)
                res = skin_catalog.export_loadout(
                    cfg["skins"].get("loadout", {}),
                    cfg["skins"].get("export_path", ""),
                    cfg["paths"].get("cs2_dir", ""),
                )
                self._send_json(res)
                return

            if path == "/api/skins/apply":
                cfg = config_manager.load_config()
                if "enabled_vpks" in body:
                    cfg["skins"]["enabled_vpks"] = body["enabled_vpks"]
                    config_manager.save_config(cfg)
                cs2_dir = cfg["paths"].get("cs2_dir", "")
                res = gameinfo_manager.apply_vpks_to_cs2(cs2_dir, cfg["skins"]["enabled_vpks"])
                self._send_json(res)
                return

            if path == "/api/skins/restore":
                cfg = config_manager.load_config()
                cs2_dir = cfg["paths"].get("cs2_dir", "")
                res = gameinfo_manager.restore_gameinfo(cs2_dir)
                self._send_json(res)
                return

            if path == "/api/skins/upload":
                filename = Path(str(body.get("filename", ""))).name
                b64 = str(body.get("content_base64", ""))
                if not filename.lower().endswith(".vpk"):
                    raise ValueError("仅支持上传 .vpk 文件。")
                data = base64.b64decode(b64)
                config_manager.PRESETS_SKINS_DIR.mkdir(parents=True, exist_ok=True)
                dest = config_manager.PRESETS_SKINS_DIR / filename
                dest.write_bytes(data)
                cfg = config_manager.load_config()
                self._send_json(
                    {
                        "ok": True,
                        "filename": filename,
                        "vpks": gameinfo_manager.list_available_vpks(cfg["paths"].get("cs2_dir", "")),
                    }
                )
                return

            if path == "/api/reshade/save":
                filename = str(body.get("filename", "")).strip()
                if not filename:
                    raise ValueError("预设文件名不能为空。")
                saved = reshade_manager.save_preset(filename, body)
                self._send_json({"ok": True, "preset": saved, "presets": reshade_manager.list_presets()})
                return

            if path == "/api/reshade/delete":
                filename = str(body.get("filename", "")).strip()
                deleted = reshade_manager.delete_preset(filename)
                self._send_json({"ok": deleted, "presets": reshade_manager.list_presets()})
                return

            if path == "/api/reshade/apply":
                cfg = config_manager.load_config()
                filename = str(body.get("filename") or cfg["reshade"].get("active_preset", ""))
                gpu_vendor = str(body.get("gpu_vendor") or cfg["reshade"].get("gpu_vendor", "nvidia"))
                cfg["reshade"]["active_preset"] = filename
                cfg["reshade"]["gpu_vendor"] = gpu_vendor
                config_manager.save_config(cfg)
                res = reshade_manager.apply_preset_to_cs2(cfg["paths"].get("cs2_dir", ""), filename, gpu_vendor)
                self._send_json(res)
                return

            if path == "/api/demos/skins/scan":
                demo_path = str(body.get("demo_path", "")).strip()
                res = demo_skin_rewriter.scan_demo_skins(demo_path)
                self._send_json(res)
                return

            if path == "/api/demos/skins/rewrite":
                cfg = config_manager.load_config()
                res = demo_skin_rewriter.rewrite_demo_skins(
                    cs2_dir=cfg["paths"].get("cs2_dir", ""),
                    demo_path=str(body.get("demo_path", "")).strip(),
                    output_filename=str(body.get("output_filename", "")).strip(),
                    players=body.get("players", []),
                    rewrites=body.get("rewrites", []),
                )
                self._send_json(res)
                return

            if path == "/api/demos/link":
                cfg = config_manager.load_config()
                res = demo_manager.link_external_demo(cfg["paths"].get("cs2_dir", ""), str(body.get("source_path", "")))
                demo_manager.sync_demo_aliases_cfg(cfg["paths"].get("cs2_dir", ""))
                self._send_json(res)
                return

            if path == "/api/demos/delete":
                cfg = config_manager.load_config()
                cs2_dir = cfg["paths"].get("cs2_dir", "")
                paths_to_delete = body.get("paths", [])
                if not isinstance(paths_to_delete, list) or not paths_to_delete:
                    raise ValueError("请选择至少一个要删除的 Demo")
                res = demo_manager.delete_demos(cs2_dir, [str(x) for x in paths_to_delete])
                self._send_json(res)
                return

            if path == "/api/demos/launch":
                cfg = config_manager.load_config()
                demo_target = str(body.get("demo", "")).strip()
                auto_exec = bool(body.get("auto_exec", True))
                res = launcher.launch_cs2_via_hlae(cfg, demo_target=demo_target, auto_exec_cfgs=auto_exec)
                self._send_json(res)
                return

            if path == "/api/launch/cs2":
                cfg = config_manager.save_config(body) if body else config_manager.load_config()
                res = launcher.launch_cs2_via_hlae(cfg)
                self._send_json(res)
                return

            if path == "/api/launch/companion":
                exe_path = str(body.get("exe_path", "")).strip()
                args_str = str(body.get("args", "")).strip()
                res = launcher.launch_companion_tool(exe_path, args_str)
                self._send_json(res)
                return

            if path == "/api/open_folder":
                folder = str(body.get("path", "")).strip()
                res = launcher.open_folder_in_explorer(folder)
                self._send_json(res)
                return

            if path == "/api/merger/merge":
                cfg = config_manager.load_config()
                ffmpeg_exe = cfg["paths"].get("ffmpeg_exe", "")
                m_cfg = cfg.get("merger", {})
                res = merger.merge_take(
                    ffmpeg_exe=ffmpeg_exe,
                    take_dir=str(body.get("dir", "")),
                    video_name=str(body.get("video_name", "")),
                    audio_codec=str(body.get("audio_codec", m_cfg.get("audio_codec", "aac"))),
                    audio_bitrate=str(body.get("audio_bitrate", m_cfg.get("audio_bitrate", "192k"))),
                    output_name=str(body.get("output_name", m_cfg.get("output_name", "output.mp4"))),
                )
                self._send_json(res)
                return

            if path == "/api/merger/merge_all":
                cfg = config_manager.load_config()
                ffmpeg_exe = cfg["paths"].get("ffmpeg_exe", "")
                m_cfg = cfg.get("merger", {})
                takes = body.get("takes", [])
                results_list = []
                for t in takes:
                    try:
                        r = merger.merge_take(
                            ffmpeg_exe=ffmpeg_exe,
                            take_dir=str(t.get("dir", "")),
                            video_name=str(t.get("video_name", "")),
                            audio_codec=str(body.get("audio_codec", m_cfg.get("audio_codec", "aac"))),
                            audio_bitrate=str(body.get("audio_bitrate", m_cfg.get("audio_bitrate", "192k"))),
                            output_name=str(body.get("output_name", m_cfg.get("output_name", "output.mp4"))),
                        )
                        results_list.append({"dir": t.get("dir"), "ok": True, **r})
                    except Exception as e:
                        results_list.append({"dir": t.get("dir"), "ok": False, "error": str(e)})
                self._send_json({"ok": True, "results": results_list})
                return

            if path == "/api/merger/merge_and_blur":
                cfg = config_manager.load_config()
                ffmpeg_exe = cfg["paths"].get("ffmpeg_exe", "")
                blur_cli = cfg["paths"].get("blur_exe", "")
                m_cfg = cfg.get("merger", {})
                blur_params = body.get("blur_params") or cfg.get("blur", {})
                cfg["blur"] = {**cfg.get("blur", {}), **blur_params}
                config_manager.save_config(cfg)

                merge_res = merger.merge_take(
                    ffmpeg_exe=ffmpeg_exe,
                    take_dir=str(body.get("dir", "")),
                    video_name=str(body.get("video_name", "")),
                    audio_codec=str(body.get("audio_codec", m_cfg.get("audio_codec", "aac"))),
                    audio_bitrate=str(body.get("audio_bitrate", m_cfg.get("audio_bitrate", "192k"))),
                    output_name=str(body.get("output_name", m_cfg.get("output_name", "output.mp4"))),
                )
                blur_res = blur_manager.render_blur(
                    blur_cli=blur_cli,
                    input_video=merge_res["output"],
                    params=cfg["blur"],
                    output_video=str(body.get("blur_output", "")),
                )
                self._send_json({"ok": True, "merge": merge_res, "blur": blur_res})
                return

            if path == "/api/blur/render":
                cfg = config_manager.load_config()
                blur_cli = str(body.get("blur_exe") or cfg["paths"].get("blur_exe", ""))
                blur_params = body.get("blur_params") or cfg.get("blur", {})
                cfg["blur"] = {**cfg.get("blur", {}), **blur_params}
                config_manager.save_config(cfg)
                res = blur_manager.render_blur(
                    blur_cli=blur_cli,
                    input_video=str(body.get("input_video", "")).strip(),
                    params=cfg["blur"],
                    output_video=str(body.get("output_video", "")).strip(),
                )
                self._send_json(res)
                return

            if path == "/api/blur/preview_cfg":
                cfg = config_manager.load_config()
                blur_params = body.get("blur_params") or cfg.get("blur", {})
                self._send_json({"ok": True, "cfg_text": blur_manager.build_blur_config_text(blur_params)})
                return

            self._send_json({"ok": False, "error": f"Unknown API endpoint: {path}"}, status=404)
        except Exception as exc:
            self._send_json({"ok": False, "error": str(exc)}, status=400)


def main() -> None:
    parser = argparse.ArgumentParser(description="CS2 HLAE Moviemaking Workbench Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=17890)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    httpd = ThreadingHTTPServer((args.host, args.port), WorkbenchHandler)
    url = f"http://{args.host}:{args.port}/"
    print("=" * 60)
    print("  CS2 HLAE Moviemaking Workbench 已启动")
    print(f"  访问地址: {url}")
    print("  按 Ctrl+C 可关闭工作台服务")
    print("=" * 60)

    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n正在关闭工作台...")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
