/* CS2 HLAE Moviemaking Workbench Frontend */

const ENCODER_PRESETS = [
  { cmd: "n1", cat: "nvidia", desc: "HEVC NVENC 高画质 (推荐)" },
  { cmd: "n1p", cat: "nvidia", desc: "HEVC NVENC 高画质 444" },
  { cmd: "n1s", cat: "nvidia", desc: "HEVC NVENC 高画质 拉伸16:9" },
  { cmd: "n0", cat: "nvidia", desc: "HEVC NVENC 无损" },
  { cmd: "n2", cat: "nvidia", desc: "HEVC NVENC 中画质" },
  { cmd: "nav1", cat: "nvidia", desc: "AV1 NVENC 高画质 (RTX40+)" },
  { cmd: "nav1s", cat: "nvidia", desc: "AV1 NVENC 拉伸16:9" },
  { cmd: "c1", cat: "cpu", desc: "x264 高画质 (通用推荐)" },
  { cmd: "c1p", cat: "cpu", desc: "x264 高画质 YUV444" },
  { cmd: "c1s", cat: "cpu", desc: "x264 高画质 拉伸16:9" },
  { cmd: "c0", cat: "cpu", desc: "x264 无损" },
  { cmd: "c2", cat: "cpu", desc: "x264 中画质" },
  { cmd: "he1", cat: "cpu", desc: "x265 高画质" },
  { cmd: "he1s", cat: "cpu", desc: "x265 高画质 拉伸16:9" },
  { cmd: "p0", cat: "prores", desc: "ProRes 4444 (最高质量)" },
  { cmd: "p0a", cat: "prores", desc: "ProRes 4444 + Alpha" },
  { cmd: "phq", cat: "prores", desc: "ProRes 422 HQ" },
  { cmd: "p1", cat: "prores", desc: "ProRes 422" },
  { cmd: "p1s", cat: "prores", desc: "ProRes 422 拉伸16:9" },
  { cmd: "p2", cat: "prores", desc: "ProRes LT" },
  { cmd: "a1", cat: "amd", desc: "HEVC AMF 高画质 (推荐)" },
  { cmd: "a1s", cat: "amd", desc: "HEVC AMF 拉伸16:9" },
  { cmd: "a0", cat: "amd", desc: "HEVC AMF 无损" },
  { cmd: "a2", cat: "amd", desc: "HEVC AMF 中画质" },
  { cmd: "i1", cat: "intel", desc: "HEVC QSV 高画质 (推荐)" },
  { cmd: "i1s", cat: "intel", desc: "HEVC QSV 拉伸16:9" },
  { cmd: "i0", cat: "intel", desc: "HEVC QSV 无损" },
  { cmd: "tga", cat: "tga", desc: ".tga 无损图片序列" },
];

const CHEATSHEET_GROUPS = [
  {
    title: "Demo 播放与基础控制",
    items: [
      { cmd: "playdemo <demo名>", desc: "播放 csgo 目录下的 Demo" },
      { cmd: "demoui", desc: "打开 Demo 时间轴控制面板" },
      { cmd: "exec hlae; exec ffmpeg", desc: "加载工作台录制与编码预设" },
      { cmd: "demo_gototick <tick>", desc: "跳转到指定 Tick" },
      { cmd: "demo_timescale 0.25", desc: "0.25 倍速慢放预览" },
      { cmd: "cl_draw_only_deathnotices 1", desc: "只显示击杀提示（隐藏其他 HUD）" },
    ],
  },
  {
    title: "HLAE 运镜 (mirv_campath)",
    items: [
      { cmd: "mirv_campath add", desc: "在当前机位添加运镜关键帧" },
      { cmd: "mirv_campath clear", desc: "清空所有运镜关键帧" },
      { cmd: "mirv_campath draw enabled 1", desc: "可视化显示镜头运动轨迹" },
      { cmd: "mirv_campath print", desc: "打印当前所有关键帧信息" },
      { cmd: "mirv_input camera", desc: "进入自由视角运镜控制 (WASD/滚轮)" },
      { cmd: "mirv_input end", desc: "退出自由视角控制" },
    ],
  },
  {
    title: "ReShade 与画质通道",
    items: [
      { cmd: "mirv_reshade enabled 1", desc: "开启 HLAE ReShade 渲染联动" },
      { cmd: "mirv_reshade enabled 0", desc: "临时关闭 ReShade 联动" },
      { cmd: "mirv_streams print", desc: "查看当前已添加的所有录制通道" },
      { cmd: "mirv_streams record fps 300", desc: "临时修改录制帧率为 300 FPS" },
      { cmd: "mirv_streams edit depth depthVal 2048", desc: "调整深度通道远景裁切值" },
    ],
  },
  {
    title: "视觉清理与细节优化",
    items: [
      { cmd: "spec_show_xray 0", desc: "关闭观战透视 X-Ray" },
      { cmd: "sv_skyname vertigoblue_hdr", desc: "切换地图天空盒（需 sv_cheats 1）" },
      { cmd: "fog_override 1; fog_enable 0", desc: "关闭地图雾气让画面更通透" },
      { cmd: "viewmodel_fov 68", desc: "调整持枪视角 FOV" },
      { cmd: "r_show_build_info 0", desc: "隐藏左下角 CS2 版本水印" },
    ],
  },
];

const state = {
  config: null,
  env: null,
  vpks: [],
  demos: [],
  gameinfo: null,
  reshadePresets: [],
  activePreset: null,
  launchPlan: null,
  hlaePreview: "",
  takes: [],
  encoderFilter: "all",
  skinCatalog: { source: "builtin", count: 0, weapons: [], skins: [], seed_presets: [] },
  skinCat: "all",
  skinWeapon: "all",
  skinQuery: "",
  skinLimit: 60,
  selectedSkin: null,
  rewriterStatus: null,
  patchScan: null,
  patchSelectedPlayer: null,
  patchSelectedItem: null,
  patchQueue: [],
};

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

function toast(msg, type = "ok") {
  const box = $("#toastContainer");
  const el = document.createElement("div");
  el.className = `toast toast-${type}`;
  el.textContent = msg;
  box.appendChild(el);
  setTimeout(() => el.remove(), 3600);
}

async function api(url, method = "GET", body = null) {
  const opts = { method, headers: {} };
  if (body !== null) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const resp = await fetch(url, opts);
  const data = await resp.json();
  if (!resp.ok || data.ok === false) {
    throw new Error(data.error || `请求失败 (${resp.status})`);
  }
  return data;
}

function copyText(text, label = "已复制到剪贴板") {
  navigator.clipboard.writeText(text).then(() => toast(label)).catch(() => toast("复制失败", "err"));
}

/* ---------------- Navigation ---------------- */
const TAB_TITLES = {
  dashboard: "总览与一键启动",
  demos: "Demo 管理与一键加载",
  skins: "换肤工坊 (全皮肤 / 磨损 / 模板 / VPK)",
  reshade: "ReShade 画面重塑",
  recording: "录制与编码配置",
  merger: "音视频合并 & Blur 动态模糊",
  cheatsheet: "控制台指令速查",
};

$$("#navList .nav-item").forEach((btn) => {
  btn.addEventListener("click", () => {
    const tab = btn.dataset.tab;
    $$("#navList .nav-item").forEach((b) => b.classList.toggle("active", b === btn));
    $$(".tab-panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${tab}`));
    $("#pageTitle").textContent = TAB_TITLES[tab] || "";
    if (tab === "merger") scanTakes();
    if (tab === "demos") refreshDemos();
  });
});

/* ---------------- Config Sync (UI <-> state.config) ---------------- */
function collectConfigFromUI() {
  const c = structuredClone(state.config);
  c.paths.cs2_dir = $("#path_cs2_dir").value.trim();
  c.paths.hlae_exe = $("#path_hlae_exe").value.trim();
  c.paths.ffmpeg_exe = $("#path_ffmpeg_exe").value.trim();
  c.paths.record_dir = $("#path_record_dir").value.trim();

  c.launcher.width = parseInt($("#launch_width").value, 10) || 1920;
  c.launcher.height = parseInt($("#launch_height").value, 10) || 1080;
  c.launcher.insecure = $("#launch_insecure").checked;
  c.launcher.windowed = $("#launch_windowed").checked;
  c.launcher.noborder = $("#launch_noborder").checked;
  c.launcher.novid = $("#launch_novid").checked;
  c.launcher.console = $("#launch_console").checked;
  c.launcher.sv_lan = $("#launch_sv_lan").checked;
  c.launcher.extra_args = $("#launch_extra_args").value.trim();
  c.launcher.companion_exe = $("#launch_companion_exe").value.trim();
  c.launcher.companion_args = $("#launch_companion_args").value.trim();
  c.launcher.companion_delay_sec = parseInt($("#launch_companion_delay_sec").value, 10) || 0;
  c.launcher.auto_launch_companion = $("#launch_auto_companion").checked;

  c.hlae.fps = parseInt($("#hlae_fps_select").value, 10) || 240;
  c.hlae.fov = parseInt($("#hlae_fov").value, 10) || 90;
  c.hlae.depth_val = parseInt($("#hlae_depth_val").value, 10) || 1024;
  c.hlae.stream_raw = $("#hlae_stream_raw").checked;
  c.hlae.stream_depth = $("#hlae_stream_depth").checked;
  c.hlae.stream_matte_entity = $("#hlae_stream_matte_entity").checked;
  c.hlae.stream_matte_world = $("#hlae_stream_matte_world").checked;
  c.hlae.reshade_enabled = $("#hlae_reshade_enabled").checked;
  c.hlae.campath_enabled = $("#hlae_campath_enabled").checked;
  c.hlae.record_campath = $("#hlae_record_campath").checked;
  c.hlae.voice_enabled = $("#hlae_voice_enabled").checked;
  c.hlae.radar_circle_lock = $("#hlae_radar_lock").checked;
  c.hlae.radar_scale = parseFloat($("#hlae_radar_scale").value) || 0.35;
  c.hlae.observer_crosshair = parseInt($("#hlae_observer_crosshair").value, 10) || 0;
  c.hlae.bind_rec_start = $("#hlae_bind_start").value.trim() || "uparrow";
  c.hlae.bind_rec_end = $("#hlae_bind_end").value.trim() || "downarrow";
  c.hlae.enable_campath_binds = $("#hlae_enable_campath_binds").checked;

  c.merger.audio_codec = $("#merger_audio_codec").value;
  c.merger.audio_bitrate = $("#merger_audio_bitrate").value;
  c.blur = { ...(c.blur || {}), ...collectBlurParamsFromUI() };
  c.skins.export_path = $("#skinExportPath")?.value.trim() || "";
  return c;
}

function collectBlurParamsFromUI() {
  if (!$("#blur_amount")) return state.config?.blur || {};
  const gpuDec = $("#blur_gpu_decoding").checked;
  return {
    blur: true,
    blur_amount: parseFloat($("#blur_amount").value) || 1.0,
    blur_output_fps: parseInt($("#blur_output_fps").value, 10) || 60,
    blur_weighting: $("#blur_weighting").value || "equal",
    blur_gamma: parseFloat($("#blur_gamma").value) || 1.0,
    interpolate: $("#blur_interpolate").checked,
    interpolated_fps: parseInt($("#blur_interpolated_fps").value, 10) || 1200,
    interpolation_method: $("#blur_interpolation_method").value || "svp",
    deduplicate: $("#blur_deduplicate").checked,
    encode_preset: $("#blur_encode_preset").value || "h264",
    quality: parseInt($("#blur_quality").value, 10) || 16,
    gpu_decoding: gpuDec,
    gpu_interpolation: gpuDec,
    gpu_encoding: $("#blur_gpu_encoding").checked,
    timescale: $("#blur_timescale").checked,
    input_timescale: 1.0,
    output_timescale: parseFloat($("#blur_output_timescale").value) || 1.0,
    filters: $("#blur_filters").checked,
    brightness: parseFloat($("#blur_brightness").value) || 1.0,
    saturation: parseFloat($("#blur_saturation").value) || 1.0,
    contrast: parseFloat($("#blur_contrast").value) || 1.0,
  };
}

function populateBlurUI(b) {
  if (!$("#blur_amount") || !b) return;
  const amt = b.blur_amount ?? 1.0;
  $("#blur_amount").value = amt;
  $("#blur_amount_val").textContent = Number(amt).toFixed(2);
  $("#blur_output_fps").value = String(b.blur_output_fps ?? 60);
  $("#blur_weighting").value = b.blur_weighting || "equal";
  $("#blur_gamma").value = b.blur_gamma ?? 1.0;
  $("#blur_interpolate").checked = !!b.interpolate;
  $("#blur_interpolated_fps").value = b.interpolated_fps ?? 1200;
  $("#blur_interpolation_method").value = b.interpolation_method || "svp";
  $("#blur_deduplicate").checked = !!b.deduplicate;
  $("#blur_encode_preset").value = b.encode_preset || "h264";
  $("#blur_quality").value = b.quality ?? 16;
  $("#blur_gpu_encoding").checked = b.gpu_encoding !== false;
  $("#blur_gpu_decoding").checked = b.gpu_decoding !== false;
  $("#blur_timescale").checked = !!b.timescale;
  $("#blur_output_timescale").value = b.output_timescale ?? 1.0;
  $("#blur_filters").checked = !!b.filters;
  $("#blur_brightness").value = b.brightness ?? 1.0;
  $("#blur_saturation").value = b.saturation ?? 1.0;
  $("#blur_contrast").value = b.contrast ?? 1.0;
}

function renderBlurStudio() {
  const st = state.blurStatus;
  const badge = $("#blurStatusBadge");
  const hint = $("#blurPathHint");
  if (badge) {
    if (st?.installed) {
      badge.textContent = "Blur CLI 已就绪";
      badge.className = "badge badge-ok";
    } else {
      badge.textContent = "未检测到 blur-cli";
      badge.className = "badge badge-accent";
    }
  }
  if (hint) {
    hint.textContent = st?.blur_cli ? st.blur_cli : "点击顶部「🛠 一键配置环境」自动安装 Blur";
  }

  const pillsBox = $("#blurPresetPills");
  if (pillsBox && st?.presets) {
    pillsBox.innerHTML = Object.entries(st.presets)
      .map(
        ([key, preset]) =>
          `<button class="filter-pill blur-preset-pill" data-key="${key}" title="${preset.desc || ""}">${preset.label}</button>`
      )
      .join("");
    $$(".blur-preset-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        const preset = st.presets[btn.dataset.key];
        if (!preset) return;
        $$(".blur-preset-pill").forEach((x) => x.classList.toggle("active", x === btn));
        populateBlurUI(preset.params);
        toast(`已套用 Blur 预设：${preset.label}`);
      });
    });
  }
}

function populateUIFromConfig() {
  const c = state.config;
  $("#path_cs2_dir").value = c.paths.cs2_dir || "";
  $("#path_hlae_exe").value = c.paths.hlae_exe || "";
  $("#path_ffmpeg_exe").value = c.paths.ffmpeg_exe || "";
  $("#path_record_dir").value = c.paths.record_dir || "D:\\record";
  $("#merger_scan_dir").value = c.paths.record_dir || "D:\\record";

  $("#launch_width").value = c.launcher.width;
  $("#launch_height").value = c.launcher.height;
  const resStr = `${c.launcher.width}x${c.launcher.height}`;
  const resSel = $("#resPreset");
  resSel.value = Array.from(resSel.options).some((o) => o.value === resStr) ? resStr : "custom";

  $("#launch_insecure").checked = !!c.launcher.insecure;
  $("#launch_windowed").checked = !!c.launcher.windowed;
  $("#launch_noborder").checked = !!c.launcher.noborder;
  $("#launch_novid").checked = !!c.launcher.novid;
  $("#launch_console").checked = !!c.launcher.console;
  $("#launch_sv_lan").checked = !!c.launcher.sv_lan;
  $("#launch_extra_args").value = c.launcher.extra_args || "";
  $("#launch_companion_exe").value = c.launcher.companion_exe || "";
  $("#launch_companion_args").value = c.launcher.companion_args || "";
  $("#launch_companion_delay_sec").value = c.launcher.companion_delay_sec ?? 3;
  $("#launch_auto_companion").checked = !!c.launcher.auto_launch_companion;

  $("#hlae_fps_select").value = String(c.hlae.fps || 240);
  $("#hlae_fov").value = c.hlae.fov ?? 90;
  $("#hlae_depth_val").value = c.hlae.depth_val ?? 1024;
  $("#hlae_stream_raw").checked = !!c.hlae.stream_raw;
  $("#hlae_stream_depth").checked = !!c.hlae.stream_depth;
  $("#hlae_stream_matte_entity").checked = !!c.hlae.stream_matte_entity;
  $("#hlae_stream_matte_world").checked = !!c.hlae.stream_matte_world;
  $("#hlae_reshade_enabled").checked = !!c.hlae.reshade_enabled;
  $("#hlae_campath_enabled").checked = !!c.hlae.campath_enabled;
  $("#hlae_record_campath").checked = !!c.hlae.record_campath;
  $("#hlae_voice_enabled").checked = !!c.hlae.voice_enabled;
  $("#hlae_radar_lock").checked = !!c.hlae.radar_circle_lock;
  $("#hlae_radar_scale").value = c.hlae.radar_scale ?? 0.35;
  $("#hlae_observer_crosshair").value = String(c.hlae.observer_crosshair ?? 0);
  $("#hlae_bind_start").value = c.hlae.bind_rec_start || "uparrow";
  $("#hlae_bind_end").value = c.hlae.bind_rec_end || "downarrow";
  $("#hlae_enable_campath_binds").checked = !!c.hlae.enable_campath_binds;

  $("#merger_audio_codec").value = c.merger.audio_codec || "aac";
  $("#merger_audio_bitrate").value = c.merger.audio_bitrate || "192k";
  populateBlurUI(c.blur || {});
  if ($("#skinExportPath")) $("#skinExportPath").value = c.skins.export_path || "";
  $("#currentPresetBadge").textContent = `默认: ${c.hlae.default_ffmpeg_preset || "c1"}`;

  $$(".vendor-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.vendor === (c.reshade.gpu_vendor || "nvidia"));
  });
}

/* ---------------- Rendering ---------------- */
function renderEnv() {
  const s = state.env.status;
  const pills = [
    { label: "CS2", ok: s.cs2.ok },
    { label: "HLAE", ok: s.hlae.ok && s.hlae.afx_hook },
    { label: "ReShade", ok: s.reshade.ok },
    { label: "FFmpeg", ok: s.ffmpeg.ok },
    { label: "Blur", ok: !!s.blur?.ok },
  ];
  $("#topStatusPills").innerHTML = pills
    .map((p) => `<span class="status-pill"><span class="dot ${p.ok ? "dot-ok" : "dot-err"}"></span>${p.label}</span>`)
    .join("");

  const cards = [
    {
      title: "CS2 游戏本体",
      ok: s.cs2.ok,
      val: s.cs2.ok ? "已就绪" : "未配置路径",
      sub: s.cs2.path || "请在下方填写 CS2 安装目录",
    },
    {
      title: "HLAE + AfxHookSource2",
      ok: s.hlae.ok && s.hlae.afx_hook,
      val: s.hlae.ok ? (s.hlae.afx_hook ? "已就绪" : "缺少 AfxHookSource2") : "未检测到 HLAE",
      sub: s.hlae.path || "请安装 HLAE 并选择 HLAE.exe",
    },
    {
      title: "ReShade 画面重塑",
      ok: s.reshade.ok,
      val: s.reshade.ok
        ? s.reshade.parked
          ? "已安装 (官匹安全停用)"
          : s.reshade.addon_ok
          ? "已激活含 Addon"
          : "已装 (建议加 Addon)"
        : "未检测到 ReShade",
      sub: s.reshade.parked
        ? "通过 HLAE 启动时自动激活，平时零冲突"
        : s.reshade.ok
        ? "game/bin/win64 已就绪"
        : "点击顶部「一键配置环境」自动安装",
    },
    {
      title: "FFmpeg 编码与合并",
      ok: s.ffmpeg.ok,
      val: s.ffmpeg.ok ? "已就绪" : "未找到 FFmpeg",
      sub: s.ffmpeg.path || "可通过 HLAE 安装包一键安装",
    },
  ];

  $("#envCards").innerHTML = cards
    .map(
      (c) => `
      <div class="env-card">
        <div class="env-card-top">
          <span class="env-card-title">${c.title}</span>
          <span class="dot ${c.ok ? "dot-ok" : "dot-err"}"></span>
        </div>
        <div class="env-card-val">${c.val}</div>
        <div class="env-card-sub" title="${c.sub}">${c.sub}</div>
      </div>`
    )
    .join("");

  $("#reshadeChecklist").innerHTML = [
    { ok: s.reshade.ok, text: "ReShade 核心 DLL (dxgi.dll / d3d11.dll)" },
    { ok: s.reshade.ini_exists, text: "ReShade.ini 配置文件" },
    { ok: s.reshade.addon_ok, text: "ReShade_advancedfx 插件 (.addon64)" },
  ]
    .map((i) => `<li><span class="dot ${i.ok ? "dot-ok" : "dot-err"}"></span><span>${i.text}</span></li>`)
    .join("");

  $("#launchCmdPreview").textContent = state.launchPlan?.display_cmd || "";
  $("#hlaeCfgPreview").textContent = state.hlaePreview || "";
}

function renderVpks() {
  const enabled = state.config.skins.enabled_vpks || [];
  const listEl = $("#vpkList");

  // Sort enabled vpks first in priority order, then disabled
  const vpkMap = new Map(state.vpks.map((v) => [v.name, v]));
  const ordered = [];
  enabled.forEach((name) => {
    if (vpkMap.has(name)) ordered.push(vpkMap.get(name));
  });
  state.vpks.forEach((v) => {
    if (!enabled.includes(v.name)) ordered.push(v);
  });

  if (!ordered.length) {
    listEl.innerHTML = `<div class="muted small">暂无 VPK 文件，可拖拽 .vpk 皮肤包到上方上传。</div>`;
  } else {
    listEl.innerHTML = ordered
      .map((v) => {
        const isOn = enabled.includes(v.name);
        const idx = enabled.indexOf(v.name);
        const sizeKb = (v.size_bytes / 1024).toFixed(1);
        return `
        <div class="list-item">
          <div class="list-item-left">
            <input type="checkbox" class="vpk-toggle" data-name="${v.name}" ${isOn ? "checked" : ""} />
            <div>
              <div class="list-item-title">
                ${v.name}
                ${v.is_builtin ? '<span class="badge badge-cyan">内置 POV</span>' : '<span class="badge badge-accent">皮肤/模型</span>'}
                ${v.in_cs2 ? '<span class="badge badge-ok">已在 CS2</span>' : ""}
              </div>
              <div class="list-item-sub">${sizeKb} KB · 来源: ${v.sources.join(", ")}</div>
            </div>
          </div>
          <div class="btn-group">
            ${isOn && idx > 0 ? `<button class="btn btn-sm btn-ghost vpk-up" data-name="${v.name}">↑</button>` : ""}
            ${isOn && idx < enabled.length - 1 ? `<button class="btn btn-sm btn-ghost vpk-down" data-name="${v.name}">↓</button>` : ""}
          </div>
        </div>`;
      })
      .join("");
  }

  $$(".vpk-toggle").forEach((cb) => {
    cb.addEventListener("change", () => {
      const name = cb.dataset.name;
      const arr = state.config.skins.enabled_vpks || [];
      if (cb.checked && !arr.includes(name)) arr.push(name);
      if (!cb.checked) state.config.skins.enabled_vpks = arr.filter((x) => x !== name);
      renderVpks();
    });
  });

  $$(".vpk-up").forEach((btn) => {
    btn.addEventListener("click", () => {
      const arr = state.config.skins.enabled_vpks;
      const i = arr.indexOf(btn.dataset.name);
      if (i > 0) {
        [arr[i - 1], arr[i]] = [arr[i], arr[i - 1]];
        renderVpks();
      }
    });
  });

  $$(".vpk-down").forEach((btn) => {
    btn.addEventListener("click", () => {
      const arr = state.config.skins.enabled_vpks;
      const i = arr.indexOf(btn.dataset.name);
      if (i >= 0 && i < arr.length - 1) {
        [arr[i + 1], arr[i]] = [arr[i], arr[i + 1]];
        renderVpks();
      }
    });
  });

  const gi = state.gameinfo;
  if (gi && gi.exists) {
    $("#gameinfoBackupBadge").textContent = gi.has_backup ? "已有纯净备份" : "尚未修改";
    $("#gameinfoBackupBadge").className = `badge ${gi.has_backup ? "badge-ok" : ""}`;
    $("#gameinfoPreview").textContent = gi.search_paths_preview || "(未解析到 SearchPaths)";
  } else {
    $("#gameinfoBackupBadge").textContent = "未定位";
    $("#gameinfoPreview").textContent = "未检测到 CS2 gameinfo.gi，请先在总览页配置 CS2 目录。";
  }
}

function renderDllsAndProfiles() {
  const dlls = state.config.launcher.custom_dlls || [];
  const dllEl = $("#dllList");
  if (!dlls.length) {
    dllEl.innerHTML = `<div class="muted small">暂未添加自定义换肤 DLL（仅加载 HLAE 默认 AfxHookSource2.dll）</div>`;
  } else {
    dllEl.innerHTML = dlls
      .map(
        (d, i) => `
      <div class="list-item">
        <div class="list-item-title small">${d}</div>
        <button class="btn btn-sm btn-danger dll-rm" data-idx="${i}">移除</button>
      </div>`
      )
      .join("");
    $$(".dll-rm").forEach((b) => {
      b.addEventListener("click", () => {
        state.config.launcher.custom_dlls.splice(parseInt(b.dataset.idx, 10), 1);
        renderDllsAndProfiles();
      });
    });
  }

  const profiles = state.config.skins.profiles || {};
  const activeKey = state.config.skins.active_profile || "default";
  $("#skinProfileList").innerHTML = Object.entries(profiles)
    .map(
      ([k, p]) => `
    <div class="list-item">
      <div>
        <div class="list-item-title">${p.name} ${k === activeKey ? '<span class="badge badge-accent">当前</span>' : ""}</div>
        <div class="list-item-sub">VPK: ${(p.vpks || []).join(", ") || "无"} · DLL: ${(p.custom_dlls || []).length} 个</div>
      </div>
      <div class="btn-group">
        <button class="btn btn-sm btn-secondary prof-load" data-key="${k}">切换</button>
        ${k !== "default" ? `<button class="btn btn-sm btn-danger prof-del" data-key="${k}">删</button>` : ""}
      </div>
    </div>`
    )
    .join("");

  $$(".prof-load").forEach((b) => {
    b.addEventListener("click", () => {
      const p = state.config.skins.profiles[b.dataset.key];
      if (!p) return;
      state.config.skins.active_profile = b.dataset.key;
      state.config.skins.enabled_vpks = [...(p.vpks || [])];
      state.config.launcher.custom_dlls = [...(p.custom_dlls || [])];
      state.config.launcher.companion_exe = p.companion_exe || "";
      if (p.loadout) state.config.skins.loadout = structuredClone(p.loadout);
      populateUIFromConfig();
      renderVpks();
      renderDllsAndProfiles();
      renderSkinCatalog();
      toast(`已切换换肤方案：${p.name}`);
    });
  });

  $$(".prof-del").forEach((b) => {
    btnDelProfile(b);
  });
}

function btnDelProfile(b) {
  b.addEventListener("click", () => {
    delete state.config.skins.profiles[b.dataset.key];
    renderDllsAndProfiles();
  });
}

/* ---------------- ReShade ---------------- */
function renderReshadeGallery() {
  const activeName = state.activePreset?.filename || state.config.reshade.active_preset;
  $("#reshadeGallery").innerHTML = state.reshadePresets
    .map((p) => {
      const swatches = (p.meta.colors || []).map((c) => `<span class="swatch" style="background:${c}"></span>`).join("");
      return `
      <div class="rs-card ${p.filename === activeName ? "active" : ""}" data-file="${p.filename}">
        <div class="rs-card-head">
          <span class="rs-card-title">${p.meta.title}</span>
          <span class="badge badge-cyan">${p.meta.tag}</span>
        </div>
        <div class="rs-card-desc">${p.meta.desc}</div>
        <div class="swatches">${swatches}</div>
      </div>`;
    })
    .join("");

  $$(".rs-card").forEach((card) => {
    card.addEventListener("click", () => {
      const found = state.reshadePresets.find((x) => x.filename === card.dataset.file);
      if (found) {
        state.activePreset = structuredClone(found);
        state.config.reshade.active_preset = found.filename;
        renderReshadeGallery();
        renderReshadeEditor();
      }
    });
  });
}

function renderReshadeEditor() {
  const p = state.activePreset;
  if (!p) return;
  $("#rsEditorTitle").textContent = p.meta?.title || p.filename;
  $("#rsEditorFile").textContent = `presets/reshade/${p.filename}`;
  $("#rsRawTextarea").value = p.raw || "";

  const techList = $("#rsTechList");
  const allTechs = p.all_techniques?.length ? p.all_techniques : p.techniques;
  techList.innerHTML = allTechs
    .map((t) => {
      const checked = p.techniques.includes(t);
      return `
      <label class="tech-chip ${checked ? "enabled" : ""}">
        <input type="checkbox" class="rs-tech-cb" data-tech="${t}" ${checked ? "checked" : ""} />
        <span>${t}</span>
      </label>`;
    })
    .join("");

  $$(".rs-tech-cb").forEach((cb) => {
    cb.addEventListener("change", () => {
      const t = cb.dataset.tech;
      if (cb.checked && !p.techniques.includes(t)) p.techniques.push(t);
      if (!cb.checked) p.techniques = p.techniques.filter((x) => x !== t);
      renderReshadeEditor();
    });
  });

  const secBox = $("#rsSectionsContainer");
  secBox.innerHTML = Object.entries(p.sections || {})
    .map(
      ([sec, params]) => `
      <div class="shader-sec">
        <div class="shader-sec-title">[${sec}]</div>
        <div class="shader-params-grid">
          ${Object.entries(params)
            .map(
              ([k, v]) => `
            <div class="param-row">
              <label>${k}</label>
              <input type="text" class="rs-param-input" data-sec="${sec}" data-key="${k}" value="${v}" />
            </div>`
            )
            .join("")}
        </div>
      </div>`
    )
    .join("");

  $$(".rs-param-input").forEach((inp) => {
    inp.addEventListener("input", () => {
      p.sections[inp.dataset.sec][inp.dataset.key] = inp.value;
    });
  });
}

/* ---------------- Encoders & Cheatsheet ---------------- */
function renderEncoders() {
  const active = state.config.hlae.default_ffmpeg_preset || "c1";
  const items =
    state.encoderFilter === "all"
      ? ENCODER_PRESETS
      : ENCODER_PRESETS.filter((e) => e.cat === state.encoderFilter);

  $("#encoderGrid").innerHTML = items
    .map(
      (e) => `
    <div class="enc-card ${e.cmd === active ? "active" : ""}" data-cmd="${e.cmd}">
      <div class="enc-cmd">${e.cmd}</div>
      <div class="enc-desc">${e.desc}</div>
    </div>`
    )
    .join("");

  $$(".enc-card").forEach((card) => {
    card.addEventListener("click", () => {
      state.config.hlae.default_ffmpeg_preset = card.dataset.cmd;
      $("#currentPresetBadge").textContent = `默认: ${card.dataset.cmd}`;
      renderEncoders();
      scheduleAutoSyncCfg();
    });
  });
}

function renderCheatsheet() {
  $("#cheatsheetGrid").innerHTML = CHEATSHEET_GROUPS.map(
    (g) => `
    <div class="card">
      <h2>${g.title}</h2>
      ${g.items
        .map(
          (i) => `
        <div class="cheat-row">
          <div>
            <div class="cheat-cmd">${i.cmd}</div>
            <div class="cheat-desc">${i.desc}</div>
          </div>
          <button class="btn btn-sm btn-ghost cheat-copy" data-cmd="${i.cmd.replace(/"/g, "&quot;")}">复制</button>
        </div>`
        )
        .join("")}
    </div>`
  ).join("");

  $$(".cheat-copy").forEach((b) => {
    b.addEventListener("click", () => copyText(b.dataset.cmd, `已复制: ${b.dataset.cmd}`));
  });
}

/* ---------------- Merger ---------------- */
async function scanTakes() {
  const dir = $("#merger_scan_dir").value.trim() || state.config.paths.record_dir;
  const box = $("#takesList");
  box.innerHTML = `<div class="muted small">正在扫描 ${dir} ...</div>`;
  try {
    const res = await api(`/api/merger/scan?dir=${encodeURIComponent(dir)}`);
    state.takes = res.takes || [];
    if (!state.takes.length) {
      box.innerHTML = `<div class="muted small">在 <code>${dir}</code> 未发现同时包含视频文件与 <code>audio.wav</code> 的录制目录。</div>`;
      return;
    }
    box.innerHTML = state.takes
      .map(
        (t, i) => `
      <div class="list-item">
        <div>
          <div class="list-item-title">
            📁 ${t.name}
            ${t.output_exists ? '<span class="badge badge-ok">已合并</span>' : '<span class="badge badge-accent">待合并</span>'}
            ${t.blur_exists ? '<span class="badge badge-ok">已加动态模糊</span>' : ""}
          </div>
          <div class="list-item-sub">${t.video_name} (${t.video_size_mb} MB) + audio.wav (${t.audio_size_mb} MB)</div>
        </div>
        <div class="btn-group">
          <button class="btn btn-sm btn-ghost take-open" data-dir="${t.dir}">📂</button>
          <button class="btn btn-sm btn-secondary take-merge" data-idx="${i}">合并</button>
          ${
            t.output_exists
              ? `<button class="btn btn-sm btn-primary take-blur-only" data-idx="${i}" title="直接对已合并的 output.mp4 添加动态模糊">💨 加模糊</button>`
              : `<button class="btn btn-sm btn-primary take-merge-blur" data-idx="${i}" title="合并音视频后自动添加动态模糊">✨ 合并+模糊</button>`
          }
        </div>
      </div>`
      )
      .join("");

    $$(".take-open").forEach((b) => {
      b.addEventListener("click", () => api("/api/open_folder", "POST", { path: b.dataset.dir }).catch((e) => toast(e.message, "err")));
    });

    $$(".take-merge").forEach((b) => {
      b.addEventListener("click", async () => {
        const t = state.takes[parseInt(b.dataset.idx, 10)];
        b.disabled = true;
        b.textContent = "合并中...";
        try {
          const r = await api("/api/merger/merge", "POST", {
            dir: t.dir,
            video_name: t.video_name,
            audio_codec: $("#merger_audio_codec").value,
            audio_bitrate: $("#merger_audio_bitrate").value,
          });
          if ($("#blur_input_video")) $("#blur_input_video").value = r.output;
          toast(`合并完成: ${r.output} (${r.size_mb} MB)，可直接点击右侧加动态模糊`);
          scanTakes();
        } catch (e) {
          toast(e.message, "err");
          b.disabled = false;
          b.textContent = "合并";
        }
      });
    });

    $$(".take-merge-blur").forEach((b) => {
      b.addEventListener("click", async () => {
        const t = state.takes[parseInt(b.dataset.idx, 10)];
        b.disabled = true;
        b.textContent = "⏳ 渲染中...";
        const statusEl = $("#blurRenderStatus");
        if (statusEl) statusEl.textContent = `⏳ 正在合并并渲染动态模糊: ${t.name} ...`;
        try {
          const r = await api("/api/merger/merge_and_blur", "POST", {
            dir: t.dir,
            video_name: t.video_name,
            audio_codec: $("#merger_audio_codec").value,
            audio_bitrate: $("#merger_audio_bitrate").value,
            blur_params: collectBlurParamsFromUI(),
          });
          if ($("#blur_input_video")) $("#blur_input_video").value = r.merge.output;
          if (statusEl) statusEl.textContent = `✅ 渲染完成: ${r.blur.output} (${r.blur.size_mb} MB)`;
          toast(`✅ 合并 + 动态模糊完成！输出: ${r.blur.output} (${r.blur.size_mb} MB)`);
          scanTakes();
        } catch (e) {
          if (statusEl) statusEl.textContent = `❌ 失败: ${e.message}`;
          toast(e.message, "err");
          b.disabled = false;
          b.textContent = "✨ 合并+模糊";
        }
      });
    });

    $$(".take-blur-only").forEach((b) => {
      b.addEventListener("click", async () => {
        const t = state.takes[parseInt(b.dataset.idx, 10)];
        b.disabled = true;
        b.textContent = "⏳ 模糊中...";
        const statusEl = $("#blurRenderStatus");
        if ($("#blur_input_video")) $("#blur_input_video").value = t.output_path;
        if (statusEl) statusEl.textContent = `⏳ 正在使用 Blur 渲染: ${t.output_path} ...`;
        try {
          const r = await api("/api/blur/render", "POST", {
            input_video: t.output_path,
            blur_params: collectBlurParamsFromUI(),
          });
          if (statusEl) statusEl.textContent = `✅ 动态模糊完成: ${r.output} (${r.size_mb} MB)`;
          toast(`💨 动态模糊渲染完成: ${r.output} (${r.size_mb} MB)`);
          scanTakes();
        } catch (e) {
          if (statusEl) statusEl.textContent = `❌ 失败: ${e.message}`;
          toast(e.message, "err");
          b.disabled = false;
          b.textContent = "💨 加模糊";
        }
      });
    });
  } catch (e) {
    box.innerHTML = `<div class="muted small">扫描失败: ${e.message}</div>`;
  }
}

/* ---------------- Event Listeners ---------------- */
$("#resPreset").addEventListener("change", (e) => {
  if (e.target.value !== "custom") {
    const [w, h] = e.target.value.split("x");
    $("#launch_width").value = w;
    $("#launch_height").value = h;
  }
});

$("#btnOneClickSetup")?.addEventListener("click", async () => {
  const btn = $("#btnOneClickSetup");
  btn.disabled = true;
  btn.textContent = "⏳ 正在一键配置...";
  try {
    const cfg = collectConfigFromUI();
    const res = await api("/api/env/one_click_setup", "POST", cfg);
    toast(`✅ 一键配置完成！(${res.steps.length} 项全部就绪)`);
    await loadAll();
  } catch (e) {
    toast(e.message, "err");
  } finally {
    btn.disabled = false;
    btn.textContent = "🛠 一键配置环境";
  }
});

$("#btnRestoreCleanCS2")?.addEventListener("click", async () => {
  const btn = $("#btnRestoreCleanCS2");
  btn.disabled = true;
  btn.textContent = "⏳ 正在还原...";
  try {
    const res = await api("/api/env/restore_all", "POST", {});
    toast(`🛡 已一键还原纯净 CS2：${res.actions.join(" · ")}`);
    await loadAll();
  } catch (e) {
    toast(e.message, "err");
  } finally {
    btn.disabled = false;
    btn.textContent = "🛡 一键还原纯净";
  }
});

$("#btnAutoDetect").addEventListener("click", async () => {
  try {
    const res = await api("/api/config/autodetect", "POST", {});
    state.config = res.config;
    state.env = res.env;
    state.launchPlan = res.launch_plan;
    populateUIFromConfig();
    renderEnv();
    toast("已完成本机环境自动探测");
  } catch (e) {
    toast(e.message, "err");
  }
});

$("#btnLaunchCS2").addEventListener("click", async () => {
  try {
    const cfg = collectConfigFromUI();
    const res = await api("/api/launch/cs2", "POST", cfg);
    toast(
      `已通过 HLAE 启动 CS2 并自动加载录制 CFG (PID: ${res.pid})，关闭游戏后将自动还原个人设置与纯净 gameinfo.gi`
    );
  } catch (e) {
    toast(e.message, "err");
  }
});

$("#btnOpenRecordDir").addEventListener("click", () => {
  const dir = $("#path_record_dir").value.trim();
  api("/api/open_folder", "POST", { path: dir }).catch((e) => toast(e.message, "err"));
});

$("#btnCopyLaunchCmd").addEventListener("click", () => copyText($("#launchCmdPreview").textContent, "已复制启动命令"));
$("#btnCopyHlaeCfg").addEventListener("click", () => copyText($("#hlaeCfgPreview").textContent, "已复制 hlae.cfg"));

/* VPK Upload & Apply */
const dropzone = $("#vpkDropzone");
const vpkInput = $("#vpkFileInput");
dropzone.addEventListener("click", () => vpkInput.click());
dropzone.addEventListener("dragover", (e) => { e.preventDefault(); dropzone.classList.add("dragover"); });
dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
dropzone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropzone.classList.remove("dragover");
  if (e.dataTransfer.files?.length) uploadVpkFile(e.dataTransfer.files[0]);
});
vpkInput.addEventListener("change", () => {
  if (vpkInput.files?.length) uploadVpkFile(vpkInput.files[0]);
});

async function uploadVpkFile(file) {
  if (!file.name.toLowerCase().endsWith(".vpk")) {
    toast("仅支持 .vpk 文件", "err");
    return;
  }
  const reader = new FileReader();
  reader.onload = async () => {
    try {
      const b64 = reader.result.split(",")[1];
      const res = await api("/api/skins/upload", "POST", { filename: file.name, content_base64: b64 });
      state.vpks = res.vpks;
      if (!state.config.skins.enabled_vpks.includes(file.name)) {
        state.config.skins.enabled_vpks.push(file.name);
      }
      renderVpks();
      toast(`已导入 VPK: ${file.name}`);
    } catch (e) {
      toast(e.message, "err");
    }
  };
  reader.readAsDataURL(file);
}

$("#btnApplyVpks").addEventListener("click", async () => {
  try {
    const res = await api("/api/skins/apply", "POST", { enabled_vpks: state.config.skins.enabled_vpks });
    state.gameinfo = res.state;
    toast(`已挂载 ${res.copied.length} 个 VPK 到 CS2 gameinfo.gi`);
    await loadAll();
  } catch (e) {
    toast(e.message, "err");
  }
});

$("#btnRestoreGameinfo").addEventListener("click", async () => {
  try {
    const res = await api("/api/skins/restore", "POST", {});
    state.gameinfo = res.state;
    renderVpks();
    toast("已还原纯净 gameinfo.gi，可安全正常游戏！");
  } catch (e) {
    toast(e.message, "err");
  }
});

$("#btnAddDll").addEventListener("click", () => {
  const val = $("#newDllPath").value.trim();
  if (!val) return;
  state.config.launcher.custom_dlls = state.config.launcher.custom_dlls || [];
  if (!state.config.launcher.custom_dlls.includes(val)) {
    state.config.launcher.custom_dlls.push(val);
    $("#newDllPath").value = "";
    renderDllsAndProfiles();
  }
});

$("#btnLaunchCompanionNow").addEventListener("click", async () => {
  try {
    const exe = $("#launch_companion_exe").value.trim();
    const args = $("#launch_companion_args").value.trim();
    const res = await api("/api/launch/companion", "POST", { exe_path: exe, args });
    toast(`已启动外部换肤工具 (PID: ${res.pid})`);
  } catch (e) {
    toast(e.message, "err");
  }
});

$("#btnSaveSkinProfile").addEventListener("click", async () => {
  const name = $("#newProfileName").value.trim();
  if (!name) return toast("请输入方案名称", "err");
  const key = "p_" + Date.now();
  const cfg = collectConfigFromUI();
  cfg.skins.profiles[key] = {
    name,
    vpks: [...(cfg.skins.enabled_vpks || [])],
    custom_dlls: [...(cfg.launcher.custom_dlls || [])],
    companion_exe: cfg.launcher.companion_exe || "",
    loadout: structuredClone(cfg.skins.loadout || {}),
  };
  cfg.skins.active_profile = key;
  const res = await api("/api/config/save", "POST", cfg);
  state.config = res.config;
  $("#newProfileName").value = "";
  renderDllsAndProfiles();
  toast(`已保存换肤方案：${name}`);
});

/* ReShade Actions */
$("#rsRawToggle").addEventListener("change", (e) => {
  $("#rsVisualEditor").classList.toggle("hidden", e.target.checked);
  $("#rsRawEditor").classList.toggle("hidden", !e.target.checked);
});

$$(".vendor-btn").forEach((b) => {
  b.addEventListener("click", () => {
    const vendor = b.dataset.vendor;
    state.config.reshade.gpu_vendor = vendor;
    $$(".vendor-btn").forEach((x) => x.classList.toggle("active", x === b));
    toast(`已切换深度缓冲适配：${vendor.toUpperCase()}`);
  });
});

$("#btnNewReshadePreset").addEventListener("click", async () => {
  const name = prompt("请输入新 ReShade 预设文件名（例如 My_Movie.ini）：", "Custom_Movie.ini");
  if (!name) return;
  try {
    const base = state.activePreset || { preprocessor: {}, techniques: [], all_techniques: [], sections: {} };
    const res = await api("/api/reshade/save", "POST", { ...base, filename: name, save_raw: false });
    state.reshadePresets = res.presets;
    state.activePreset = res.preset;
    renderReshadeGallery();
    renderReshadeEditor();
    toast(`已新建预设: ${res.preset.filename}`);
  } catch (e) {
    toast(e.message, "err");
  }
});

$("#btnSaveReshade").addEventListener("click", async () => {
  if (!state.activePreset) return;
  try {
    const saveRaw = $("#rsRawToggle").checked;
    const payload = {
      ...state.activePreset,
      raw: $("#rsRawTextarea").value,
      save_raw: saveRaw,
    };
    const res = await api("/api/reshade/save", "POST", payload);
    state.reshadePresets = res.presets;
    state.activePreset = res.preset;
    renderReshadeGallery();
    renderReshadeEditor();
    toast(`已保存 ReShade 预设: ${res.preset.filename}`);
  } catch (e) {
    toast(e.message, "err");
  }
});

$("#btnDeleteReshade").addEventListener("click", async () => {
  if (!state.activePreset) return;
  if (!confirm(`确定删除 ReShade 预设 ${state.activePreset.filename} 吗？`)) return;
  try {
    const res = await api("/api/reshade/delete", "POST", { filename: state.activePreset.filename });
    state.reshadePresets = res.presets;
    state.activePreset = state.reshadePresets[0] || null;
    renderReshadeGallery();
    renderReshadeEditor();
    toast("已删除预设");
  } catch (e) {
    toast(e.message, "err");
  }
});

$("#btnApplyReshade").addEventListener("click", async () => {
  if (!state.activePreset) return;
  try {
    await api("/api/reshade/save", "POST", {
      ...state.activePreset,
      raw: $("#rsRawTextarea").value,
      save_raw: $("#rsRawToggle").checked,
    });
    const res = await api("/api/reshade/apply", "POST", {
      filename: state.activePreset.filename,
      gpu_vendor: state.config.reshade.gpu_vendor || "nvidia",
    });
    toast(`已应用 ReShade 预设到 CS2 (${res.gpu_vendor.toUpperCase()} 深度缓冲)`);
  } catch (e) {
    toast(e.message, "err");
  }
});

/* Recording & CFG */
$$("#encoderFilterPills .filter-pill").forEach((p) => {
  p.addEventListener("click", () => {
    state.encoderFilter = p.dataset.cat;
    $$("#encoderFilterPills .filter-pill").forEach((x) => x.classList.toggle("active", x === p));
    renderEncoders();
  });
});

$("#btnSyncCfg").addEventListener("click", async () => {
  try {
    const cfg = collectConfigFromUI();
    const res = await api("/api/cfg/sync", "POST", cfg);
    state.hlaePreview = res.hlae_preview;
    $("#hlaeCfgPreview").textContent = res.hlae_preview;
    toast(res.deployed_paths.length ? "已生成并同步到 CS2 cfg 目录！" : "已生成到本地仓库（未配置 CS2 目录）");
  } catch (e) {
    toast(e.message, "err");
  }
});

// Auto-sync CFG immediately whenever any setting in 「录制与编码」 changes
let autoSyncTimer = null;
function scheduleAutoSyncCfg() {
  clearTimeout(autoSyncTimer);
  const btn = $("#btnSyncCfg");
  if (btn) btn.textContent = "⏳ 同步中...";
  autoSyncTimer = setTimeout(async () => {
    try {
      const cfg = collectConfigFromUI();
      const res = await api("/api/cfg/sync", "POST", cfg);
      state.config = cfg;
      state.hlaePreview = res.hlae_preview;
      $("#hlaeCfgPreview").textContent = res.hlae_preview;
      if (btn) btn.textContent = "✅ 已实时生效";
      setTimeout(() => {
        if (btn && btn.textContent === "✅ 已实时生效") btn.textContent = "💾 生成并同步 CFG";
      }, 1800);
    } catch (e) {
      if (btn) btn.textContent = "💾 生成并同步 CFG";
      toast(`自动同步失败: ${e.message}`, "err");
    }
  }, 260);
}

[
  "#hlae_fps_select",
  "#hlae_fov",
  "#hlae_depth_val",
  "#hlae_stream_raw",
  "#hlae_stream_depth",
  "#hlae_stream_matte_entity",
  "#hlae_stream_matte_world",
  "#hlae_reshade_enabled",
  "#hlae_campath_enabled",
  "#hlae_record_campath",
  "#hlae_voice_enabled",
  "#hlae_radar_lock",
  "#hlae_radar_scale",
  "#hlae_observer_crosshair",
  "#hlae_bind_start",
  "#hlae_bind_end",
  "#hlae_enable_campath_binds",
].forEach((sel) => {
  const el = $(sel);
  if (!el) return;
  el.addEventListener("change", scheduleAutoSyncCfg);
  if (el.tagName === "INPUT" && (el.type === "number" || el.type === "text")) {
    el.addEventListener("input", scheduleAutoSyncCfg);
  }
});

/* Merger & Blur Actions */
$("#blur_amount")?.addEventListener("input", (e) => {
  const v = $("#blur_amount_val");
  if (v) v.textContent = Number(e.target.value).toFixed(2);
});

$("#btnRunBlurDirect")?.addEventListener("click", async () => {
  const inputPath = $("#blur_input_video")?.value.trim();
  if (!inputPath) return toast("请先填入要加动态模糊的视频路径，或在左侧点击「合并」/「加模糊」", "err");
  const btn = $("#btnRunBlurDirect");
  const statusEl = $("#blurRenderStatus");
  btn.disabled = true;
  btn.textContent = "⏳ 渲染中...";
  if (statusEl) statusEl.textContent = `⏳ 正在使用 Blur 渲染: ${inputPath} ...`;
  try {
    const r = await api("/api/blur/render", "POST", {
      input_video: inputPath,
      blur_params: collectBlurParamsFromUI(),
    });
    if (statusEl) statusEl.textContent = `✅ 渲染完成: ${r.output} (${r.size_mb} MB)`;
    toast(`💨 Blur 动态模糊渲染完成: ${r.output} (${r.size_mb} MB)`);
    scanTakes();
  } catch (e) {
    if (statusEl) statusEl.textContent = `❌ 失败: ${e.message}`;
    toast(e.message, "err");
  } finally {
    btn.disabled = false;
    btn.textContent = "💨 渲染动态模糊";
  }
});

$("#btnScanTakes").addEventListener("click", scanTakes);
$("#btnMergeAll").addEventListener("click", async () => {
  if (!state.takes.length) return toast("没有可合并的素材", "err");
  toast(`开始批量合并 ${state.takes.length} 个素材...`);
  try {
    const res = await api("/api/merger/merge_all", "POST", {
      takes: state.takes,
      audio_codec: $("#merger_audio_codec").value,
      audio_bitrate: $("#merger_audio_bitrate").value,
    });
    const okCount = res.results.filter((r) => r.ok).length;
    toast(`批量合并完成：成功 ${okCount}/${res.results.length}`);
    scanTakes();
  } catch (e) {
    toast(e.message, "err");
  }
});

/* ---------------- Unified CS2 Offline Demo Skin Studio ---------------- */
function getWearLabel(f) {
  if (f < 0.07) return { label: "崭新出厂 (FN)", short: "FN", color: "#0f8a82" };
  if (f < 0.15) return { label: "略有磨损 (MW)", short: "MW", color: "#65a30d" };
  if (f < 0.38) return { label: "久经沙场 (FT)", short: "FT", color: "#ca8a04" };
  if (f < 0.45) return { label: "破损不堪 (WW)", short: "WW", color: "#ea580c" };
  return { label: "战痕累累 (BS)", short: "BS", color: "#dc2626" };
}

$$("#skinSubTabs .seg-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const sub = btn.dataset.subtab;
    $$("#skinSubTabs .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
    $("#skin-subtab-demopatch").classList.toggle("hidden", sub !== "demopatch");
    $("#skin-subtab-vpk").classList.toggle("hidden", sub !== "vpk");
  });
});

function makeCleanSkinnedName(playTarget) {
  const base = (playTarget || "output").split("/").pop().replace(/(_skinned)+$/i, "");
  return `${base}_skinned.dem`;
}

function renderPatchDemoSelector() {
  const badge = $("#rewriterStatusBadge");
  if (badge) {
    const ok = !!state.rewriterStatus?.ready;
    badge.textContent = ok ? "离线引擎已就绪" : "引擎未就绪";
    badge.className = `badge ${ok ? "badge-ok" : "badge-accent"}`;
  }
  const sel = $("#patchDemoSelect");
  if (!sel) return;
  const demos = state.demos || [];
  const prev = sel.value;
  sel.innerHTML = demos.length
    ? demos.map((d) => `<option value="${d.full_path}">${d.name} (${d.size_mb} MB)</option>`).join("")
    : `<option value="">未发现 .dem 文件</option>`;
  if (demos.some((d) => d.full_path === prev)) sel.value = prev;
  const currentDemo = demos.find((d) => d.full_path === sel.value);
  if (currentDemo && !$("#patchOutputFilename").value) {
    $("#patchOutputFilename").value = makeCleanSkinnedName(currentDemo.play_target);
  }
}

function renderPatchPlayers() {
  const box = $("#patchPlayerList");
  const players = state.patchScan?.players || [];
  if (!players.length) {
    box.innerHTML = `<span class="muted small">未扫描到选手数据。</span>`;
    return;
  }
  box.innerHTML = players
    .map((p) => {
      const active = state.patchSelectedPlayer?.account_id === p.account_id;
      const queuedCount = state.patchQueue.filter((q) => q.playerObj.account_id === p.account_id).length;
      return `
      <button class="player-pill ${active ? "active" : ""}" data-acct="${p.account_id}">
        <span>${p.name || "Unknown"}</span>
        <span class="badge">${(p.teams || []).join("/") || "SPEC"} · ${p.items?.length || 0}</span>
        ${queuedCount ? `<span class="badge badge-ok">已改 ${queuedCount}</span>` : ""}
      </button>`;
    })
    .join("");

  $$("#patchPlayerList .player-pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      const acct = parseInt(btn.dataset.acct, 10);
      state.patchSelectedPlayer = players.find((p) => p.account_id === acct) || null;
      state.patchSelectedItem = state.patchSelectedPlayer?.items?.[0] || null;
      state.skinLimit = 60;
      renderPatchPlayers();
      renderPatchPlayerItems();
      populateGallerySubWeaponFilter();
      renderSkinCatalog();
      renderPatchExtras();
    });
  });
}

let patchItemKindFilter = "all";
$$("#patchItemKindPills .filter-pill").forEach((pill) => {
  pill.addEventListener("click", () => {
    patchItemKindFilter = pill.dataset.kind;
    $$("#patchItemKindPills .filter-pill").forEach((p) => p.classList.toggle("active", p === pill));
    renderPatchPlayerItems();
  });
});

function renderPatchPlayerItems() {
  const box = $("#patchPlayerItems");
  const p = state.patchSelectedPlayer;
  if (!p) {
    box.innerHTML = `<div class="muted small">扫描 Demo 并选择选手后，这里会展示该选手本局持有的全部装备卡片。</div>`;
    return;
  }
  const items = (p.items || []).filter((it) => patchItemKindFilter === "all" || it.kind === patchItemKindFilter);
  $("#patchPlayerItemsTitle").textContent = `② ${p.name} 的局内装备（共 ${p.items.length} 件）`;
  const kindLabels = { glove: "手套", knife: "刀具", weapon: "枪械" };

  if (!items.length) {
    box.innerHTML = `<div class="muted small">该分类下暂无装备。</div>`;
    return;
  }

  box.innerHTML = items
    .map((it) => {
      const realIdx = p.items.indexOf(it);
      const active = state.patchSelectedItem === it;
      const isQueued = state.patchQueue.some(
        (q) =>
          q.playerObj.account_id === p.account_id &&
          q.rule.entity.kind === it.kind &&
          q.rule.entity.class === it.class &&
          q.rule.entity.item_id.high === it.item_id.high &&
          q.rule.entity.item_id.low === it.item_id.low
      );
      const extras = [];
      if (it.stickers?.length) extras.push(`贴纸×${it.stickers.length}`);
      if (it.charm_id) extras.push("挂件");
      return `
      <div class="equip-card ${active ? "active" : ""}" data-idx="${realIdx}" style="--rarity:${it.rarity_color || "#94a3b8"}">
        <div class="equip-top">
          <span class="equip-weapon">${it.weapon_name}</span>
          <span class="badge ${isQueued ? "badge-ok" : ""}">${isQueued ? "✓ 已排队" : kindLabels[it.kind] || it.kind}</span>
        </div>
        <div class="equip-thumb">
          ${it.image ? `<img src="${it.image}" loading="lazy" alt="" />` : `<span class="skin-tile-mono">${it.weapon_name}</span>`}
        </div>
        <div class="equip-skin" title="${it.skin_name}">${it.skin_name}</div>
        <div class="skin-tile-meta">
          <span>${(it.teams || []).join("/") || "ANY"}</span>
          <span>${extras.length ? extras.join(" · ") : it.paint_kit ? `#${it.paint_kit}` : "原皮"}</span>
        </div>
      </div>`;
    })
    .join("");

  $$("#patchPlayerItems .equip-card").forEach((card) => {
    card.addEventListener("click", () => {
      state.patchSelectedItem = p.items[parseInt(card.dataset.idx, 10)] || null;
      state.skinLimit = 60;
      $("#galleryShowAllToggle").checked = false;
      renderPatchPlayerItems();
      populateGallerySubWeaponFilter();
      renderSkinCatalog();
      renderPatchExtras();
      // Auto-select first matching skin into preview
      const firstMatch = getFilteredSkins()[0];
      if (firstMatch) selectSkinForEditor(firstMatch);
    });
  });
}

function populateGallerySubWeaponFilter() {
  const sel = $("#gallerySubWeaponFilter");
  if (!sel) return;
  const it = state.patchSelectedItem;
  const showAll = $("#galleryShowAllToggle")?.checked;
  let weapons = state.skinCatalog.weapons || [];

  if (!showAll && it) {
    if (it.kind === "glove") {
      weapons = weapons.filter((w) => w.cat === "gloves");
      $("#galleryHeading").textContent = `③ 挑选目标手套皮肤（全系 8 种手套 · 94 款）`;
      $("#gallerySubHeading").textContent = `支持跨手套型号替换，无需同型号`;
    } else if (it.kind === "knife") {
      weapons = weapons.filter((w) => w.cat === "knives");
      const obsCount = Object.keys(state.patchScan?.knife_variants || {}).length;
      $("#galleryHeading").textContent = `③ 挑选目标刀具皮肤（全系 20 种刀 · 676 款）`;
      $("#gallerySubHeading").textContent = `当前 Demo 已捕获 ${obsCount} 种刀型模型（标记 ✨ 可跨刀型替换，其余可替换同刀型皮肤）`;
    } else {
      weapons = weapons.filter((w) => Number(w.defindex) === Number(it.definition_index));
      $("#galleryHeading").textContent = `③ 挑选 ${it.weapon_name} 目标皮肤`;
      $("#gallerySubHeading").textContent = `自动筛选 ${it.weapon_name} 专属皮肤；勾选右上角可浏览全库 2,226 款`;
    }
  } else {
    $("#galleryHeading").textContent = `③ 挑选目标皮肤（全量可视画廊）`;
    $("#gallerySubHeading").textContent = `浏览全部 ${state.skinCatalog.count || 0} 款 CS2 官方皮肤`;
  }

  sel.innerHTML =
    `<option value="all">全部适用型号 (${weapons.length})</option>` +
    weapons.map((w) => `<option value="${w.id}">${w.name}</option>`).join("");
  if (!showAll && it && it.kind === "knife") {
    const ownW = weapons.find((w) => Number(w.defindex) === Number(it.definition_index));
    if (ownW) sel.value = ownW.id;
  }
  state.skinWeapon = sel.value;
}

function getFilteredSkins() {
  const q = ($("#skinSearchInput")?.value || "").trim().toLowerCase();
  const showAll = $("#galleryShowAllToggle")?.checked;
  const it = state.patchSelectedItem;

  return (state.skinCatalog.skins || []).filter((s) => {
    if (!showAll && it) {
      if (it.kind === "glove" && s.cat !== "gloves") return false;
      if (it.kind === "knife" && s.cat !== "knives") return false;
      if (it.kind === "weapon" && Number(s.defindex) !== Number(it.definition_index)) return false;
    }
    if (state.skinWeapon && state.skinWeapon !== "all" && s.weapon_id !== state.skinWeapon) return false;
    if (q) {
      const hay = `${s.weapon_name} ${s.name} ${s.paint_index} ${s.weapon_id}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

function renderSkinCatalog() {
  const badge = $("#skinCatalogBadge");
  const srcText = state.skinCatalog.source === "online_cache" ? "全量官方库" : "内置精选库";
  if (badge) badge.textContent = `${srcText} · ${state.skinCatalog.count} 款`;

  const all = getFilteredSkins();
  const visible = all.slice(0, state.skinLimit);
  const grid = $("#skinCatalogGrid");
  const observedKnives = state.patchScan?.knife_variants || {};
  const it = state.patchSelectedItem;

  if (!visible.length) {
    grid.innerHTML = `<div class="muted small" style="grid-column: 1/-1; padding: 24px; text-align: center;">未找到匹配皮肤，可清空搜索词或勾选右上角「显示全库 2,226 款」。</div>`;
  } else {
    grid.innerHTML = visible
      .map((s) => {
        const isActive =
          state.selectedSkin &&
          state.selectedSkin.weapon_id === s.weapon_id &&
          state.selectedSkin.paint_index === s.paint_index;
        const canCrossKnife =
          it?.kind === "knife" &&
          Number(s.defindex) !== Number(it.definition_index) &&
          Boolean(observedKnives[String(s.defindex)]);
        return `
        <div class="skin-tile ${isActive ? "active" : ""}" style="--rarity:${s.rarity_color || "#eb4b4b"}" data-wid="${s.weapon_id}" data-paint="${s.paint_index}">
          ${canCrossKnife ? '<span class="skin-equipped-dot">✨ 可换模型</span>' : ""}
          <div class="skin-tile-thumb">
            ${s.image ? `<img src="${s.image}" loading="lazy" alt="" />` : `<span class="skin-tile-mono">${s.weapon_name}</span>`}
          </div>
          <div class="skin-tile-weapon">${s.weapon_name}</div>
          <div class="skin-tile-name" title="${s.name}">${s.name}</div>
          <div class="skin-tile-meta">
            <span>#${s.paint_index}</span>
            <span>${Number(s.min_float).toFixed(2)}–${Number(s.max_float).toFixed(2)}</span>
          </div>
        </div>`;
      })
      .join("");
  }

  $("#skinCatalogCount").textContent = `显示 ${visible.length} / 共 ${all.length} 款适用皮肤`;
  $("#btnLoadMoreSkins").classList.toggle("hidden", visible.length >= all.length);

  $$(".skin-tile").forEach((tile) => {
    tile.addEventListener("click", () => {
      const wid = tile.dataset.wid;
      const paint = parseInt(tile.dataset.paint, 10);
      const found = (state.skinCatalog.skins || []).find((x) => x.weapon_id === wid && x.paint_index === paint);
      if (found) selectSkinForEditor(found);
    });
  });
}

function selectSkinForEditor(skin) {
  const minF = Number(skin.min_float ?? 0);
  const maxF = Number(skin.max_float ?? 1);
  const defaultWear = Math.min(maxF, Math.max(minF, minF + (minF >= 0.06 ? 0.005 : 0.001)));

  state.selectedSkin = {
    weapon_id: skin.weapon_id,
    weapon_name: skin.weapon_name,
    defindex: Number(skin.defindex || 0),
    skin_name: skin.name || skin.skin_name || "Custom",
    paint_index: Number(skin.paint_index),
    wear: defaultWear,
    seed: Number(state.selectedSkin?.seed ?? 661),
    nametag: state.selectedSkin?.nametag || "",
    rarity_name: skin.rarity_name || "隐秘",
    rarity_color: skin.rarity_color || "#eb4b4b",
    min_float: minF,
    max_float: maxF,
    image: skin.image || "",
  };

  syncInspectorFromSelected();
  renderSkinCatalog();
}

function syncInspectorFromSelected() {
  const s = state.selectedSkin;
  if (!s) return;

  const unlock = $("#skinUnlockFloat").checked;
  const minF = unlock ? 0.000001 : Math.max(0.000001, s.min_float);
  const maxF = unlock ? 1 : s.max_float;
  s.wear = Math.min(maxF, Math.max(minF, Number(s.wear) || 0.001));

  $("#skinWearRange").min = String(minF);
  $("#skinWearRange").max = String(maxF);
  $("#skinWearRange").value = String(s.wear);
  $("#skinWearNumber").value = s.wear.toFixed(6);

  $("#skinSeedRange").value = String(s.seed);
  $("#skinSeedNumber").value = String(s.seed);
  $("#skinPaintIndex").value = String(s.paint_index);
  $("#skinNametag").value = s.nametag || "";

  updateSkinPreviewVisual();
}

function updateSkinPreviewVisual() {
  const s = state.selectedSkin;
  if (!s) return;
  const wInfo = getWearLabel(s.wear);
  const p = state.patchSelectedPlayer;
  const it = state.patchSelectedItem;

  $("#pvWeaponName").textContent = p && it ? `${p.name} · ${it.weapon_name} → ${s.weapon_name}` : s.weapon_name;
  $("#pvSkinName").textContent = s.skin_name;
  $("#pvPaintId").textContent = String(s.paint_index);
  $("#pvFloatText").textContent = Number(s.wear).toFixed(6);
  $("#pvSeedText").textContent = `#${s.seed}`;
  $("#pvSeedBadge").textContent = `#${s.seed}`;

  const rarityBadge = $("#pvRarityBadge");
  rarityBadge.textContent = s.rarity_name || "隐秘";
  rarityBadge.style.color = s.rarity_color;

  const wearBadge = $("#pvWearBadge");
  wearBadge.textContent = wInfo.label;
  wearBadge.style.color = wInfo.color;

  const nt = $("#pvNametagPreview");
  nt.classList.toggle("hidden", !s.nametag);
  if (s.nametag) nt.innerHTML = `标签 <strong>"${s.nametag}"</strong>`;

  $("#skinPreviewGlow").style.background = `radial-gradient(circle, ${s.rarity_color}55, transparent 70%)`;
  $("#floatPointer").style.left = `${Math.min(100, Math.max(0, s.wear * 100))}%`;

  const img = $("#pvImage");
  const fb = $("#pvFallback");
  if (s.image) {
    img.src = s.image;
    img.classList.remove("hidden");
    fb.classList.add("hidden");
  } else {
    img.classList.add("hidden");
    fb.textContent = s.weapon_name;
    fb.classList.remove("hidden");
  }
}

function renderPatchExtras() {
  const box = $("#patchExtrasBox");
  const stBox = $("#patchStickersEditor");
  const chBox = $("#patchCharmEditor");
  const it = state.patchSelectedItem;

  if (!it || ((!it.stickers || !it.stickers.length) && !it.charm_id)) {
    box.classList.add("hidden");
    stBox.innerHTML = "";
    chBox.innerHTML = "";
    return;
  }

  box.classList.remove("hidden");
  const popStickers = state.skinCatalog.popular_stickers || [];
  const popCharms = state.skinCatalog.popular_charms || [];

  if (it.stickers?.length) {
    stBox.innerHTML = it.stickers
      .map(
        (st) => `
        <div class="input-row">
          <span class="badge" style="min-width:92px;">贴纸槽 #${st.slot} (原#${st.sticker_id})</span>
          <select class="patch-sticker-sel" data-slot="${st.slot}" data-orig="${st.sticker_id}">
            <option value="">保持原贴纸 (#${st.sticker_id})</option>
            ${popStickers.map((ps) => `<option value="${ps.id}">${ps.name} (#${ps.id})</option>`).join("")}
          </select>
          <input type="number" class="patch-sticker-custom" data-slot="${st.slot}" placeholder="或填 ID" style="width:95px;flex:none;" />
        </div>`
      )
      .join("");
  } else {
    stBox.innerHTML = "";
  }

  if (it.charm_id) {
    chBox.innerHTML = `
      <div class="input-row">
        <span class="badge badge-accent" style="min-width:92px;">挂件 (原#${it.charm_id})</span>
        <select id="patchCharmSel" data-orig="${it.charm_id}">
          <option value="">保持原挂件 (#${it.charm_id})</option>
          ${popCharms.map((pc) => `<option value="${pc.id}">${pc.name} (#${pc.id})</option>`).join("")}
        </select>
        <input type="number" id="patchCharmCustom" placeholder="或填 ID" style="width:95px;flex:none;" />
      </div>`;
  } else {
    chBox.innerHTML = "";
  }
}

function renderSeedPresets() {
  const presets = state.skinCatalog.seed_presets || [];
  $("#seedQuickPills").innerHTML = presets
    .map((p) => `<button class="q-pill seed-q-pill" data-seed="${p.seed}" title="${p.label}">${p.label}</button>`)
    .join("");
  $$(".seed-q-pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (!state.selectedSkin) return;
      state.selectedSkin.seed = parseInt(btn.dataset.seed, 10);
      syncInspectorFromSelected();
    });
  });
}

function renderPatchQueue() {
  $("#patchQueueCount").textContent = String(state.patchQueue.length);
  const box = $("#patchQueueList");
  if (!state.patchQueue.length) {
    box.innerHTML = `<div class="muted small">暂未添加改写规则，选择装备和目标皮肤后点击「加入待改写队列」。</div>`;
    return;
  }
  box.innerHTML = state.patchQueue
    .map(
      (q, i) => `
      <div class="list-item">
        <div>
          <div class="list-item-title">${q.playerName} · ${q.targetLabel}</div>
          <div class="list-item-sub">磨损 ${Number(q.wear).toFixed(4)} · 模板 #${q.seed}${q.customName ? ` · 标签 "${q.customName}"` : ""}${q.extrasNote ? ` · ${q.extrasNote}` : ""}</div>
        </div>
        <button class="btn btn-sm btn-danger pq-del" data-idx="${i}">移除</button>
      </div>`
    )
    .join("");
  $$(".pq-del").forEach((b) => {
    b.addEventListener("click", () => {
      state.patchQueue.splice(parseInt(b.dataset.idx, 10), 1);
      renderPatchQueue();
      renderPatchPlayers();
      renderPatchPlayerItems();
    });
  });
}

// Unified Skin Studio Events
$("#patchDemoSelect")?.addEventListener("change", () => {
  const val = $("#patchDemoSelect").value;
  const d = (state.demos || []).find((x) => x.full_path === val);
  if (d) $("#patchOutputFilename").value = makeCleanSkinnedName(d.play_target);
});

$("#btnScanDemoSkins")?.addEventListener("click", async () => {
  const demoPath = $("#patchDemoSelect").value;
  if (!demoPath) return toast("请先选择一个 Demo", "err");
  const btn = $("#btnScanDemoSkins");
  btn.disabled = true;
  btn.textContent = "⏳ 扫描中...";
  try {
    const res = await api("/api/demos/skins/scan", "POST", { demo_path: demoPath });
    state.patchScan = res;
    state.patchSelectedPlayer = res.players?.[0] || null;
    state.patchSelectedItem = state.patchSelectedPlayer?.items?.[0] || null;
    state.patchQueue = [];
    state.skinLimit = 60;
    renderPatchPlayers();
    renderPatchPlayerItems();
    populateGallerySubWeaponFilter();
    renderSkinCatalog();
    renderPatchExtras();
    renderPatchQueue();
    const firstMatch = getFilteredSkins()[0];
    if (firstMatch) selectSkinForEditor(firstMatch);
    toast(`扫描完成！发现 ${res.players.length} 名选手，可自由改写全部装备`);
  } catch (e) {
    toast(e.message, "err");
  } finally {
    btn.disabled = false;
    btn.textContent = "🔍 扫描局内选手";
  }
});

$("#galleryShowAllToggle")?.addEventListener("change", () => {
  state.skinLimit = 60;
  populateGallerySubWeaponFilter();
  renderSkinCatalog();
});

$("#gallerySubWeaponFilter")?.addEventListener("change", (e) => {
  state.skinWeapon = e.target.value;
  state.skinLimit = 60;
  renderSkinCatalog();
});

$("#skinSearchInput")?.addEventListener("input", () => {
  state.skinLimit = 60;
  renderSkinCatalog();
});

$("#btnLoadMoreSkins")?.addEventListener("click", () => {
  state.skinLimit += 90;
  renderSkinCatalog();
});

$("#skinUnlockFloat")?.addEventListener("change", () => syncInspectorFromSelected());

$("#skinWearRange")?.addEventListener("input", (e) => {
  if (!state.selectedSkin) return;
  state.selectedSkin.wear = parseFloat(e.target.value);
  $("#skinWearNumber").value = state.selectedSkin.wear.toFixed(6);
  updateSkinPreviewVisual();
});

$("#skinWearNumber")?.addEventListener("input", (e) => {
  if (!state.selectedSkin) return;
  const v = Math.min(1, Math.max(0.000001, parseFloat(e.target.value) || 0.001));
  state.selectedSkin.wear = v;
  $("#skinWearRange").value = String(v);
  updateSkinPreviewVisual();
});

$$("#wearQuickPills .q-pill").forEach((b) => {
  b.addEventListener("click", () => {
    if (!state.selectedSkin) return;
    state.selectedSkin.wear = parseFloat(b.dataset.wear);
    syncInspectorFromSelected();
  });
});

$("#skinSeedRange")?.addEventListener("input", (e) => {
  if (!state.selectedSkin) return;
  state.selectedSkin.seed = parseInt(e.target.value, 10) || 0;
  $("#skinSeedNumber").value = String(state.selectedSkin.seed);
  updateSkinPreviewVisual();
});

$("#skinSeedNumber")?.addEventListener("input", (e) => {
  if (!state.selectedSkin) return;
  const v = Math.min(1000, Math.max(0, parseInt(e.target.value, 10) || 0));
  state.selectedSkin.seed = v;
  $("#skinSeedRange").value = String(v);
  updateSkinPreviewVisual();
});

$("#btnRandomSeed")?.addEventListener("click", () => {
  if (!state.selectedSkin) return;
  state.selectedSkin.seed = Math.floor(Math.random() * 1001);
  syncInspectorFromSelected();
});

$("#skinPaintIndex")?.addEventListener("input", (e) => {
  if (!state.selectedSkin) return;
  state.selectedSkin.paint_index = parseInt(e.target.value, 10) || 0;
  updateSkinPreviewVisual();
});

$("#skinNametag")?.addEventListener("input", (e) => {
  if (!state.selectedSkin) return;
  state.selectedSkin.nametag = e.target.value;
  updateSkinPreviewVisual();
});

$("#btnCopyGenCmd")?.addEventListener("click", () => {
  const s = state.selectedSkin;
  if (!s) return toast("请先选择一款皮肤", "err");
  const cmd = `!gen ${s.defindex} ${s.paint_index} ${s.seed} ${Number(s.wear).toFixed(6)}`;
  copyText(cmd, `已复制: ${cmd}`);
});

$("#btnAddPatchRule")?.addEventListener("click", () => {
  const p = state.patchSelectedPlayer;
  const it = state.patchSelectedItem;
  const s = state.selectedSkin;
  if (!p || !it) return toast("请先扫描 Demo 并选择一名选手和一件装备", "err");
  if (!s) return toast("请在左侧画廊选择目标皮肤", "err");

  const newDef = Number(s.defindex);
  const newPaint = Number(s.paint_index);
  const wear = Math.max(0.000001, Number(s.wear) || 0.001);
  const seed = Number(s.seed) || 0;
  const customName = (s.nametag || "").trim();

  const isVanilla = it.item_id.high === 0 && it.item_id.low === 0;
  const replacement = {
    paint_kit: newPaint,
    pattern_seed: seed,
    wear: wear,
  };
  if (customName) replacement.custom_name = customName;

  if (it.kind === "glove") {
    replacement.definition_index = newDef;
  } else if (it.kind === "weapon") {
    if (isVanilla) replacement.definition_index = it.definition_index;
  } else if (it.kind === "knife") {
    const kvMap = state.patchScan?.knife_variants || {};
    let chosenDef = newDef;
    let kv = kvMap[String(chosenDef)];
    if (!kv || !kv.observed_in_demo) {
      const safeNames = Object.entries(kvMap)
        .filter(([k, v]) => v.observed_in_demo && k !== "42" && k !== "59")
        .map(([k]) => {
          const w = (state.skinCatalog?.weapons || []).find((x) => String(x.defindex) === k);
          return w ? w.name : `#${k}`;
        });
      const safeHint = safeNames.length ? safeNames.join("、") : "仅原刀型";
      const keepOrig = window.confirm(
        `⚠️ 防崩溃提醒：当前 Demo 整局没人带「${skin.weapon_name}」，CS2 未预加载该刀型的骨骼动画 (.vnmskel)，强行改写会导致游戏回放闪退崩溃！\n\n` +
          `本局安全可换刀型（100% 不崩溃）：${safeHint}\n\n` +
          `• 点击「确定」：自动保留原刀型，仅替换为你选的皮肤「${skin.name}」（安全不崩）\n` +
          `• 点击「取消」：返回重新挑选本局已预加载的刀型`
      );
      if (!keepOrig) return;
      chosenDef = it.definition_index;
      kv = kvMap[String(chosenDef)];
    }
    if (!kv) {
      return toast("未找到目标刀型模型映射", "err");
    }
    replacement.definition_index = chosenDef;
    replacement.knife_variant = {
      subclass_token: kv.subclass_token,
      model_resource_handle: kv.model_resource_handle,
      mapping_source: kv.mapping_source || { kind: "observed_in_input" },
    };
  }

  // Collect sticker & charm replacements if present (only on existing non-vanilla weapons)
  const stickers = [];
  if (!isVanilla && it.kind === "weapon") {
    $$(".patch-sticker-sel").forEach((sel) => {
      const slot = parseInt(sel.dataset.slot, 10);
      const orig = parseInt(sel.dataset.orig, 10);
      const customInp = $(`.patch-sticker-custom[data-slot="${slot}"]`);
      const chosen = parseInt(customInp?.value || sel.value, 10);
      if (chosen > 0) {
        stickers.push({ slot, sticker_id: chosen, expected_current_id: orig });
      }
    });
    if (stickers.length) replacement.stickers = stickers;

    const charmSel = $("#patchCharmSel");
    if (charmSel) {
      const origCharm = parseInt(charmSel.dataset.orig, 10);
      const chosenCharm = parseInt($("#patchCharmCustom")?.value || charmSel.value, 10);
      if (chosenCharm > 0) {
        replacement.charm = { charm_id: chosenCharm, expected_current_id: origCharm };
      }
    }
  }

  const rule = {
    id: `rule_${p.account_id}_${it.kind}_${it.definition_index}_${Date.now()}`,
    player: `p_${p.account_id}`,
    team: it.teams?.length === 1 ? it.teams[0] : "ANY",
    entity: {
      kind: it.kind,
      class: it.class,
      item_id: it.item_id,
      ...(isVanilla ? { source_definition_index: it.definition_index } : {}),
    },
    replacement,
    ...(isVanilla ? { missing_fields: { econ: "materialize" } } : {}),
  };

  // Replace existing queue rule for same player + entity if already queued
  state.patchQueue = state.patchQueue.filter(
    (q) =>
      !(
        q.playerObj.account_id === p.account_id &&
        q.rule.entity.kind === it.kind &&
        q.rule.entity.class === it.class &&
        q.rule.entity.item_id.high === it.item_id.high &&
        q.rule.entity.item_id.low === it.item_id.low
      )
  );

  const extrasParts = [];
  if (stickers.length) extrasParts.push(`贴纸×${stickers.length}`);
  if (replacement.charm) extrasParts.push(`挂件#${replacement.charm.charm_id}`);

  state.patchQueue.push({
    playerObj: {
      id: `p_${p.account_id}`,
      account_id: p.account_id,
      steam_id64: p.steam_id64,
      name_hint: p.name,
    },
    playerName: p.name,
    targetLabel: `${s.weapon_name} | ${s.skin_name}`,
    wear,
    seed,
    customName,
    extrasNote: extrasParts.join(" · "),
    rule,
  });

  renderPatchQueue();
  renderPatchPlayers();
  renderPatchPlayerItems();
  toast(`已加入改写队列: ${p.name} → ${s.weapon_name} | ${s.skin_name}`);
});

$("#btnClearPatchQueue")?.addEventListener("click", () => {
  state.patchQueue = [];
  renderPatchQueue();
  renderPatchPlayers();
  renderPatchPlayerItems();
});

$("#btnRunDemoRewrite")?.addEventListener("click", async () => {
  if (!state.patchScan?.demo_path) return toast("请先扫描一个 Demo", "err");
  if (!state.patchQueue.length) return toast("待写入队列为空，请先添加至少 1 条皮肤改写", "err");
  const btn = $("#btnRunDemoRewrite");
  btn.disabled = true;
  btn.textContent = "⏳ 正在离线改写 .dem...";
  try {
    const playerMap = new Map();
    state.patchQueue.forEach((q) => playerMap.set(q.playerObj.id, q.playerObj));
    const res = await api("/api/demos/skins/rewrite", "POST", {
      demo_path: state.patchScan.demo_path,
      output_filename: $("#patchOutputFilename").value.trim(),
      players: Array.from(playerMap.values()),
      rewrites: state.patchQueue.map((q) => q.rule),
    });
    state.demos = res.demos || state.demos;
    renderDemos();
    renderPatchDemoSelector();
    const rb = $("#patchResultBox");
    rb.classList.remove("hidden");
    rb.innerHTML = `
      <div class="alert-banner alert-success">
        <div class="row-between">
          <div>✅ 换肤 Demo 已生成：<strong>${res.output_name}</strong> (${res.size_mb} MB)</div>
          <button class="btn btn-sm btn-primary" id="btnPlayRewrittenDemo">▶ 立即用 HLAE 播放</button>
        </div>
      </div>`;
    $("#btnPlayRewrittenDemo").addEventListener("click", async () => {
      try {
        const lr = await api("/api/demos/launch", "POST", { demo: res.play_target, auto_exec: true });
        toast(`已通过 HLAE 启动 CS2 播放换肤 Demo (PID: ${lr.pid})`);
      } catch (e) {
        toast(e.message, "err");
      }
    });
    toast(`换肤 Demo 生成成功: ${res.output_name}`);
  } catch (e) {
    toast(e.message, "err");
  } finally {
    btn.disabled = false;
    btn.textContent = "⚡ 生成换肤 Demo";
  }
});

$("#btnSyncSkinCatalog")?.addEventListener("click", async () => {
  const btn = $("#btnSyncSkinCatalog");
  btn.disabled = true;
  btn.textContent = "⏳ 正在拉取全量皮肤库...";
  try {
    const res = await api("/api/skins/catalog/sync", "POST", {});
    state.skinCatalog = res;
    populateGallerySubWeaponFilter();
    renderSkinCatalog();
    toast(`同步成功！已缓存 ${res.count} 款官方 CS2 全量皮肤`);
  } catch (e) {
    toast(e.message, "err");
  } finally {
    btn.disabled = false;
    btn.textContent = "🔄 同步全量皮肤库";
  }
});

/* ---------------- Demo Manager ---------------- */
const selectedDemoPaths = new Set();

function getFilteredDemos() {
  const q = ($("#demoSearchInput")?.value || "").trim().toLowerCase();
  return (state.demos || []).filter((d) => {
    if (!q) return true;
    return `${d.name} ${d.map_name} ${d.alias}`.toLowerCase().includes(q);
  });
}

function updateDemoSelectionSummary() {
  const all = state.demos || [];
  const totalMb = all.reduce((s, d) => s + (d.size_mb || 0), 0);
  const summary = $("#demoStatsSummary");
  if (summary) {
    summary.textContent = `共 ${all.length} 个 Demo · 总占用 ${(totalMb / 1024).toFixed(2)} GB (${totalMb.toFixed(1)} MB)`;
  }

  const validPaths = new Set(all.map((d) => d.full_path));
  for (const p of Array.from(selectedDemoPaths)) {
    if (!validPaths.has(p)) selectedDemoPaths.delete(p);
  }

  let selCount = 0;
  let selMb = 0;
  all.forEach((d) => {
    if (selectedDemoPaths.has(d.full_path)) {
      selCount++;
      selMb += d.size_mb || 0;
    }
  });
  const info = $("#demoSelectedInfo");
  if (info) info.textContent = `已选 ${selCount} 个 (${selMb.toFixed(1)} MB)`;
  const delBtn = $("#btnDemoBatchDelete");
  if (delBtn) delBtn.disabled = selCount === 0;
}

async function deleteDemosByPaths(paths) {
  if (!paths.length) return;
  const names = paths.map((p) => p.split(/[\\/]/).pop());
  const preview = names.slice(0, 5).join("\n") + (names.length > 5 ? `\n...等共 ${names.length} 个文件` : "");
  if (!window.confirm(`确定要永久删除以下 ${paths.length} 个 Demo 文件吗？\n\n${preview}`)) {
    return;
  }
  try {
    const res = await api("/api/demos/delete", "POST", { paths });
    paths.forEach((p) => selectedDemoPaths.delete(p));
    state.demos = res.demos || [];
    renderDemos();
    renderPatchDemoSelector();
    toast(`🗑 已删除 ${res.deleted_count} 个 Demo，释放空间 ${res.freed_mb} MB`);
    if (res.errors?.length) {
      toast(`部分删除失败: ${res.errors[0]}`, "err");
    }
  } catch (e) {
    toast(e.message, "err");
  }
}

function renderDemos() {
  const list = getFilteredDemos();
  const box = $("#demoList");
  if (!box) return;
  updateDemoSelectionSummary();
  if (!list.length) {
    box.innerHTML = `<div class="muted small">未在 CS2 的 <code>game/csgo/</code> 目录找到 .dem 文件，可在上方粘贴外部路径零拷贝挂载。</div>`;
    return;
  }
  const autoExec = $("#demoAutoExecCfg")?.checked ? "1" : "0";
  box.innerHTML = list
    .map((d) => {
      const launchHref = `/api/demos/launch?demo=${encodeURIComponent(d.play_target)}&exec=${autoExec}`;
      const checked = selectedDemoPaths.has(d.full_path) ? "checked" : "";
      const isSkinned = d.name.toLowerCase().includes("_skinned");
      return `
      <div class="list-item">
        <div class="list-item-left" style="flex:1; min-width:0;">
          <input type="checkbox" class="demo-select-chk" data-path="${d.full_path.replace(/"/g, "&quot;")}" ${checked} style="width:16px;height:16px;accent-color:var(--accent);cursor:pointer;flex-shrink:0;" />
          <span class="badge badge-accent" style="font-family:var(--font-mono);">${d.alias}</span>
          <div style="min-width:0;">
            <div class="list-item-title">
              <a href="${launchHref}" class="demo-launch-link" data-target="${d.play_target}" title="点击直接通过 HLAE 启动 CS2 并播放此 Demo">${d.name}</a>
              ${d.map_name ? `<span class="badge badge-cyan">${d.map_name}</span>` : ""}
              ${isSkinned ? '<span class="badge badge-ok">换肤版</span>' : ""}
              ${d.is_link ? '<span class="badge">链接</span>' : ""}
            </div>
            <div class="list-item-sub">${d.size_mb} MB · ${d.mtime_str} · 位置: ${d.folder} · 指令: <code>${d.play_cmd}</code></div>
          </div>
        </div>
        <div class="btn-group">
          <button class="btn btn-sm btn-ghost demo-copy" data-cmd="${d.play_cmd.replace(/"/g, "&quot;")}">📋 复制</button>
          <button class="btn btn-sm btn-primary demo-play" data-target="${d.play_target}">▶ 播放</button>
          <button class="btn btn-sm btn-ghost demo-del-one" data-path="${d.full_path.replace(/"/g, "&quot;")}" title="删除此 Demo">🗑</button>
        </div>
      </div>`;
    })
    .join("");

  $$(".demo-select-chk").forEach((chk) => {
    chk.addEventListener("change", () => {
      if (chk.checked) selectedDemoPaths.add(chk.dataset.path);
      else selectedDemoPaths.delete(chk.dataset.path);
      updateDemoSelectionSummary();
    });
  });

  $$(".demo-copy").forEach((b) => {
    b.addEventListener("click", () => copyText(b.dataset.cmd, `已复制: ${b.dataset.cmd}`));
  });

  $$(".demo-del-one").forEach((b) => {
    b.addEventListener("click", () => deleteDemosByPaths([b.dataset.path]));
  });

  const launchDemo = async (target) => {
    try {
      const res = await api("/api/demos/launch", "POST", {
        demo: target,
        auto_exec: $("#demoAutoExecCfg")?.checked ?? true,
      });
      toast(`已通过 HLAE 启动 CS2 并加载 Demo: ${target} (PID: ${res.pid})`);
    } catch (e) {
      toast(e.message, "err");
    }
  };

  $$(".demo-play").forEach((b) => {
    b.addEventListener("click", () => launchDemo(b.dataset.target));
  });

  $$(".demo-launch-link").forEach((a) => {
    a.addEventListener("click", (e) => {
      e.preventDefault();
      launchDemo(a.dataset.target);
    });
  });
}

$("#btnDemoSelectAll")?.addEventListener("click", () => {
  getFilteredDemos().forEach((d) => selectedDemoPaths.add(d.full_path));
  renderDemos();
});

$("#btnDemoSelectNone")?.addEventListener("click", () => {
  selectedDemoPaths.clear();
  renderDemos();
});

$("#btnDemoSelectSkinned")?.addEventListener("click", () => {
  selectedDemoPaths.clear();
  getFilteredDemos()
    .filter((d) => d.name.toLowerCase().includes("_skinned"))
    .forEach((d) => selectedDemoPaths.add(d.full_path));
  renderDemos();
});

$("#btnDemoBatchDelete")?.addEventListener("click", () => {
  deleteDemosByPaths(Array.from(selectedDemoPaths));
});

async function refreshDemos() {
  try {
    const res = await api("/api/demos");
    state.demos = res.demos || [];
    renderDemos();
  } catch (e) {
    toast(e.message, "err");
  }
}

$("#demoSearchInput")?.addEventListener("input", renderDemos);
$("#demoAutoExecCfg")?.addEventListener("change", renderDemos);
$("#btnRefreshDemos")?.addEventListener("click", async () => {
  await refreshDemos();
  toast(`已刷新，共发现 ${state.demos.length} 个 Demo`);
});
$("#btnOpenCsgoDir")?.addEventListener("click", () => {
  const cs2 = state.config?.paths?.cs2_dir;
  if (!cs2) return toast("请先配置 CS2 目录", "err");
  api("/api/open_folder", "POST", { path: `${cs2}\\game\\csgo` }).catch((e) => toast(e.message, "err"));
});
$("#btnLinkExternalDemo")?.addEventListener("click", async () => {
  const src = $("#externalDemoPath").value.trim();
  if (!src) return toast("请输入外部 .dem 文件路径", "err");
  try {
    const res = await api("/api/demos/link", "POST", { source_path: src });
    state.demos = res.demos || [];
    $("#externalDemoPath").value = "";
    renderDemos();
    toast(`已挂载 Demo (${res.mode}) 到 CS2 csgo 目录`);
  } catch (e) {
    toast(e.message, "err");
  }
});

/* ---------------- Initial Load ---------------- */
async function loadAll() {
  try {
    const [data, catData] = await Promise.all([api("/api/state"), api("/api/skins/catalog")]);
    state.config = data.config;
    state.env = data.env;
    state.vpks = data.vpks;
    state.demos = data.demos || [];
    state.rewriterStatus = data.rewriter_status || null;
    state.blurStatus = data.blur_status || null;
    state.gameinfo = data.gameinfo;
    state.reshadePresets = data.reshade_presets;
    state.launchPlan = data.launch_plan;
    state.hlaePreview = data.hlae_preview;
    state.skinCatalog = catData;

    const targetName = state.config.reshade.active_preset;
    state.activePreset =
      structuredClone(state.reshadePresets.find((p) => p.filename === targetName) || state.reshadePresets[0] || null);

    populateUIFromConfig();
    renderEnv();
    renderDemos();
    renderPatchDemoSelector();
    renderVpks();
    renderDllsAndProfiles();
    populateGallerySubWeaponFilter();
    renderSeedPresets();
    if (!state.selectedSkin && state.skinCatalog.skins?.length) {
      selectSkinForEditor(state.skinCatalog.skins[0]);
    } else {
      renderSkinCatalog();
    }
    renderReshadeGallery();
    renderReshadeEditor();
    renderEncoders();
    renderBlurStudio();
    renderCheatsheet();
    const urlTab = new URLSearchParams(window.location.search).get("tab");
    if (urlTab) {
      const targetBtn = $(`#navList .nav-item[data-tab="${urlTab}"]`);
      if (targetBtn) targetBtn.click();
    }
  } catch (e) {
    toast(`加载工作台状态失败: ${e.message}`, "err");
  }
}

loadAll();
