<div align="center">

# 🎬 CS2 Edit Studio (CS2 HLAE 录片工作台)

**零依赖 · 零冲突 · 一站式 Counter-Strike 2 高画质 Fragmovie 录片、离线换肤、ReShade 调色与 Blur 动态模糊工作台**

[![GitHub Repo](https://img.shields.io/badge/GitHub-CS2__Edit__Studo-6d5dfc?style=for-the-badge&logo=github)](https://github.com/Bad0RANG3/CS2_Edit_Studo)
[![Python](https://img.shields.io/badge/Python-3.8%2B%20(Zero%20Pip)-4ecdc4?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Engine](https://img.shields.io/badge/Demo%20Rewriter-Rust%20Offline-ff6b6b?style=for-the-badge&logo=rust&logoColor=white)](#2-demo-离线换肤工坊0-注入真生效)
[![UI](https://img.shields.io/badge/UI-Neumorphism%20Web-8b7dff?style=for-the-badge)](#界面预览)

<br/>

![总览与一键启动](docs/screenshots/01_dashboard.png)

</div>

---

## ✨ 核心特性一览

| 模块 | 核心能力 |
| :--- | :--- |
| **🛠 全集成项目内一键配置 & 🛡 纯净还原** | HLAE / FFmpeg / ReShade / Blur / 录制素材 **全部统一集成在本项目 `tools/` 与 `records/` 目录内**，不散落系统各处；自动备份个人键位/雷达 (`userdata/*/730/local/cfg`) 与 `gameinfo.gi`，关闭 CS2 自动还原，也可随时一键还原纯净打官匹。 |
| **📦 Demo 批量管理与清理** | 自动统计所有 Demo 总占用空间，支持多选、全选、**一键只选换肤版 (`*_skinned.dem`)** 与批量安全删除，释放硬盘空间并同步刷新游戏内 `demos_quick.cfg`。 |
| **🎨 Demo 离线换肤工坊 (0 注入)** | 基于 Rust Source 2 实体改写引擎，**跨版本词条模糊匹配**不同时期 CS2 Demo；内置 **2,226+ 款官方全量皮肤**（枪械 / 20 种刀具 / 8 类手套），支持 6 位小数精确磨损、0–1000 模板种子、自定义名称标签、贴纸与挂件、CT/T 双阵营手套同时改写，**0 内存注入 / 0 VAC 风险**。 |
| **✨ ReShade 电影级画面 + 作者私货** | 内置 **6 套 CS2 录片预设**（含 **🔥 作者自调私货 `00_Bad0RANG3_CS2_SSR.ini`** 屏幕空间反射 + 鲜活色彩），支持可视化参数调节、NVIDIA/AMD 深度缓冲一键适配、`ReShade_advancedfx` 自动联动与官匹自动安全停用 (`dxgi.dll → dxgi.dll.disabled`)。 |
| **🎬 纯净 POV 录制 & 编码预设** | 集成 **Purp1e v2.6e** 全系列 FFmpeg 编码预设（NVENC / AV1 / x264 / ProRes / TGA），修改参数**实时自动同步** `hlae.cfg`；内置纯净 POV 方案（自动隐藏底部观战提示 `hide_spec_hints.vpk`、隐藏右上角 `实况回放` 提示、雷达仅显队友、完整保留击杀提示）。 |
| **🎞️ 音视频合并 + Blur 动态模糊** | 自动扫描录制目录 `raw.mp4 + audio.wav`，支持无损音视频合并与 **集成 `f0e/blur` (`blur-cli.exe`)** 一键添加丝滑动态模糊（模糊强度、输出帧率、8 种权重曲线、SVP/RIFE 补帧、GPU 硬编、变速与色彩微调），直接输出剪辑就绪成片 `*_blur.mp4`。 |
| **⚡ 零外部依赖** | 后端纯 Python 标准库实现（无需 `pip install`），前端采用全新 **Neumorphism 新拟态美学 UI**，双击 `start_workbench.bat` 秒开即用。 |

---

## 📸 界面预览

### 1. 总览与一键启动（零冲突防护）
> 顶栏一键完成环境配置、纯净还原与 HLAE 离线启动，自动管理个人配置备份与 ReShade 启停状态。

![总览与一键启动](docs/screenshots/01_dashboard.png)

### 2. Demo 离线换肤工坊（0 注入真生效）
> 跨版本 CS2 Demo 实体扫描 + 2,226 款官方中文皮肤画廊，支持枪械 / 刀 / 双阵营手套精确磨损、模板与名称标签离线改写。

![Demo 离线换肤工坊](docs/screenshots/02_skins.png)

### 3. ReShade 画面重塑（含作者私货 SSR 预设）
> 可视化切换 Shader 管线、微调参数与源码编辑，内置作者自调 **`00_Bad0RANG3_CS2_SSR.ini`**（`qUINT_ssr` 屏幕空间高光反射 + `Colourfulness` 鲜活通透色彩）。

![ReShade 画面重塑](docs/screenshots/03_reshade.png)

### 4. 录制与编码配置（实时自动生效）
> 可视化调节采集帧率（60–960 FPS）、FOV、Depth 深度通道、Matte 抠像通道、雷达与快捷键，点击即切 Purp1e v2.6e 编码预设。

![录制与编码配置](docs/screenshots/04_recording.png)

### 5. 音视频合并 & Blur 动态模糊（剪辑直出）
> 合并完 `raw.mp4 + audio.wav` 后可直接微调 Blur 动态模糊参数（支持 4 套剪辑快捷预设、8 种权重曲线、GPU 硬件加速），一键输出 `output_blur.mp4` 拖进 PR / AE / 剪映。

![音视频合并与 Blur 动态模糊](docs/screenshots/05_merger_blur.png)

### 6. Demo 批量管理与一键清理
> 自动统计硬盘占用，支持搜索、零拷贝挂载外部 `.dem`、一键只选换肤版 (`*_skinned.dem`) 与安全批量删除。

![Demo 批量管理与清理](docs/screenshots/06_demos_batch.png)

---

## 🔥 作者私货 ReShade 预设说明

仓库 [`presets/reshade/00_Bad0RANG3_CS2_SSR.ini`](presets/reshade/00_Bad0RANG3_CS2_SSR.ini) 收录了作者自用精调预设 **「作者私货 · CS2 SSR 质感反射」**：

- **`SSR@qUINT_ssr.fx`**：精调屏幕空间反射参数（`SSR_REFLECTION_INTENSITY=1.0`, `SSR_FRESNEL_EXP=5.0`, `SSR_ACCEPT_RANGE=2.5`, `SSR_RAY_INC=1.6`），让 CS2 地图地面与武器金属表面呈现电影级高光反射。
- **`Colourfulness@Colourfulness.fx`**：`colourfulness=0.64`, `lim_luma=0.72`，在不爆高光的前提下显著提升画面通透度与皮肤发色质感。
- **深度缓冲预适配**：已内置 CS2 对数深度线性化配置（`FAR_PLANE=256`, `LOGARITHMIC=1`），在工作台「ReShade 画面」页一键点击即可应用到 CS2。

---

## 🧭 完整录片工作流

```mermaid
flowchart LR
    A["1. 双击 start_workbench.bat"] --> B["2. 点击「🛠 一键配置环境」<br/>自动备份个人 CS2 设置"]
    B --> C["3. 换肤工坊离线改写 .dem<br/>(0 注入 · 跨版本兼容)"]
    C --> D["4. 选择 ReShade 预设<br/>(推荐作者私货 SSR)"]
    D --> E["5. 点击「🚀 HLAE 启动 CS2」<br/>自动加载 CFG 与 Demo"]
    E --> F["6. 游戏内录制<br/>↑ 开始 / ↓ 停止"]
    F --> G["7. 合并 & Blur 动态模糊<br/>一键直出 *_blur.mp4"]
    E -. "关闭 CS2 自动触发" .-> H["🛡 自动还原个人设置<br/>+ 纯净 gameinfo.gi + 停用 ReShade"]
```

---

## 🚀 快速上手

### 1. 克隆仓库
```bash
git clone https://github.com/Bad0RANG3/CS2_Edit_Studo.git
cd CS2_Edit_Studo
```

### 2. 环境准备（真·零手动安装）
- **仅需 Python 3.8+**（Windows 安装时勾选 `Add Python to PATH`，无需 `pip install` 任何依赖）
- **HLAE / FFmpeg / ReShade (Full Add-on) / `ReShade_advancedfx` / SweetFX & qUINT 着色器 / Blur (`blur-cli.exe`)** —— **全部由工作台「🛠 一键配置环境」自动检测并一键下载安装集成，彻底告别繁琐的手动找包与配置！**

### 3. 一键傻瓜式启动
直接在资源管理器中双击根目录的：
```text
start_workbench.bat
```
浏览器会自动打开 `http://127.0.0.1:17890/`：
1. **点击顶栏「🛠 一键配置环境」**：自动补齐 HLAE + FFmpeg + ReShade + 着色器库 + Blur 动态模糊引擎，备份个人 CS2 设置，并默认应用作者私货 `00_Bad0RANG3_CS2_SSR.ini` 与纯净 POV 配置。
2. **需要换肤时**切到 **「换肤工坊」** 扫描 `.dem` 局内选手并生成 `*_skinned.dem`。
3. **点击顶栏「🚀 HLAE 启动 CS2」** 或在 **「Demo 管理」** 中点击任意 Demo 一键进游戏录制（`↑` 开始 / `↓` 停止）。
4. **录制完成后**切到 **「合并 & 动态模糊」** 一键合并并直出带动态模糊的剪辑成片 `*_blur.mp4`。
5. **日常打官匹前**关闭 CS2 会自动还原个人设置，或随时手动点一下顶栏 **「🛡 一键还原纯净」** 即可安心通过 Steam 正常游戏。

---

## 🛡 零冲突与安全机制

- **强制 `-insecure` 启动**：通过工作台拉起的 HLAE 默认携带 `-insecure +sv_lan 1`，仅供离线播放与录制 Demo。
- **个人设置自动保护**：首次配置或启动前自动备份 Steam `userdata/*/730/local/cfg/cs2_user_*.vcfg` 与原版 `gameinfo.gi` 至 `backups/`。
- **ReShade 智能停用**：还原纯净时自动将 `dxgi.dll` 重命名为 `dxgi.dll.disabled`（不删文件，下次录 Demo 时自动激活），彻底避免与官匹/平台反作弊冲突。

---

## 📁 目录结构

```text
CS2_Edit_Studo/
├── start_workbench.bat              # 一键启动工作台 (Windows CRLF)
├── merge.bat                        # 独立音视频快速合并脚本
├── hlae.cfg / ffmpeg.cfg            # 自动同步的 HLAE 与 FFmpeg 录制配置
├── presets/
│   ├── reshade/                     # 6 套内置 ReShade 预设（含作者私货 00_Bad0RANG3_CS2_SSR.ini）
│   └── skins/                       # 纯净 POV VPK、hide_spec_hints.vpk 与 2,226 款皮肤目录缓存
├── tools/                           # 所有依赖工具统一收口在本项目内，拒绝东一个西一个
│   ├── hlae/                        # 一键自动集成的 HLAE + AfxHookSource2
│   │   └── ffmpeg/bin/ffmpeg.exe    # 内嵌在 HLAE 目录下的 FFmpeg（HLAE 录制管道原生要求）
│   ├── blur/                        # 一键自动集成的 f0e/blur 动态模糊引擎
│   ├── reshade/                     # 本地 ReShade + Addon 缓存
│   └── demo-cosmetic-rewriter/      # 跨版本 Rust Demo 扫描与离线换肤引擎
├── records/                         # 默认录屏素材输出目录（统一在项目内）
├── backups/                         # 个人 CS2 键位/雷达/gameinfo.gi 持久化安全备份
├── docs/screenshots/                # README 高清界面截图
└── workbench/                       # 零依赖 Python 后端 + Neumorphism 前端
    ├── server.py                    # 本地 HTTP 服务与 REST API
    ├── env_setup.py                 # 一键配置 & 零冲突纯净还原引擎
    ├── demo_skin_rewriter.py        # 离线 Demo 换肤桥接与规则校验
    ├── reshade_manager.py           # ReShade 预设解析与深度缓冲适配
    ├── cfg_generator.py             # hlae.cfg / ffmpeg.cfg 实时生成器
    ├── merger.py                    # 录制素材扫描与 FFmpeg 无损合并
    ├── blur_manager.py              # f0e/blur (blur-cli.exe) 动态模糊渲染集成
    └── static/                      # Neumorphism Web UI (index.html / styles.css / app.js)
```

---

## 🔧 常见问题与实测避坑指南 (FAQ)

以下均为开发与真实 CS2 录片实测过程中踩过并彻底解决的坑，已全部内置自动化处理或防呆提示：

1. **为什么离线改 Demo 不能强行换成「本局没人带过的刀型」？**
   - CS2 升级 **AnimGraph2** 动画系统后，每把刀都绑定了独立的骨骼动画状态机（`.vnmskel`）。如果整局 10 名选手中没有任何人带过蝴蝶刀，这份 `.dem` 的预加载清单（`ResourceManifest`）里就没有预加载 `knife_butterfly.vnmskel`，强行写入会在切刀瞬间导致 `client.dll` 空指针闪退（`0xC0000005`）。
   - **当前机制**：**所有枪械皮肤 & 全部手套 100% 随便换不崩溃**；刀具支持自由换成**本局任意 1 名选手携带过（已预加载骨骼）的刀型** + 任意皮肤/磨损/模板，工作台会自动列出本局安全可换刀型并拦截高危操作。
2. **录制时控制台报 `AFXERROR: Failed writing image for screen recording.`？**
   - HLAE 的 `mirv_streams` 录制管道写死了只从 **`<HLAE目录>\ffmpeg\bin\ffmpeg.exe`** 查找 FFmpeg。本工具的「一键配置环境」已将 FFmpeg 严格归集到 `tools/hlae/ffmpeg/bin/ffmpeg.exe`，彻底杜绝此报错。
3. **改写国服 / 完美 / FACEIT Demo 时报 `name_hint does not match`？**
   - 部分平台 Demo 中玩家昵称自带前导空格（如 `" 用户1939206"`）。工作台后端已自动移除冗余的 `name_hint` 字符串比对，统一使用 `steam_id64 + account_id` 精确锁定选手。
4. **同时改 CT 和 T 双阵营手套时冲突？**
   - CS2 上下半场会复用同一个 `CCSPlayerPawn` 实体句柄。我们已对 Rust 改写引擎的 `verify.rs / rewrite.rs` 做了同实体多规则分发补丁，支持单次改写同时生效 **枪械 + 刀 + CT/T 双阵营不同手套**。
5. **双击 `.bat` 出现 `'?cd' 不是内部或外部命令` 乱码？**
   - Windows `cmd.exe` 在 `chcp 65001` 下执行 `LF` 换行 + UTF-8 中文批处理会发生字节偏移错位。本项目所有 `.bat` 已锁定为严格 Windows `CRLF` + 纯 ASCII 指令，并通过 `.gitattributes` 永久防护。
6. **录完 Demo 想去打官匹，怎么确保不冲突、无 VAC 风险？**
   - 通过工作台启动的 CS2 强制携带 `-insecure +sv_lan 1`，且后台监听 `cs2.exe` 退出后**自动还原**个人键位/雷达（`userdata/*/730/local/cfg`）、纯净 `gameinfo.gi` 并安全停用 ReShade（`dxgi.dll → dxgi.dll.disabled`）。平时也可随时点顶栏 **「🛡 一键还原纯净」** 确认无误后再从 Steam 正常启动。

---

## 🙏 致谢与声明

- **HLAE (`AfxHookSource2`)** — [advancedfx](https://github.com/advancedfx/advancedfx)
- **FFmpeg 录制预设** — Purp1e v2.6e
- **Demo 离线改写核心** — 基于 [DrEAmSs59/CS2-insight-agent](https://github.com/DrEAmSs59/CS2-insight-agent) (`demo-cosmetic-rewriter`, PolyForm Noncommercial 1.0.0) 进行跨版本与多规则扩展
- **动态模糊引擎** — [f0e/blur](https://github.com/f0e/blur)
- **UI 风格参考** — [StyleKit Neumorphism](https://www.stylekit.top/styles/neumorphism/showcase)

> ⚠️ 本工具仅用于 **CS2 离线 Demo 录制、剪辑与视觉创作**，请勿在任何在线 VAC 保护服务器中加载第三方 DLL 或自定义 VPK。
