# Vodka 1.1.3 Continued 移植开发版（`e942f47`）· Tesla V100 16GB 验收报告

- **任务来源**：owner 直接指令（未通过 `workbuddy/tasks/*.json` 领取；结果路径由 owner 指定）。结果目录：`workbuddy/results/vodka-113-v100-1228-e942f47/`（分支 `workbuddy-queue`）。
- **候选 B（被测）**：`cgz12345/vodka-legacy` 分支 `vodka-continued-dev`，workflow run `52286518488`（headSha `e942f477fbcc1267b20e9a10c5d6783f7f026cb0`，conclusion `success`，job `verify-combined` success），artifact `18046988133`。
  - 外层归档 `artifact-18046988133.zip` 59,951,451 B，sha256 `3895f4527e996c1aacf3a1ed3058c86dfc9389f4bba76244108d52a9646330bc`（= 任务指定）。
  - 内层 `source/dist/vodka-continued-win64.zip` 60,054,274 B，sha256 `661a9f44c2c7abeb8f2a4674a7f9e96ecbfd44a824ff6bedb5647266533e6700`（= 任务指定 = `SHA256SUMS.txt`）。
  - `BUILD-ID` = `12d7104e45eb-20261228114439`；二进制 banner `vodka build version="0.10.0"`。`vodka-continued.exe` 39,988,736 B sha256 `40361805e8c87e50c50b4b55e710d0e819a0a9c4ca3dcd8c42576e2df61d4f20`；`vodka-continued-launcher.exe` 21,616,128 B sha256 `146aba719148fef46e70dc59abfdb41891e4781db2ce2a62e65556d452af6b7d`；`shader-replace/` **354** 文件。
  - `CHANGELOG` 0.10.0 原文标题：*“Continued 1.1.3 migration candidate (not released)”*；*“Remove the experimental software BVH scene-capture and query path”*；*“This candidate does not establish a gameplay, lighting or FPS improvement; publication requires the documented physical acceptance checks…”*。`README` 警告：*“Experimental source migration, not a stable release… No physical old-GPU gameplay or FPS improvement is established yet.”*
- **对照 A**：官方 `v0.9.2-a`，`BUILD-ID` `65a06186a950-20261225110622`，`vodka.exe` 39,665,664 B sha256 `d6f5f3dadb72b83b13fa7e206fb50b464778d4e1b8e0fd56737584a9aabda08c`；`vodka-launcher.exe` 21,280,768 B sha256 `9b5874d0ae9753c0033990cc17e8623470121d89dbff611426ac2afb74050729`；`shader-replace/` 342 文件（既有官方安装，未改动；本轮仅用 `--cache` 指向独立缓存）。
- **测试机**：本机（owner 授权），NVIDIA Tesla V100-SXM2-16GB（`LARP_ADAPTER=V100`），1920×1080 borderless，XeSS Balanced，FG off，GI High，RT off，NoMesh，zh-CN。未强开 BVH/硬件 RT、未伪造 GTX 1080 Ti、未做 128 槽实验（1080 Ti 专用，不在本轮范围）。
- **测试时间**：2026-12-28 13:11–14:24 UTC（本机 21:11–22:24）。共 **13 局**（A：`vis`、`p1`–`p3`；B：`smoke`、`explore`、`vis`、`vis2`、`p1`–`p3`、`s18a`、`s18b`），全部 `rc=0`，**0 ERROR / 0 panic / 0 device-removed**。
- **判定**：**不建议正式发布。** 核心项「杰森家白天卧室的床 / 室内窗台 / 室内光照」**未覆盖**（既有授权存档无法进入室内，见 §2 偏差 1），C/D 单变量对照因此**未执行**，#18 仅在室外两臂执行；已覆盖项（包校验与隔离、外景 A/B 同路线、手机 UI、#18 室外日志模式、3×60 s 热缓存性能不退化、无崩溃正常退出）通过。按 owner 规则「床不再发光、窗台无异常闪烁、正常光照、无崩溃且帧率不退化才允许建议发布」——前置条件未全部验证，故不满足发布门槛。

---

## 0. 结论速览

| 验收项 | 结果 | 关键证据（详见章节） |
|---|---|---|
| 包哈希 / BUILD-ID / 354 shader / 启动器与 runtime 一致 | **通过** | 外/内层 SHA256 与任务一致；`BUILD-ID` 一致；每局日志 banner `VODKA-BUILD-ID:12d7104e45eb-20261228114439`；worker 独立目录+独立缓存（§1） |
| 不混用旧文件 / 不发布 / 不打 tag / 不改源码 / 不中断其他任务 | **通过** | B 全新解压至独立目录、独立缓存 `cache/B`；A 用原安装未改；无 tag/release/main 变更；未触碰任何其他进程/任务（§1、§2） |
| 进入世界、正常退出、无崩溃 | **通过** | 13 局全部 `rc=0`；窗口外有启动/加载/Warm-up hitch 已披露；窗口内 B 三次 0 条 hitch/stall（§4） |
| 外景 A/B 同路线视觉（门廊长椅 / 360° 环视 / 店面窗台玻璃 / 街道停车场 / 手机 UI） | **通过（仅覆盖到的外景）** | 各 23 阶段×4 帧 1920×1080 原始 PNG；A/B 同阶段亮度均值几乎相同，t20/t40/t60 像素平均差 3.0–4.5/255；AI 观察未见过曝/黑块/撕裂，原图供主人独立判断（§3） |
| **杰森家白天卧室的床（bed glow）** | **未覆盖** | 授权存档 `7952987A` 出生在屋外门廊长椅；门/窗无交互、无读档入口、单存档槽；从未渲染到卧室/床；**未用门廊代替**（§2 偏差 1、§3.1） |
| 室内窗台 / 室内夜间 / 湿地反射 | **未覆盖** | 仅白天外景；店面外窗台 `sill` 已覆盖（两版本正常）；室内窗台与夜间/湿地反射不可达（§3） |
| 手机 UI | **通过** | DpadUp 打开手机主屏（2:51 pm、73°、「提醒事项 7条通知」+ 应用网格）；BACKSPACE 进入通知列表（乔伊 1条新消息 / 唐尼 4条新消息 / 布莱恩 呼叫 / 突发新闻! / @THE_DONDIDDLER）；A/B 均正常（§3.3） |
| C = B + `LARP_AMBIENT_REFLECTION_CONFIDENCE=1`、`LARP_NORT_GATHER_SPECULAR=off`；D = C + `rough`（D 失败才 `translated`） | **未执行（不满足触发前提）** | 「若 B 的床仍发光」不可观察（无卧室/床视角）；未设置任何实验开关；二进制含对应开关字符串（§6） |
| #18 新光照：`LARP_AMBIENT=0.25`、`LARP_AMBIENT_FLOOR=0.01`，仅 `LARP_AMBIENT_PROBE_LIMIT` 未设 vs `preserve` | **部分执行（仅室外两臂）** | `s18b` 日志 1 条 `ambient #18: preserving title non-RT probe light (opt-in pipeline compiled; not a visual validation)`，`s18a` 0 条；室外同视角 preserve 臂更亮、暗部抬升（w3 平均亮度 112.1 vs 95.3，p10 29 vs 15）；**卧室/室内结论仍缺失**（§5） |
| 热缓存性能 A/B 各 3 次（45 s 预热 + 60 s 测量） | **通过：B 不退化（略优）** | B 平均 **22.03 fps**（21.88–22.25）vs A **21.75 fps**（21.31–22.30）→ **+1.29%**；1% low 20.62 vs 17.82 → **+15.71%**（A 窗口内 2 次 lazy-pipeline hitch）；P99 47.89 vs 48.97 ms → **−2.21%**；B 三次窗口内 ≥50/≥100 ms 帧均为 **0**；实际帧生成倍率 **1.0**（§4） |
| 实际帧生成倍率 1.0 | **通过** | 六局 `presents`：`generated_present_ok_total` 0→0、`multiplier=1.0`、`generated_fps=0.0`（§4.1） |
| 是否建议正式发布 | **不建议** | 卧室核心未覆盖 + 候选为未发布 dev 迁移包（§7） |

---

## 1. 包核验、部署与隔离

| 项 | 值 |
|---|---|
| 候选来源 | `cgz12345/vodka-legacy`，分支 `vodka-continued-dev`，run `52286518488`（`event=push`，创建 2026-12-28T11:34:53Z，更新 12:00:56Z），job `verify-combined` success；`BUILD-ID.txt` = `12d7104e45eb-20261228114439`；`combined-source.txt` 含树哈希 `12d7104e45eb60c1e200038d6072418da5adfd22`（与 BUILD-ID 前缀一致）等 |
| 外层 / 内层哈希 | 外层 `artifact-18046988133.zip` 59,951,451 B sha256 `3895f452…30bc`；内层 `source/dist/vodka-continued-win64.zip` 60,054,274 B sha256 `661a9f44…700`（两处均与任务给定一致，且内层与 `SHA256SUMS.txt` 一致） |
| B 二进制 | `vodka-continued.exe` 39,988,736 B `40361805…`；`vodka-continued-launcher.exe` 21,616,128 B `146aba71…`；`shader-replace/` 354 文件 |
| 独立安装 | B：全新解压至 `<game>/v100-work-113/play/`（含 `virage-v0.7.3.legacy1-*.zip`、`bindings.ini`、`scripts/`、runtime 目录）；**未覆盖任何已有安装**；缓存目录 `<game>/v100-work-113/cache/B`（首次由 `B-smoke` 冷启动生成）；`A`：既有官方安装 `<work>/grp-a/play/` 只读使用，缓存用 `--cache <game>/v100-work-113/cache/A`（独立） |
| 运行时 | 包内 `scripts/get-runtimes.ps1` 校验/安装（日志 `logs/get-runtimes.log`）：D3D12 Agility 1.620.2、DLSS 310.9.16、Streamline 2.14.16、MFG-Unlocker 1.8.1、FSR 2.4.0、XeSS 3.0.2、SDL3 3.4.20；启动器与 runtime 同属该包、BUILD-ID 一致 |
| 存档 | 每局独立目录 `grp-{a,b}/runs/<tag>/data`，由既有授权副本 `test-1225/shared/data-master` 复制（**未下载、未修改原存档**）；副本内仅一个槽 `saves/0009000000000001`（存档前缀 `7952987A`） |
| 启动命令 | `vodka-continued.exe run --execute --console series-s --card-budget 14848 <game exe>`（A 用 `vodka.exe` 同 argv；逐局见 `logs/<G>-<tag>/env.txt`） |
| 入包策略 | 仅报告/脱敏日志/指标/截图/元数据/脚本文本。**不含** EXE、DLL、shader 包、runtime、缓存、完整存档、zip；`logs/` 中 `larp.log.gz`+`bench.cpu.csv.gz` 为文本压缩，`env.txt`/`out.txt`/`timeline.json` 已脱敏 |

---

## 2. 方法与偏差披露

**统一环境（A、B 相同，42 个 key；仅路径/build 等 12 项不同，逐局写入 `logs/<G>-<tag>/env.txt`）**：
`LARP_RT=off; LARP_RT_MISS=1; LARP_ALLOW_NO_RT=1; LARP_AMBIENT_EXACT_DEPTH=0; LARP_AMBIENT_WORLD_VISIBILITY=0; LARP_AMBIENT_WORLD_DIFFUSE=0; LARP_AMBIENT_WORLD_CACHE=0; LARP_AMBIENT_SSGI_BITMASK=1; LARP_AMBIENT_SSGI_BVH_REQUESTS=0; LARP_AMBIENT_HISTORY=0; LARP_AMBIENT_ONCE=0; LARP_AMBIENT_STABLE=0; LARP_AMBIENT_TINTED_FILL=0; LARP_EXPOSURE_WAIT=1; LARP_RESOLUTION=1920x1080; LARP_UPSCALER=xess; LARP_UPSCALER_SCALE=balanced; LARP_FRAME_GENERATION=off; LARP_ADAPTER=V100; LARP_SKIP_SHADOW_MESH=0; LARP_PROMPTS=auto; LARP_DSP_REVERB=1; LARP_LANGUAGE=zh-CN; LARP_LAZY_PIPELINES=1; LARP_DISPLAY_MODE=borderless; LARP_LOG=info; LARP_BENCH_CPU=1`（另有路径类 `LARP_HOME/DATA_DIR/CACHE_DIR/SHADER_REPLACE/XESS_PATH/FSR_PATH/BENCH_CSV` 等）。每局启动前**清空父进程全部 `LARP_*`/`LMB_*`**，仅注入本局记录的环境；A/B 除路径与构建外键值完全一致（`evidence/env-diff-A-vs-B.txt`）。逐局 `settings.ini` 将 `global_illumination_quality` 置为 `high`（原 `default`），A/B 相同。

**实际生效设置（每局 `out.txt` + 日志核对，逐局一致）**：
- 分辨率 `1920x1080`（`out.txt: the title's output size this run: 1920x1080 from LARP_RESOLUTION`；`ui layout output 1920x1080`）。
- 超分 `XeSS`（`libxess` 2.0.2）`balanced`（`out.txt: upscaler=XeSS … upscaler_mode=balanced`）。
- 帧生成 **off**（`LARP_FRAME_GENERATION=off`；`out.txt: frame generation off at the start`；虽然标题 `settings.ini` 写了 `frame_generation=2x`、`frame_generator=xess`，层保持关闭；实测 presents `generated=0`、`multiplier=1.0`）。
- GI：`global_illumination_quality=high (the title's medium)`（A/B 同为 high）；`lighting_quality medium`、`reflection_quality medium`、`directional_shadow_quality medium`、`bvh_quality low`（标题默认，A/B 相同）。
- 光追：`LARP_RT=off`；日志 `WARN LARP_RT=off: ray tracing is off. Rooms may look blue or white.`、`INFO lighting: intentionally using the non-DXR fallback; no hardware ray tracing build expected`；主机 RT tier=1.0（V100），未强开硬件 RT/BVH。BVH 证据计数器全部为 0（1.1.3 已移除软件 BVH 场景捕获/查询路径，A/B 均无 BVH 计数行）。
- 每局 `LARP_ADAPTER=V100`，无伪造卡型、无 1080 Ti 仿真、无 128 槽实验。

**视觉取证方法（`cap113.py`，A/B 同一脚本同一路线）**：`LARP_CAPTURE=<rund>/frames; LARP_CAPTURE_SCENE=1; LARP_CAPTURE_FRAMES=4; LARP_CAPTURE_FULLRES=1`，写 `frames/now` 触发，每次暂停取 4 帧 1920×1080 PNG。阶段（23）：`pre1` → `t0` → `t20` → `t40` → `t60` → `up`（I 抬头）→ `down`（K 低头）→ `stand`（W 站起）→ `turn1..turn8`（每段 45° 右转，共 360°）→ `door`（W 1.2 s 走向门窗）→ `sill`（左转 45° 对店面的窗台/玻璃）→ `street`（180° 朝停车场）→ `w1`,`w2`,`w3`（走入停车场、回头）→ `phone_scene`（DpadUp 开手机）→ `phone_after`（BACKSPACE 关）。`t0..t60` 为固定起点后 **0/20/40/60 s 无任何输入、不重置 GI**（实际触发跨度 61.4 s）。

**性能口径（`run113.py` + `analyze3.py`）**：每局 `--warmup 45 --measure 60 --focus`；窗口 = 游戏自身 bench 时间 `[world_elapsed+45 s, +60 s]`；FPS = `1e6/mean(frame_us)`（与 presents 计数/跨度交叉核对一致）；1% low = 窗口内最慢 1% 帧平均间隔倒数；记录 median/p95/p99/max、≥50/≥100/≥200 ms 帧数、VRAM local（bench 列）、`gpu.csv`（3 s 采样 util/mem/power/temp）、mesh prepare 行、`bench.cpu.csv` 各 CPU 等待列、hitch/stall/freeze 日志行、退出码。

**偏差与限制（编号，全部披露）**：
1. **核心：无法进入杰森家卧室（→ 未覆盖，未用门廊替代）**。授权存档 `7952987A` 唯一槽 `0009000000000001` 出生在屋外门廊长椅上（Key Lenta 街边、面朝停车场）。`B-explore`（13:32:18Z 重跑）与 A/B 视觉路线里：`W` 只能站起/行走；门/窗对 `E`、`SHIFT`、`F`、`ENTER`、`BACKSPACE` 均无交互/提示反应（为装饰性门面）；`UP`(DpadUp) 打开手机；`ESC` 暂停菜单包含地图（显示「杰森与露西亚」任务等）/任务/进度/手机，**没有加载/切换存档入口**；本机仅有此 1 个存档槽。测试全程未出现卧室、床或室内画面。→ 卧室床（bed glow）、室内窗台、室内/夜间光照与湿地反射均记 **未覆盖**；门廊/街道截图不作为卧室证据。
2. **废弃 run 与 GPU 抢占**：13:24:30–13:31:26Z 用户另一个 GPU 计算任务（脱敏为 `<third-party-process>`，**未中断**，约 14 GB / 37–41%）在跑；首次 `B-explore`（13:25:27Z 启动）进世界后每帧 3.5–7 s（`CardWait`/`LineWait`），已停止并关闭（`rc=0`）、**废弃**。13:31:26Z 该任务结束、GPU 回落后于 13:32:18Z 重跑 `B-explore`（现目录即该次），仅用于探索操作/UI（W 站起、UP 手机、ESC 菜单），不计性能/视觉。`B-smoke`（首次 B 冷缓存）标题后世界进入等待 **668.8 s**（着色器编译，`shader_misses=2704`，标题/加载帧多次 1–4 s 冻结）；窗口 20 s 仅 403 帧、19.47 fps、2 帧 ≥100 ms（max 1045.31 ms），**不代表稳态**。`B-vis`（首次标准视觉 13:39:59Z）`t0` 为出生淡入黑帧（6 KB），**废弃**；`B-vis2` 为正式 B 视觉。`A-vis`（A 首次用新缓存目录）标题后 **512.0 s** 才进世界（冷编译），其 8+30 s 窗口内 17 条 hitch WARN、max 帧间隔 4547.7 ms、`pso_wait` max 18.3 s、3 条 stall/6 条 freeze 日志——仅截图局，**不作性能**。正式性能 6 局暖缓存进世界耗时：A +38.4/+35.8/+35.8 s，B +36.3/+35.8/+36.2 s。
3. **镜头/构图漂移**：第三人称待机镜头会缓慢漂移，且跨局有 NPC/车随机。A-vis `t0` 仍是「WELCOME TO Key Lenta」路标特写（A `pre1`、`t0` 均为路标），B-vis2 `t0` 已是长椅坐姿（B `pre1` 路标、`t0` 长椅）；A/B 在 `t20/t40/t60` 对齐良好（absdiff 均值 3.0–4.5/255，RMS 11.3–13.2），`sill`/`street`/`w1`–`w3` 同向可比。`s18a` 与 `s18b` 为两次独立启动，`t0`–`t60` 构图明显不同（漂移相位不同），`w1`–`w3`/`street` 较对齐；因此 **#18 的像素/亮度对比含构图差**，仅作室外观察（§5）。A/B 的 `t0` 不构成同视角对比。
4. **A 的性能局窗口内 lazy-pipeline 卡顿**：`A-p2` 14:10:01.722Z 一条 `hitch dt_ms=105.9`（帧 3380，`kind="graphics_no_depth"` 新管线编译 `stall on draw 51 ms`、`pso_wait 73.5 ms`、`thin_wait 66.1 ms`）；`A-p3` 14:11:58.631Z 一条 `hitch dt_ms=236.3`（帧 2796，`stall 141/189 ms`、`pso_wait 330.5 ms`、`thin_wait 196.9 ms`、`reflex 102.5 ms`）。二者为 `LARP_LAZY_PIPELINES=1` 首次遇到某 shader 状态的一次性编译，不是持续负载。`A-p1` 窗口内 ≥50 ms 帧 3 个（max 51.75 ms）但无 hitch WARN（阈值更高）。B 三次窗口内 ≥50 ms 帧 0、hitch WARN 0、stall 0。A/B 的 1% low / P99 差异主要来自这两次 A 侧编译卡顿（§4）。
5. **窗口前 hitch（不计入窗口）**：A-p1 6 条（67.9/544.4/68.2/69.3/76.2/102.7 ms）、A-p2 8 条（509.4/66.3/75.0/65.9/72.4/65.6/68.8 ms 及 1 条在窗口内）、A-p3 6 条（535.6/67.8/71.8/71.4/78.2/68.9 ms，另 1 条窗口内）；B-p1 5 条（136.4/569.3/67.9/85.2/71.0）、B-p2 7 条（509.7 等）、B-p3 6 条（499.1/110.8/71.1/68.8/67.5/65.1）。这些都在进世界/首次加载/45 s 预热内；`A-p1` 另有 2 条进世界前 `compute` 管线 `stall on draw`（68/51 ms），`B-p3` 有 1 条窗口前 `stall on draw 52 ms`（帧 1329，14:03:35.669Z）。全部 13 局 **0 ERROR、0 panic、0 device removed/TDR**。
6. **截图局带 `LARP_CAPTURE` 开销**（每次触发暂停取 4 帧），其窗口 fps/1% low 不具性能意义：B-vis2 22.03 fps/1% low 13.29/≥50 ms 13 帧；A-vis 18.28/0.77（冷缓存首世界）/≥50 ms 77 帧；s18a 22.84/13.77/8 帧、s18b 22.06/15.99/9 帧（后两者含构图漂移与捕获开销）。
7. **范围**：单卡（V100 16 GB）、单存档、单游戏时间（白天）；每组 3 次测量；无 1080 Ti/128 槽测试；无 DRED/GPU_TIMING/卡计时；未强制 BVH/RT；未改源码、未打 tag/release、未动 main。
8. **与队列任务的关系**：本轮按 owner 直接指令测 `e942f47`，**不是**队列任务（`workbuddy/tasks/` 无该 id）。队列中 ready 的 `vodka-v100-20261228-fd5d2b8` 是**另一个候选**（artifact `18016699705`，BUILD-ID `f66e97c77c70-20261228025317`），其 task JSON、状态均**未被本轮领取或修改**；本轮未领取任何队列任务。
9. **AI 角色声明**：本报告由 WorkBuddy（AI）在 owner 指令下自动执行并撰写；所有外景原始帧已上传供主人独立判断，**不以 AI 主观评价作为「光照修好」的证据**。

---

## 3. 视觉结果（A vs B，外景覆盖部分）

### 3.1 覆盖 / 未覆盖

| 类别 | 阶段 | A-vis | B-vis2 | 说明 |
|---|---|---|---|---|
| 出生 | `pre1` | Key Lenta 路标 | Key Lenta 路标 | 同场景 |
| 固定视角 `t0` | `t0` | **路标特写**（仍在 establishing shot） | **门廊长椅坐姿** | 视角不同，**不可直接比**；均 GI 未重置 |
| 固定视角 `t20/t40/t60` | `t20`–`t60` | 长椅坐姿（无输入） | 长椅坐姿（无输入） | 同视角可对比（§3.2） |
| 转视角 | `up`/`down`/`stand`/`turn1`–`turn8` | 门廊、屋檐、地面、店面、街道、车辆、棕榈树、停车场 360° | 同 | 外景 |
| 店面窗/门 | `door`/`sill` | 店面门窗、窗台/玻璃 | 同 | **室外**窗台，非室内窗台 |
| 街道/建筑 | `street`/`w1`–`w3` | 停车场、店铺正面与侧面、「Bar/Barber」招牌、拖车船、车辆、天空 | 同 | 外景 |
| 手机 UI | `phone_scene` + `phone.jpg`/`phone_after.jpg` | 手持手机主屏 + 通知列表（中文） | 同 | 已覆盖 |
| **杰森家白天卧室/床** | — | **未覆盖** | **未覆盖** | 不可进入，见 §2 偏差 1 |
| **室内窗台 / 室内光照** | — | **未覆盖** | **未覆盖** | 同上 |
| **夜间 / 室内湿地反射** | — | **未覆盖** | **未覆盖** | 仅白天外景 |

### 3.2 A/B 同阶段数据（首帧，1920×1080 原始 PNG）

| 阶段 | A 均值 RGB | B 均值 RGB | 平均绝对差 RGB（0–255） | RMS |
|---|---|---|---|---|
| t20 | 80.6, 74.6, 70.5 | 79.6, 73.8, 69.8 | 3.59, 3.27, 3.03 | 12.73 / 11.93 / 11.96 |
| t40 | 77.8, 72.4, 69.0 | 76.9, 71.7, 68.5 | 4.45, 4.15, 3.88 | 13.21 / 12.30 / 12.16 |
| t60 | 75.6, 70.6, 67.9 | 75.4, 70.4, 67.7 | 3.57, 3.24, 2.96 | 12.34 / 11.35 / 11.28 |

- 亮度均值差 < 1/255，逐像素差主要来自 NPC/车辆随机与轻微构图/时序差（bbox 覆盖全幅）。**就覆盖到的外景而言，A 与 B 整体观感/亮度一致，未测到 B 相对 A 的明显亮度异常**。
- 逐通道亮度百分位（灰度）：t60 A mean 71.8（p10 25, p25 38, p50 59）vs B mean 71.6（p10 24, p25 37, p50 59）——一致。
- 外景检查（原图为准）：门廊木地板/沥青地面正常受光，**未见黑地面/黑洞/黑块**；天空/云/白墙**未见异常过曝或发光**；店面玻璃/窗台（外）反光正常；车辆/建筑/人物边缘**未见撕裂/闪烁/几何错位**（4 帧序列见联系表 `sheet1.jpg`/`sheet2.jpg`）；A/B 在这些外景上无肉眼可见的明显差异。以上为观察记录，**不构成卧室光照已修复的结论**（卧室未覆盖）。

### 3.3 用户指定检查点逐项

| 检查点 | A（0.9.2-a） | B（1.1.3 dev 默认光照） | 备注 |
|---|---|---|---|
| 白天卧室床是否发光 | 未覆盖（无卧室视角） | 未覆盖（无卧室视角） | **未用门廊/长椅替代** |
| 窗台异常闪烁 | 室内未覆盖；外景店面窗台 `sill`/`door` 4 帧序列正常 | 同 | 仅外景窗台可判 |
| 建筑亮度 | 正常日景（mean 见 §3.2） | 正常日景，与 A 几乎相同 | 外景 |
| 黑地面 | 外景地面正常 | 同 | 外景 |
| 夜间 / 室内、湿地反射 | 未覆盖 | 未覆盖 | 仅白天外景 |
| 手机 UI | 正常：DpadUp 打开主屏（提醒事项 7条通知 + 应用网格），BACKSPACE 进入通知列表（乔伊/唐尼/布莱恩/突发新闻/@THE_DONDIDDLER） | 正常 | 见 `phone.jpg`、`phone_after.jpg`、`phone_scene` 原图 |

### 3.4 截图表
- `screenshots/A/`：`orig/` 6 张原始 PNG（`05-t0-1`、`09-t20-1`、`13-t40-1`、`17-t60-1`、`69-sill-1`、`73-street-1`，1920×1080，逐字节原图）；`jpg/` 其余 17 个阶段首帧 1920×1080 q92；`phone.jpg`（手机主屏：提醒事项 7条通知 + 应用网格）、`phone_after.jpg`（BACKSPACE 后的通知列表）——1707×960 游戏窗口抓图；`sheet1.jpg`、`sheet2.jpg`（23 阶段×4 帧缩略联系表）。逐文件对照见 `screenshots/README.md`。
- `screenshots/B/`：同结构（`vis2`）。
- `screenshots/B/s18a/`、`screenshots/B/s18b/`：#18 两臂；`orig/` 各 2 张原始 PNG（`73-street-1`、`85-w3-1`），其余阶段首帧 JPG q92 + 联系表 + `phone.jpg`。
- `screenshots/compare/`：`AB-t20.jpg`、`AB-t40.jpg`、`AB-t60.jpg`（A 左 | B 右）；`s18-w3.jpg` 等（§5）。
- 说明：原始帧共 92 PNG/组（23×4），为控制仓库体积只发布每阶段首帧；关键固定视角与同视角对比阶段给**原图 PNG**，其余给 1920×1080 JPG q92；全部 92 张原图保留在本地运行目录，未修改。

---

## 4. 性能结果（热缓存，45 s 预热 + 60 s 测量，各 3 次）

### 4.1 每局明细

| 局 | 角色 | 启动时刻(UTC) | 入世界(s) | 窗口(s) | 帧数 | 真实 FPS | 1% low | P50 / P95 / P99 / Max (ms) | ≥50 / ≥100 / ≥200 ms | VRAM 本地中位/峰 (MiB) | 倍率 | 退出 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A-p1 | 正式 1 | 14:05:18 | 38.4 | 59.95 | 1338 | **22.30** | 20.46 | 44.73 / 46.32 / 47.58 / 51.75 | 3 / 0 / 0 | 6400.0 / 6416.1 | 1.0 | rc=0 |
| A-p2 | 正式 2 | 14:07:45 | 35.8 | 59.92 | 1278 | **21.31** | 17.70 | 46.73 / 48.92 / 50.27 / 105.86 | 20 / 1 / 0 | 6373.9 / 6421.0 | 1.0 | rc=0 |
| A-p3 | 正式 3 | 14:10:09 | 35.8 | 59.97 | 1299 | **21.64** | 15.30 | 46.05 / 47.83 / 49.05 / 236.31 | 4 / 1 / 1 | 6576.8 / 6615.8 | 1.0 | rc=0 |
| B-p1 | 正式 1 | 13:58:05 | 36.3 | 59.95 | 1335 | **22.25** | 20.82 | 44.87 / 46.38 / 47.16 / 49.73 | 0 / 0 / 0 | 6354.6 / 6377.0 | 1.0 | rc=0 |
| B-p2 | 正式 2 | 14:00:30 | 35.8 | 59.95 | 1318 | **21.97** | 20.54 | 45.56 / 47.03 / 48.10 / 49.26 | 0 / 0 / 0 | 6585.7 / 6601.0 | 1.0 | rc=0 |
| B-p3 | 正式 3 | 14:02:54 | 36.2 | 59.97 | 1313 | **21.88** | 20.49 | 45.76 / 47.24 / 48.42 / 49.42 | 0 / 0 / 0 | 6424.3 / 6454.8 | 1.0 | rc=0 |

`presents` 交叉核对：A `native/effective fps` = 22.30/21.31/21.64，`generated=0`，`multiplier=1.0`；B = 22.25/21.97/21.88，`generated=0`，`multiplier=1.0`。**实际帧生成倍率均为 1.0**。

### 4.2 聚合与差值（B 相对 A）

| 指标 | A（3 次均值） | B（3 次均值） | 差值 |
|---|---|---|---|
| 真实 FPS | **21.75**（21.31–22.30） | **22.03**（21.88–22.25） | **+1.29%** |
| 1% low | 17.82（15.30–20.46） | **20.62**（20.49–20.82） | **+15.71%** |
| P99 帧时 | 48.97 ms | **47.89 ms** | **−2.21%** |
| 中位帧时 | 45.84 ms | **45.40 ms** | −0.96% |
| 窗口内 ≥50 ms 帧合计 | 27 | **0** | — |
| 窗口内 ≥100 ms 帧合计 | 2 | **0** | — |
| 窗口内 ≥200 ms 帧合计 | 1 | **0** | — |
| 窗口内 hitch WARN 合计 | 2 | **0** | — |
| 窗口内 `stall on draw` 合计 | 3（A-p2 1、A-p3 2） | **0** | — |

**判读**：B 的平均 FPS 略高于 A（+1.29%，约 0.28 fps，属同量级波动），P99/中位略低（−2.21%/−0.96%）；1% low 的较大差距（+15.71%）主要由 A 两次窗口内一次性 lazy-pipeline 编译卡顿（105.9 ms、236.3 ms）造成，而非 B 的普遍加速。**结论：B 相对 A 帧率不退化**（所有 6 个主指标方向均不劣于 A，且 B 三次窗口内无 ≥50 ms 帧），但幅度小，不能解读为性能提升。

### 4.3 GPU 利用率 / 显存 / 功耗（`gpu.csv`，3 s 采样，仅统计 util ≥50% 样本）

| 局 | 样本(忙/总) | util 均值/最大 | 显存均值/最大 (MiB) | 功耗均值 (W) | 最高温 (℃) |
|---|---|---|---|---|---|
| A-p1 | 36/48 | 96.3 / 98 % | 6395 / 6426 | 92.3 | 49 |
| A-p2 | 34/47 | 97.1 / 98 % | 6381 / 6431 | 93.0 | 49 |
| A-p3 | 35/47 | 96.7 / 98 % | 6555 / 6626 | 92.6 | 50 |
| B-p1 | 34/48 | 97.5 / 98 % | 6356 / 6397 | 93.7 | 49 |
| B-p2 | 34/47 | 97.4 / 98 % | 6576 / 6611 | 93.3 | 49 |
| B-p3 | 34/47 | 97.4 / 98 % | 6425 / 6465 | 92.7 | 50 |

空闲样本显存 0–23 MiB（测试期间无第三方 GPU 计算负载；`gpu-procs` 仅桌面常驻程序，已脱敏）。`LARP` 无 DRED/卡计时。

### 4.4 Mesh prepare / mixed / CPU 列（窗口内中位）

| 指标 | A-p1 / p2 / p3 | B-p1 / p2 / p3 |
|---|---|---|
| `mesh_emu/frame` 行数 | 11 / 12 / 12 | 12 / 12 / 12 |
| direct | 5425 / 5553 / 5694 | 5403 / 5257.5 / 5573 |
| indirect | 23540 / 24099.5 / 23969 | 24098 / 23272 / 23981 |
| direct_groups | 30612 / 31653 / 32350.5 | 31453.5 / 29842 / 31335 |
| flushes | 1329 / 1376 / 1380.5 | 1420 / 1396 / 1354.5 |
| hwm_seen | 389 / 370.5 / 368.5 | 387.5 / 380.5 / 371.5 |
| prep_root_elided | **16689 / 17082 / 16966.5** | **0 / 0 / 0** |
| extra_root_elided | 39150 / 40040 / 39873.5 | 39695.5 / 38594.5 / 40330 |
| mixed PREP_FAST 降幅（条数 / 派发中位 / 节省中位） | 0 / — / — | 12 / 5203.9, 5015.3, 5146.8 / 18422.4, 17783.1, 18359.6 |
| `thin_wait` (ms/s) | 8.16 / 8.28 / 6.29 | 7.36 / 7.72 / 8.07 |
| `reflex_wait` (ms/s) | 33.97 / 35.13 / 34.74 | 33.72 / 34.13 / 34.25 |
| `submission_prepare` / `present_call` (ms/s) | 2.50 / 2.51 / 2.47；0.49 / 0.52 / 0.48 | 2.51 / 2.52 / 2.46；0.51 / 0.49 / 0.51 |
| `card_window_lines`（卡计时） | 0（未启用） | 0（未启用） |

观察：direct/indirect/flushes/hwm/extra_root_elided 在 A/B 间同量级；差异是 1.1.3 的 `prep_root_elided` 字段恒为 0 而 A 报 ~1.69 万，同时 B 多出 `mixed PREP_FAST` 行（每窗口 12 条，节省 ~1.8 万次派发/帧）——仅为日志/计数器层面的观察，不作为性能或正确性结论。

### 4.5 卡顿 / 错误 / 退出

- 六局全部 `rc=0`、0 ERROR、0 panic、0 device removed、0 freeze（窗口内与全程）；`hitch`/`stall` 明细见 §2 偏差 4–5。
- 窗口内：B 三次 0 条 hitch、0 条 `stall on draw`、0 帧 ≥50 ms；A-p2 1 hitch（105.9 ms）+1 stall（51 ms）；A-p3 1 hitch（236.3 ms）+2 stall（141/189 ms）；A-p1 0 hitch 但 3 帧 ≥50 ms（max 51.75 ms）。
- 无崩溃，因此未触发「崩溃停组保留日志」路径（日志完整保留在 `logs/`）。

---

## 5. #18 新光照 probe-limit 对照（同一 `LARP_AMBIENT=0.25`、`LARP_AMBIENT_FLOOR=0.01`；仅 `LARP_AMBIENT_PROBE_LIMIT` 不同）

> 说明：两臂为独立启动的两次完整视觉路线（`cap113.py`），环境仅差 `LARP_AMBIENT_PROBE_LIMIT`（`s18a` 未设置；`s18b`=`preserve`）；未与任何其它实验组合（未设 `LARP_AMBIENT_REFLECTION_CONFIDENCE`/`LARP_NORT_GATHER_SPECULAR` 等）。两臂均 `rc=0`、0 ERROR，进世界 +36.4 s / +36.8 s，总 158.5 s / 159.4 s。

### 5.1 日志证据（模式确认）

- `s18b`（preserve）日志 **1 条**：`2026-12-28T14:20:50.396703Z INFO larp_gpu::ambient: ambient #18: preserving title non-RT probe light (opt-in pipeline compiled; not a visual validation)`。
- `s18a`（未设置）日志 **0 条** `ambient #18`（两臂各有 2 条普通 `ambient specular fallback: enabled automatically at 0.75,0.0 …`、`NoMesh ambient dispatch coverage …` 等公共行）。
- 即：`preserve` 对应的 opt-in 管线在 `s18b` 已编译并走该分支；`s18a` 未进入该分支。日志原文自带限定「not a visual validation」。

### 5.2 室外同视角亮度统计（灰度 0–255，首帧；同阶段）

| 阶段 | s18a（unset）mean / p10 / p25 / p50 | s18b（preserve）mean / p10 / p25 / p50 | B 默认（vis2）mean / p10 / p25 / p50 |
|---|---|---|---|
| `w3`（停车场回望店铺，构图最接近） | 95.3 / 15 / 24 / 80 | **112.1 / 29 / 53 / 102** | 104.5 / 19 / 38 / 97 |
| `street` | 88.4 / 26 / 35 / 55 | **110.0 / 37 / 57 / 107** | 96.9 / 27 / 49 / 78 |
| `w2` | 101.3 / 12 / 28 / 122 | 104.6 / 23 / 39 / 121 | 103.4 / 14 / 31 / 125 |
| `w1` | 100.4 / 15 / 36 / 96 | 107.9 / 27 / 49 / 102 | 104.4 / 17 / 42 / 110 |
| `t60`（构图不同，仅参考） | 66.5 / 22 / 32 / 51 | 85.4 / 25 / 48 / 71 | 71.6 / 24 / 37 / 59 |

- 在同一 `LARP_AMBIENT=0.25; LARP_AMBIENT_FLOOR=0.01` 下，`preserve` 臂相对 `unset` 臂外景整体更亮、暗部/阴影抬升（`w3` 平均 +16.8、p10 15→29、p25 24→53、p50 80→102；`street` 平均 +21.6），`unset` 臂比 B 默认更暗（`w3` 104.5→95.3、`street` 96.9→88.4），`preserve` 臂比 B 默认更亮（`w3` 112.1、`street` 110.0）。
- 图像对照：`screenshots/compare/s18-w3.jpg`、`s18-street.jpg`、`s18-w2.jpg`（左 s18a，右 s18b）；两臂 `orig/*.png`（w3、street 原图）与 `jpg/` 全阶段；`sheet1/2.jpg`。
- **限定**：① 仅有室外白天；② 两次独立启动，`t0`–`t60` 构图受待机镜头漂移影响不同（见 §2 偏差 3），上表 `w3`/`street` 构图较对齐，`t20`–`t60` 数字仅供参考；③ 因此本结果只能说明「`preserve` 模式在日志中确认生效，且在室外降低补光的两臂中 preserve 臂更亮、暗部抬升」，**不能**据此判断卧室床是否修好，也不是「光照已修好」的证据。**#18 的卧室/室内评价仍为未覆盖。**

---

## 6. C / D 单变量对照（未执行）

- 触发条件：owner 指令「若 B 的床仍发光，做单变量对照 C = B + `LARP_AMBIENT_REFLECTION_CONFIDENCE=1`、`LARP_NORT_GATHER_SPECULAR=off`；D = C + `LARP_NORT_GATHER_SPECULAR=rough`；D 仍失败才试 `translated`；确认日志出现对应实验模式」。
- 实际：B 的床从未被渲染/观察（§2 偏差 1），「仍发光」既不能证实也不能证伪 → 触发前提不成立，**C、D 均未执行**（不是失败，也不是通过；记 **未执行/未覆盖**）。
- 本轮**没有任何一局**设置 `LARP_AMBIENT_REFLECTION_CONFIDENCE`、`LARP_NORT_GATHER_SPECULAR`、`LARP_NORT_ROUGH_SPECULAR_GUARD`（A/B 全部局 env 已核对，42 key 相同；`evidence/env-diff-A-vs-B.txt`）。候选二进制中确含这些开关与日志串（`LARP_AMBIENT_REFLECTION_CONFIDENCE`、`LARP_NORT_GATHER_SPECULAR`、`experimental no-RT FinalGather rough primary lobe selected`、`FinalGather rough primary lobe missing or incompatible; retaining ord…`、`LARP_NORT_ROUGH_SPECULAR_GUARD`），但未被触发，日志中无对应模式证据。
- 按「不要组合实验直到单独判断清楚」：除 #18 两臂（彼此仅差 `PROBE_LIMIT`）外，所有其它运行均未叠加任何实验开关。

---

## 7. owner 指令逐条核对

| # | 要求 | 状态 | 证据 |
|---|---|---|---|
| 1 | 下载 run 52286518488 / artifact 18046988133；核对内外层 SHA256、BUILD-ID、354 shader、启动器与 runtime 一致 | ✅ 通过 | §1；`artifact/candidate-e942f47/`（`DOWNLOAD.txt`、`SHA256SUMS.txt`、`BUILD-ID.txt`、`run-52286518488.json`、`combined-source.txt`） |
| 2 | 不混用旧文件、不发布、不打 tag、不改源码、独立缓存、只用授权存档副本、不中断其他任务 | ✅ 通过 | §1、§2；B 独立目录+独立缓存，每局新复制存档；未改源码/未推 main/无 tag/release；未中断任何进程（用户 GPU 任务仅等待结束后再正式测） |
| 3 | V100：1920×1080、XeSS Balanced、FG off、GI High、RT off、NoMesh；保持现有可运行配置；逐局记录真实生效设置 | ✅ 通过 | §2 实查（`out.txt`/日志/`env.txt`）；逐局 `logs/<G>-<tag>/{env.txt,out.txt}` |
| 4 | 对照官方 v0.9.2-a，同存档/同游戏时间/同地点/同视角；统一清理各组独立进程实验环境变量 | ✅ 通过（可达范围内） | 同一 `data-master` 存档副本；同一白天出生点；同一脚本同路线；每局启动清空 `LARP_*/LMB_*` 后仅注入记录 env；A/B 42 key 相同（仅路径/build 不同） |
| 5 | 禁止强开 BVH/硬件 RT 或伪造 GTX 1080 Ti；128 槽实验只针对 1080 Ti，不测试它 | ✅ 遵守 | `LARP_RT=off`、无 RT/BVH 强制；host RT tier 1.0；`LARP_ADAPTER=V100`；无 1080 Ti/128 槽测试 |
| 6 | 第一优先级：杰森家白天卧室的床；A=0.9.2-a，B=新包默认光照 | ❌ **未覆盖** | 存档无法进入室内（§2 偏差 1）；**未用门廊替代**（§3.1） |
| 7 | 固定视角 0/20/40/60 s 保存原始截图，不能重置 GI | ⚠️ 仅在门廊长椅执行（非卧室）；0/20/40/60 均原始 PNG、无输入、GI 未重置；A 的 t0 为路标视角 | §3.4 `orig/`（`t0/t20/t40/t60` 原始 PNG，`t20–t60` 可对比）；A `t0` 视角异常已披露；**卧室 0/20/40/60 未覆盖** |
| 8 | 转视角拍床、窗台、建筑亮度；检查黑地面、夜间/室内及湿地反射、手机 UI | 部分：床/室内未覆盖；外景窗台/建筑亮度/黑地面（外）/手机 UI 已覆盖；夜间/室内/湿地反射未覆盖 | §3.1–3.3；`screenshots/` |
| 9 | 不能进入卧室明确标记未覆盖，不能用门廊代替 | ✅ 已按此标记 | 本报告与 `STATUS.json`/`summary.json` 均标 `uncovered` |
| 10 | 若 B 的床仍发光做 C/D 单变量（含日志确认），不组合实验直到单独判断清楚 | 未执行（前提不可观察）；无任何实验组合 | §6 |
| 11 | 另测 #18：相同 `LARP_AMBIENT=0.25`、`LARP_AMBIENT_FLOOR=0.01`，仅 `PROBE_LIMIT` 未设 vs `preserve`；不要把调低补光与 probe 修复混为一谈 | 部分：室外两臂已执行并区分（日志+数据分开报告）；卧室/室内未覆盖 | §5：`preserve` 模式日志仅在 s18b；两臂 env 仅差 `PROBE_LIMIT`；未与其它实验组合 |
| 12 | 优先完成视觉截图供主人独立判断 | ✅ 已上传原图/联系表/对照图 | `screenshots/`（PNG 原图 + JPG + contact sheets + compare） |
| 13 | 对画质合格组与 A 做同一路线热缓存性能：45 s 预热 + 60 s 测量，最好 3 次 | ✅ A、B 各 3 次（画质合格仅指「外景覆盖项」；卧室画质未知，已在限制中声明） | §4 |
| 14 | 记录原生 FPS、1% low、P99 帧时、50/100 ms 以上次数、GPU 利用率/显存、Mesh flush、ERROR/freeze/stall、正常退出、实际倍率 1.0 | ✅ 全部有数据 | §4.1–4.5；`logs/<G>-p*/analysis.json`、`logs/<G>-p*/bench-window.csv`、`gpu.csv`、`larp.log` |
| 15 | 崩溃即停组保留日志 | 无崩溃（13/13 `rc=0`） | §2、§4.5 |
| 16 | 上传报告、截图原图、日志、指标汇总到 `workbuddy-queue:workbuddy/results/vodka-113-v100-1228-e942f47/`；不传游戏资产、存档、私密路径、无关数据 | ✅ | 本目录；`REPORT.md`/`summary.json`/`STATUS.json`/`build-info.json`/`logs/`/`screenshots/`/`evidence/`/`artifact/`/`sha256.txt`；已脱敏（`<game>`/`<work>`/`<host>`/`<third-party-process>`），无 EXE/DLL/shader/缓存/完整存档/zip |
| 17 | 写明每组通过/失败/未覆盖及证据 | ✅ | §0、§3–§6、`STATUS.json` `acceptance`/`verdicts`/`uncovered` |
| 18 | 只有床不再发光、窗台无异常闪烁、正常光照、无崩溃且帧率不退化，才允许建议正式发布 | ⛔ 条件未全部满足 → **不建议发布** | 卧室床/室内窗台/室内光照未覆盖；C/D 未做；候选为未发布 dev 迁移包 |

---

## 8. 未覆盖 / 未验证清单（汇总）

1. 杰森家白天卧室的床（bed glow）——未覆盖。
2. 卧室 0/20/40/60 s 固定视角原始截图——未覆盖（仅门廊长椅 0/20/40/60 s）。
3. 室内窗台异常闪烁——未覆盖（仅室外店面窗台/玻璃已覆盖）。
4. 室内光照 / 室内 GI 正常性——未覆盖。
5. 夜间 / 室内、湿地/雨天反射——未覆盖（仅白天外景）。
6. C、D 单变量床发光对照及对应日志模式——未执行（前提不可观察）。
7. #18 probe-limit 的卧室/室内评价——未覆盖（仅室外两臂 + s18b 日志模式确认）。
8. 1080 Ti / 128 槽（明确不在范围）；DRED/GPU 计时/卡计时（未启用）。

---

## 9. 复现与文件清单

- **证据脚本（`evidence/*.txt`）**：`run113.py`（统一环境/逐局启动/bench 采样/窗口关闭）、`cap113.py`（23 阶段视觉路线）、`ctl.py`（交互探索：按键/鼠标/截图/触发捕获/关闭）、`analyze3.py`（指标分析）、`sheets.py`（联系表）、`checkvis.py`（GPU/时序/像素对比）、`sum113.py`（聚合）、`mkresults_113.py`（打包/脱敏）。
- **日志（`logs/<G>-<tag>/`）**：`env.txt`（本局环境，含 `argv`/`gi_quality_requested`）、`out.txt`（实际生效设置）、`larp.log`(+`.gz`)、`run.log`、`cap.log`（视觉/探索局）、`timeline.json`、`analysis.json`（有分析局）、`gpu.csv`、`gpu-procs-redacted.txt`、`bench.cpu.csv.gz`、`bench-window.csv`。`logs/summary_metrics_base11.json` 为 A/B 6 局性能聚合（未含 s18）。`logs/get-runtimes.log`（UTF-8 转码）。
- **证据（`evidence/`）**：`key-lines.txt`（各局关键日志行，含 hitch/stall/#18/灯效/RT 行计数）、`env-diff-A-vs-B.txt`、`visual-compare.json`（A/B 与 #18 的亮度百分位/像素差）。
- **元数据（`artifact/candidate-e942f47/`、`build-info.json`）**：候选/基线哈希、BUILD-ID、354/342 shader 数、run 元数据、CI 日志（`combined-test-logs/*`、`probe-limit-legacy.log`、`probe-limit-preserve.log`、`combined-source.txt`）——均为 CI 文本证据，不含二进制。
- **复现要点（脱敏）**：`<game>\GTA6.Xbox.v1.0.2.1-CYBERLEEK\game_scarlett_master.exe`；`vodka-continued.exe run --execute --console series-s --card-budget 14848 <game exe>`；环境见 `env.txt`；`--warmup 45 --measure 60 --focus`；视觉局加 `LARP_CAPTURE=<rundir>\frames;LARP_CAPTURE_SCENE=1;LARP_CAPTURE_FRAMES=4;LARP_CAPTURE_FULLRES=1`；`#18` 两臂额外 `--extras "LARP_AMBIENT=0.25;LARP_AMBIENT_FLOOR=0.01"`（`s18b` 再加 `;LARP_AMBIENT_PROBE_LIMIT=preserve`）。
- **校验**：`sha256.txt` 列出本目录全部文件哈希。
- **队列说明**：本结果目录由 owner 直接指令产生；未改 `workbuddy/tasks/*`、`workbuddy/README.md` 或 `vodka-v100-20261228-fd5d2b8` 任务状态。
