# LMB 候选 Stage63 · V100 基准：`lmb-dev` `93afb01e`（只读网格对显式宽 scratch 256/128 MiB）对比 Stage62 基线

- 任务：`lmb-v100-20261227-stage63`（`workbuddy-queue` 任务 JSON，`kind=lmb_v100_benchmark`，`schema=1`，owner 提交）
- 结果目录：`workbuddy/results/lmb-v100-20261227-stage63/`（分支 `workbuddy-queue`）
- 候选包：GitHub Actions run `52011987545` / artifact `17938626292`，仓库 `cgz12345/vodka-legacy`，分支 `lmb-dev`，wrapper `93afb01ea37ed83114a4e88470a5f621148629a3`，源码树 `ae7d395a23559e0bb579d4c54d341772d96da07f`（源码提交 `73a881233688557cc29d5c053a7a582fe351dc71`，上游 `eb5ba056…`）；`BUILD.json`：`production_ready=false`、`includes_game_assets=false`、`uses_built_in_shader_translation=true`、`variant="minimal Windows x64; no optional vendor DLLs"`
- 相对 Stage62 的源码差异（本地逐文件 diff 两份 source ZIP）：**仅 `crates/larp-gpu/src/draw.rs` 与 `crates/larp-gpu/src/indirect.rs`**。`draw.rs`：`NOMESH_MAX_SCRATCH` 提到 256 MiB、原 64 MiB 改名 `NOMESH_DEFAULT_MAX_SCRATCH`；`nomesh_scratch_preference()` 增加 `wide` 参数（运行时读 `LMB_NOMESH_WIDE_SCRATCH=="1"`，`OnceLock` 只读一次）：`wide && dedicated>=14 GiB` 时 `headroom>=6 GiB → 256 MiB`、`headroom>=4 GiB → 128 MiB`，否则维持原 64/32/16 MiB 阶梯；新增单测 `nomesh_wide_scratch_retains_full_exact_envelope_and_fallback`（256/128/64 MiB 对应 8/16/32 packets 的精确分组覆盖与回退）。`indirect.rs` 仅单测 cap 矩阵加入 8192/4096。无其它改动。
- 测试机：本机（WorkBuddy local V100 tester，owner 授权，`DESKTOP-07RSBUG`），NVIDIA Tesla V100-SXM2-16GB（`LARP_ADAPTER=V100`，无原生 mesh shader，驱动 582.78），桌面 2560×1440，窗口模式，帧生成关，zh-CN
- 测试时间：2026-12-26 23:21–23:30 UTC（本机 12-27 07:21–07:30）；1 局 60 s 正式计测（`1080p-r1`）+ 1 局短诊断（`diag-d1`，任务允许的 `LMB_NOMESH_METRICS=1` 可选诊断，**不计入计时**）
- 判定：**宽 scratch 显式开启生效且可测：日志 `LMB NoMesh private indirect scratch selected actual=268435456`（256 MiB，是 Stage62 64 MiB 的 4 倍）。世界内帧率从 Stage62 的 0.4 fps 提升到 **0.6–0.7 fps**，帧间隔中位 **1521.6 ms**（Stage62 2313.1–2356.4 ms，**-34%~-35%**），GPU 侧 `ms on the GPU` 中位 1322.9 ms（**-12%~-17%**），recorder packet 中位 259,992.5/区间（Stage62 339,777.5–342,582.5，**约 -24%**）—— 提升真实可测；但仍是约 1.5 s/帧、完全不可玩，**不建议发布**。** 0 ERROR / panic / DRED / GPU_TIMING；拒绝计数与 Stage62 同量级（NoMesh raster link refused 仍 342）。**

## 0. 一句话结论（Stage63 vs Stage62）

| 问题 | 结果 |
|---|---|
| 候选包是否与任务要求一致？ | 是。artifact 归档 sha256 `6ade1e9d06623893917bdf428dae3c0eed80008e3dbf7b54e1532e8a96def166` 与任务一致；内层 dev 包 `lmb-legacy-dev-93afb01ea37e.zip`（sha256 `8c05fcfb…`）与 source 包 `lmb-legacy-source-73a881233688.zip`（`798d0446…`）与包内 `SHA256SUMS.txt` 一致；解包 `bin/larp.exe`（44,918,784 B，sha256 `d3baf78fbe825e2710c2c4a2a95c2d06795f3382e63a6fa6897f34226ce3db6a`）、`larp-launcher.exe`（`097d0df3…`）、`bin/shader_tune_table.json`（`240a83a1…`）、`BUILD.json`/`CREDITS.md`/`DEV-README.txt`/`LICENSE`/`SOURCE-LEDGER.json` 全部 `sha256sum -c` OK；`BUILD.json` wrapper/source_tree 与任务字段逐字一致 |
| 安装与隔离是否合规？ | 是。独立目录 `C:/v100-work-lmb/stage63/`（与 Stage61/62/Vodka 目录分离）；自有缓存 `C:/v100-caches/lmb63`（**未复用** Stage62 的 `lmb62`）；每局独立存档副本 `runs/<tag>/data`（从 `test-1225/shared/data-master` 复制）；未借任何 Vodka 开关/目录；未提交 EXE/DLL/着色器包/缓存/存档 |
| `LMB_NOMESH_WIDE_SCRATCH=1` 是否生效？ | 是。驱动在每局 env 中显式设置 `LMB_NOMESH_WIDE_SCRATCH=1`（不依赖 harness 自动解析 `test.env`）。两局日志均有 `WARN larp_gpu::draw: LMB NoMesh private indirect scratch selected actual=268435456`（256 MiB）；diag-d1 的 recorder `max_scratch_bytes` 12 条区间全部 = **268,435,456 B**（Stage62 为 67,108,864 B = 64 MiB）。按源码只有 `wide=true`（dedicated≥14 GiB 且 headroom≥6 GiB）才走 256 MiB 分支，即该选择行本身证明开关生效（V100 dedicated 16384 MiB；r1 选择前最近一条显存行 own used 1070 MB / 预算 15,376 MB，d1 为 2813 MB / 15,376 MB，headroom 均远高于 6 GiB） |
| 实际 FPS / 帧间隔（1080p） | 1080p-r1（唯一正式计时局，窗口 9 条记录/36 个 present 帧）：**0.6–0.7 fps（中位 0.7；按帧间隔折算 0.657 fps）**；帧间隔中位 **1521.6 ms**（min 1476.2 / max 1565.7，均值 1520.91，present 中位 1521.6，P99 中位 1528.9 / 最大 1565.6）。Stage62：0.4 fps，中位 2313.1–2356.4 ms → **-34.2%~-35.4%** |
| 1% low / 卡顿 | 1% low（粗，最慢 present 1565.6 ms）≈ **0.6 fps**（Stage62 ≈0.4）；≥50 / ≥100 / ≥200 ms 帧 9/9 全部，**0 帧 < 200 ms**；Reflex `slept_ms` 中位 0.00（无主动限帧休眠） |
| GPU busy / wait、GPU 与 CPU 时间 | 每条窗口记录 `the card about 100% busy`（9/9）；`ms on the GPU` 中位 **1322.9 ms**（1300.1–1411.4；Stage62 1496.65–1602.05 → **-11.6%~-17.4%**），占帧间隔 ~87%；CPU `preparing` 中位 **1.6 ms**（1.4–2.3；Stage62 1.6–1.9，持平）。仍 GPU 侧受限 |
| packet / mesh prepare 计数 | diag-d1（`LMB_NOMESH_METRICS=1`，仅验证用）：`compute_packets`=`raster_packets` 窗口 2 条区间 **255,664–264,321（中位 259,992.5）**；整个世界阶段 12 条区间 230,407–407,899（中位 266,110.5）。Stage62 窗口区间 339,777.5–342,582.5 → 窗口中位 **约 -23.5%~-24.1%**（区间时长可比：本局 ~5–6 s，Stage62 ~6.5 s）。`single` 25,859–25,976（Stage62 19,856–19,959.5，+30%）；`refused` 857–907 中位 882（Stage62 571–627，更高）；`multi` 0、`windows` 0、`mapped_windows` 0、`max_recorded_packets` 253（不变）、**`max_scratch_bytes` 268,435,456（256 MiB）**、`record_cpu_ms` 2,356.12–2,531.98（中位 2,444.05，Stage62 3,768–4,104，更低）。读数为 CPU 侧记录命令合计（日志自称 active GPU counts unknown），不是活动 GPU 计数；且区间时长不同，仅作量级对照 |
| VRAM | 窗口 own 中位 **9094 MB**（9022–9224，峰值 9224；预算 15,376 MB），shared 中位 1508 MB（d1 窗口 9145 / 9211）。Stage62 own 7309–7916 MB → **高约 1.18–1.79 GB**（256 MiB scratch 相对 64 MiB 只解释 +192 MiB，其余增长未由日志定位，仅如实报告）。显存仍不紧张（~9.1/15.4 GB） |
| 错误 / 崩溃证据 | 两局 0 条 `ERROR `、0 条 `panicked`、0 条 DRED、0 条 GPU_TIMING；`host pipeline: refused` **1256**（r1）/ **1284**（d1）（全部 0x80070057，Stage62 1262–1278）；`NoMesh raster link refused` **342**/局（全部 `GFX10 code at 0x…: no input row left for emulated mesh corner is not supported`，直方图与 Stage62 一致：0xe5c ×68、0xc2c ×30、0x2b64 ×28、0x68d4 ×24 等；Stage62 342）；`packed sibling refuses` 2418（r1）/ 2436（d1）（Stage62 2428–2448）；`mesh shaders supported=false` 1；自动 NoMesh 路线 1/局；`LMB NoMesh private indirect scratch selected` 1/局 |
| 画面取证 | 两局均有世界截图（same Key Lento 街景）：r1 `warm` 窗口标题 `Americas | larp 1 fps 1513.6 ms/frame 9380 draws/frame`，overlay `1 FPS | 702.7 ms | VRAM 8.8/15G | RAM 22.5G`；d1 `warm` 标题 `larp 1 fps 1491.1 ms/frame 9042 draws/frame`，overlay `2 FPS | 561.5 ms | VRAM 8.8/15G | RAM 22.1G`。overlay 数字为标题自身叠加显示，与日志帧统计口径不同，仅作画面佐证 |
| 结论 | **Stage63 宽 scratch 显式 opt-in 在 V100 上生效（选中 256 MiB），带来可测但有限的改善：0.7 fps（帧间隔 -34%~-35%）、GPU 侧 ms -12%~-17%、recorder packet -24%；但绝对水平仍是 ~1.5 s/帧、不可玩。改善不足以改变“不可发布”的结论；下一步仍需消除每帧 ~9.5k draws 的 NoMesh 模拟量或其他 GPU 侧大项。** 另：全程有 owner 侧第三方 GPU 计算进程在场（脱敏，未触碰），建议空闲 GPU 复核 |

## 1. 包核验、部署与隔离

| 项 | 值 |
|---|---|
| artifact | run `52011987545`（仓库 `cgz12345/vodka-legacy`，分支 `lmb-dev`，conclusion=success），artifact `17938626292`；归档 `artifact-17938626292.zip`（30,396,054 B，本地 `dl-stage63/` 留存，不入包），sha256 `6ade1e9d06623893917bdf428dae3c0eed80008e3dbf7b54e1532e8a96def166`（=任务 `artifact_sha256`） |
| 内层包 | `lmb-legacy-dev-93afb01ea37e.zip` sha256 `8c05fcfbcc2ca133b75a3c6f0514618da2f6bdd8b185e9cbb082548c3a12e0cf`（18,199,851 B）；`lmb-legacy-source-73a881233688.zip` sha256 `798d04467d61c6787b8853d116f668c7bd7d5868d7a313b5d00b2a4a28a15ef9`（12,195,546 B），均与包内 `SHA256SUMS.txt` 一致；dev 包解包至 `C:/v100-work-lmb/stage63/`，source 包解包至 `C:/v100-work-lmb/src-stage63/`（仅供 diff 核对） |
| `bin/larp.exe` | 44,918,784 B，sha256 `d3baf78fbe825e2710c2c4a2a95c2d06795f3382e63a6fa6897f34226ce3db6a`，与 `SHA256SUMS.txt` 一致（与 Stage62 的 44,854,272 B / `71968ddab…` 不同） |
| `larp-launcher.exe` | 10,342,912 B，sha256 `097d0df3cb5b4ffb27eceddcb0b8d70ad262296d191fd30689926dbbd90ad684`，与 `SHA256SUMS.txt` 一致（Stage62 `89685767…`） |
| `bin/shader_tune_table.json` | sha256 `240a83a1675a983f9e458c26fd91ab7d67d2404b33cc01941626553577478e53`，与 `SHA256SUMS.txt` 一致（与 Stage61/62 相同） |
| `BUILD.json` | wrapper_commit `93afb01e…`、source_commit `73a881233688557cc29d5c053a7a582fe351dc71`、source_tree `ae7d395a…`、upstream_commit `eb5ba056…`、`production_ready=false`、`includes_game_assets=false`、`compiled_override_count=0`、`uses_built_in_shader_translation=true`、`variant="minimal Windows x64; no optional vendor DLLs"`（全文见 `artifact/BUILD.json`） |
| 目录与缓存隔离 | 安装 `C:/v100-work-lmb/stage63/`；`LARP_CACHE_DIR=C:\v100-caches\lmb63`（新空目录，独立于 lmb61/lmb62 与 Vodka 的 gpubvh-*）；每局 `runs/<tag>/data/7952987A/` 为独立存档副本；`LARP_HOME=runs/<tag>`；未使用任何 Vodka 目录/开关，未复用 Stage62 缓存 |
| 启动方式 | `stage63\bin\larp.exe run <GAME_EXE> --execute --console series-s --card-budget 14848`；逐局完整 env 写入 `logs/<label>/env.json` |
| 文件入包策略 | 仅文本证据/脱敏日志/截图/元数据；无 EXE/DLL/着色器包/缓存/完整存档；EXE 仅以哈希记录 |

## 2. 方法与偏差披露

**BASE（每局清空 `LARP_*`/`LMB_*` 后设置；均写入 `logs/<label>/env.json`）**：
`LARP_GAME_DIR=<game dir>; LARP_CACHE_DIR=C:\v100-caches\lmb63; LARP_DATA_DIR=<run>\data; LARP_HOME=<run>; LARP_DISPLAY_MODE=windowed; LARP_RESOLUTION=1920x1080; LARP_FRAME_GENERATION=off; LARP_LOG=info; LARP_LANGUAGE=zh-CN; LARP_PROMPTS=auto; LARP_ALLOW_NO_RT=1; LARP_ADAPTER=V100; LARP_CARD_CLOCK=1; LARP_SKIP_NV_PROFILE_PROMPT=1; LMB_NOMESH_WIDE_SCRATCH=1`

- 与 Stage61/Stage62 同一套测试方法/环境/路线（series-s、card-budget 14848、zh-CN、windowed、FG off、1920×1080），保证可比；差异是独立安装 `stage63`、新缓存 `lmb63`、显式 `LMB_NOMESH_WIDE_SCRATCH=1`。任务要求以 Stage62 报告为基线，**未重跑 Stage62**。
- `LMB_NOMESH_WIDE_SCRATCH=1`：任务 `test.env` 指定项；按任务规则由驱动在 env 字典中显式设置（本驱动会先清除继承的 `LMB_*`，再写入该值）。生效证据见 §0 选择行与 recorder `max_scratch_bytes`。
- `LARP_CARD_CLOCK=1`：按文档开启 GPU queue busy-time 采样（`the card about 100% busy` 与 `ms on the GPU`）；不改渲染路径。
- `LARP_SKIP_NV_PROFILE_PROMPT=1`：文档化 QA bypass，绕过 V100 上交互式 NVIDIA 着色器堆（2048 MiB）profile 提示（与 Stage61/62 同）；不改驱动 profile。
- **两局明细**：
  - `1080p-r1`（tag `s63-r1`）：BASE，1920×1080（`out.txt`：`the title's output size this run: 1920x1080 from …settings.ini`）；新空缓存 `lmb63`（冷缓存局）；warmup 45 s + measure 60 s；未开 recorder；**唯一用于计时的局**。
  - `diag-d1`（tag `s63-d1`）：BASE + `LMB_NOMESH_METRICS=1`；1920×1080；热缓存（同一 `lmb63`）；warmup 30 s + measure 15 s；**任务规则允许的可选短诊断，仅用于验证选中 scratch 字节与 packet 计数，不用于计时结论**（其窗口仅 2 条帧记录，帧间隔 1469.5–1475.3 ms 中位 1472.4 ms、GPU 1293.6–1294.1 ms、fps 0.7，与 r1 一致，仅作旁证）。
- **默认存档设置 / Upscaler / FG**：同 Stage61/62：`data-master` settings.ini 默认 `resolution=1920x1080`；saved profile 文本 `upscaler=xess/balanced`，但 minimal 包无 vendor `libxess.dll` → `out.txt` 记 `XeSS not there` / `dlss not used`，实际走内建路径；`LARP_FRAME_GENERATION=off`。`out.txt` 显示调试用 `structure` 默认 `frame_generation=2x` 仅为存档文本，运行期 `frame_generation=off`（`seeded by the environment`）。
- **进世界判定与窗口**：同 Stage61/62：**3D 世界帧 = `draws ≥ 1000`**；`100 ≤ draws < 1000` 记为过场/2D（不计入性能）。窗口 = 首个 3D 世界记录 + warmup 至 +measure。r1 窗口内 **9 条**帧统计行/present 行，覆盖 **36 个** present 帧；0.6–0.7 fps 下 60 s 的全部样本，**1% low / P99 粒度仍偏粗**（每行 ~6.7 s 覆盖 ~4 帧）。
- **收尾**：两局窗口终点后发送 `PostMessage(WM_CLOSE)` 等 30 s；0.6–0.7 fps 下窗口未在 30 s 内退出 → 驱动 `terminate()` 自己的子进程，记为 `rc=1, forced_terminate=true, close_seconds=30`，**不是崩溃**（0 ERROR / 0 panic）。
- **采样与截图**：每 3 s 采 `nvidia-smi`（`gpu.csv`）；标记时刻截桌面（`shots/`：title-ready、world-entry、world-plus10、warm、measure-mid、measure-end）。
- **偏差披露**：
  1. **第三方用户 GPU 计算进程**：两局全程 `nvidia-smi --query-compute-apps` 均列出 owner 侧第三方 GPU 计算进程（脱敏 `<third-party-process>`；显存 ~534 MiB，GPU util 采样 99–100%），另有桌面常驻启动器/覆盖层进程（非测试进程，未触碰）。按协议**未触碰、未终止**；Stage61/62/63 同一背景负载，可作相对比较，但绝对帧时间不能在空闲 GPU 上直接外推。`gpu-procs-redacted.txt` 与 `gpu.csv` 已入包。**建议 owner 空闲 GPU 复核**。
  2. **只做 1 局正式计时**：任务 `min_runs=1, preferred_runs=1`、规则明确“One 1080p baseline-equivalent run; do not repeat 720p or blindly retry”；未做 720p（Stage61/62 已证明 1280×720 零收益且本任务未要求），未重复 r1。
  3. **冷/热缓存各一局**：r1 为新空缓存 `lmb63`（管线 `made=60,627 / loaded_with_blob=5,006 / skipped=5,451`，进世界 186.9 s）；d1 为热缓存（`made=83,319 / loaded_with_blob=31,030 / skipped=385`，进世界 102.1 s）。与 Stage62 冷 197.8 s / 热 109.7–109.8 s 同量级且略快（冷 -10.9 s、热 -7.6 s），缓存状态不影响稳态帧时间结论。
  4. **recorder 读数性质**：`LMB NoMesh recorder interval` 的 packet 计数是 CPU 侧记录/派发命令合计，日志自称 `active GPU counts unknown`，不是 GPU 实际执行的 packet 计数；d1 区间时长 ~5–6 s（其中一条 13 s 跨两段，packet 407,899），Stage62 约 6.5 s，逐区间对比时已注明。
  5. **过场/2D 帧**：r1 进世界前有 1 条（23:24:16.588，24.1 fps / 41.5 ms / 299 draws），不计入世界性能；d1 无。r1 的 `world-entry` 截图即此 2D 过渡画面，3D 世界画面见 `world-plus10` / `warm` / `measure-mid` / `measure-end`。
  6. **未启用**：DRED（0 条）、GPU_TIMING（0 条）、未强制原版 builder、未借 Vodka 开关、未开 Codex、未改 main/release/tag。
  7. **VRAM 上升未归因**：own 中位 9094 MB 比 Stage62 高约 1.2–1.8 GB，宽 scratch（256 MiB）只解释约 +192 MiB；日志未给出其余增长构成，不做推测。

## 3. 关键时刻与启动耗时

| 局（tag） | 启动 UTC | 标题首帧 | NoMesh 路线选中 | 宽 scratch 选中 | 管线 `made`（条） | 管线完成（自启动） | 过场/2D | 首个 3D 世界（自启动） | 结束 |
|---|---|---|---|---|---|---|---|---|---|
| 1080p-r1（`s63-r1`） | 23:21:16 | +11.3 s | +17.7 s（23:21:33.66）`automatic=true packed=true` | 23:24:15.84（+179.7 s）`actual=268435456` | 60,627（resident 660 / blob 5,006 / skipped 5,451） | 23:22:52.66（**+96.7 s**） | 23:24:16.59（24.1 fps / 299 draws） | 23:24:22.901（**+186.9 s**，驱动判定 180.0 s） | total 316.9 s，rc=1 强杀（30 s） |
| diag-d1（`s63-d1`） | 23:26:59 | +9.2 s | +5.7 s（23:27:04.61） | 23:28:35.50（+96.5 s）`actual=268435456` | 83,319（1,770 / 31,030 / 385） | 23:28:11.86（**+72.9 s**） | — | 23:28:41.109（**+102.1 s**，驱动判定 101.6 s） | total 178.6 s，rc=1 强杀（30 s） |

共同事件：每局 1 条 `host device: mesh shaders supported=false`；1 条 `LMB NoMesh private indirect scratch selected actual=268435456`；2 条 `audio spatial stream activated`（48000 Hz）；1 条 `pipelines: every queued one is made`（弃帧行 `M being made` 恒为 0）。
读法：r1 冷缓存 +186.9 s 进世界、d1 热缓存 +102.1 s，均与 Stage62（197.8 s / 109.7–109.8 s）同量级且略快；宽 scratch 选中发生在管线完成之后、进世界之前，未引入额外等待或重试。

## 4. 世界内性能总表（Stage63，并与 Stage62 基线对照）

窗口 = 首个 3D 世界记录 +warmup 至 +measure；r1 为 +45/+60 s（n=9 条，覆盖 36 present 帧），d1 为 +30/+15 s（n=2，仅诊断）。

| 指标 | 1080p-r1（s63-r1，**计时局**） | diag-d1（s63-d1，**非计时**） | Stage62 基线（1080p，3 局） | Stage63 vs Stage62 |
|---|---|---|---|---|
| 实际输出分辨率（out.txt 证） | 1920×1080 | 1920×1080 | 1920×1080 | 同 |
| `LMB_NOMESH_WIDE_SCRATCH` / 实际选中 scratch | `1` / **268,435,456 B（256 MiB）** | `1` / **268,435,456 B**（recorder 12 条区间均同） | 未设 / 64 MiB（67,108,864 B） | **×4（256 MiB）** |
| FPS（窗口记录） | **0.6–0.7（中位 0.7；折算 0.657）** | 0.7（2/2） | 0.4（8/8，折算 0.424–0.432） | **约 +52%~+55%** |
| 帧间隔 ms：中位 / 均值 / 范围 | **1521.6** / 1520.91 / 1476.2–1565.7 | 1472.4 / 1472.4 / 1469.5–1475.3 | 2313.1–2356.4（中位）/ 均值 2321.11–2357.61 / 范围 2306–2396 | **-34.2%~-35.4%** |
| 1% low（粗，按最慢 present） | ≈**0.6 fps**（最慢 1565.6 ms） | ≈0.7（1485.6 ms） | ≈0.4 fps | ≈+50% |
| P95（present 行中位） | —（present 中位 1521.6） | — | 2348.96–2383.85 ms | — |
| P99（present 行中位 / 最大） | 1528.9 / 1565.6 ms | 1482.45 / 1485.6 ms | 2331.7–2364.35 / 2365.1–2395.9 ms | 约 -34%~-35% |
| ≥50 / ≥100 / ≥200 ms 帧 | 9/9 全部 | 2/2 | 8/8 全部 | 均无 <200 ms 帧 |
| draws/帧（中位，范围） | **9533**（9290–9861） | 9056（9047–9065） | 9231.5–9273（9138–9562） | +2.8%~+3.3% |
| GPU 侧 ms/帧（`ms on the GPU` 中位 / 最大） | **1322.9** / 1411.4 | 1293.85 / 1294.1 | 1496.65–1602.05 | **-11.6%~-17.4%** |
| CPU `preparing` ms（中位） | 1.6（1.4–2.3） | 2.2 | 1.6–1.9 | 持平 |
| dropped（无 host pipeline）/ 帧（中位） | 30（29–46，M being made=0） | 38.5 | 27.5–36.5 | 同量级 |
| indirect executions / 帧（中位） | 214（208–229） | 221.5 | 195.5–212.5 | 略高 |
| GPU busy | the card about 100% busy ×9 | ×2 | ×8 | 同 |
| Reflex slept_ms（中位 / 最大） | 0.00 / 0.01 | 0.01 / 0.01 | 0.00 / 0.01 | 同（无限帧休眠） |
| VRAM own 中位 / 最大 MB（预算 15,376） | **9094** / 9224（范围 9022–9224） | 9145 / 9211 | 7309–7916 / 7468–7930 | **约 +1.18~+1.79 GB** |
| VRAM shared 中位 MB | 1508 | 1547 | 1771–2094 | 略低 |
| recorder compute/raster packets 中位（每区间） | —（未开 recorder） | **259,992.5**（窗口 255,664–264,321；12 条世界区间 230,407–407,899，中位 266,110.5） | 339,777.5–342,582.5 | **约 -23.5%~-24.1%**（窗口中位） |
| recorder refused / single / multi / windows（中位） | — | 882 / 25,917.5 / 0 / 0（窗口 2 条；12 条区间 single 25,721–40,028、refused 854–1,317） | 571–627 / 19,856–19,959.5 / 0 / 0 | refused 更高（+40%~+54%）、single 更高（+30%） |
| recorder max_recorded_packets / max_scratch_bytes | — | 253 / **256 MiB（268,435,456）** | 253 / 64 MiB（67,108,864） | scratch **×4** |
| recorder record_cpu_ms（中位，每区间） | — | 2,444.05（窗口 2,356.12–2,531.98；12 条 2,224.98–4,425.07） | 3,768.43–4,104.31 | 更低（约 -35%~-40%） |

差异读法（Stage63 − Stage62，实测）：
- **宽 scratch 真正生效：** `actual=268435456` 选择行 + recorder `max_scratch_bytes` 256 MiB 双证；该分支仅在 `wide=true` 且 dedicated≥14 GiB、headroom≥6 GiB 时可达。
- **帧时间实质下降：** 帧间隔中位 1521.6 ms vs 2313.1–2356.4 ms（-34%~-35%），日志 fps 由 0.4 升至 0.6–0.7。
- **GPU 侧 ms 同向下降但幅度较小：** 1322.9 ms vs 1496.65–1602.05 ms（-12%~-17%），GPU busy 仍 100%；CPU 侧 prepare 仍 ~1.6 ms。总帧时间降幅大于 GPU 侧降幅，差值落在呈现/等待相位，未进一步归因。
- **recorder packet 计数约 -24%：** 259,992.5 vs 339,777.5–342,582.5（每区间；区间时长可比）。`single` 反而更高（25,917.5 vs 19,856–19,959.5）、`refused` 更高（882 vs 571–627）—— packet 减少的具体构成（哪些类别的 packet 合并/消失）在 CPU 侧记录计数上无法拆分，仅如实报告。
- **VRAM own 上升约 1.2–1.8 GB**：与更大的 scratch 一致的方向，但 256 MiB vs 64 MiB 只解释 +192 MiB；其余未定位。
- **错误/拒绝计数基本持平：** NoMesh raster link refused 342（完全相同的原因直方图）；host pipeline refused 1256/1284 vs 1262–1278（r1 略低、d1 略高，同量级）；packed sibling 2418/2436 vs 2428–2448（同量级）。
- **综合：Stage63 的显式宽 scratch 把 V100 世界帧从 ~2.33 s 压到 ~1.52 s（0.4 → 0.65 fps），是自 Stage41→Stage61 以来第一次在帧时间上可测的改善；但离可玩（≥30 fps）仍差约 45 倍，且 onward 收益需要继续削减每帧 ~9.5k draws 的 NoMesh 模拟工作量。**

## 5. 证据计数（逐局，来自日志全文统计）

| 计数 | 1080p-r1（s63-r1） | diag-d1（s63-d1） | Stage62（1080p 3 局） |
|---|---|---|---|
| `host pipeline: refused`（0x80070057） | 1256 | 1284 | 1262–1278 |
| `NoMesh raster link refused` | 342 | 342 | 342 |
| `packed sibling refuses` | 2418 | 2436 | 2428–2448 |
| `LMB NoMesh: real enhanced compute/raster route selected` | 1 | 1 | 1 |
| `LMB NoMesh private indirect scratch selected`（`actual=268435456`） | 1 | 1 | 1（Stage62 无 `actual=` 字段） |
| `mesh shaders supported=false` | 1 | 1 | 1 |
| `pipelines: every queued one is made` | 1 | 1 | 1 |
| `audio spatial stream activated` | 2 | 2 | 2 |
| `DRED` / `GPU_TIMING` | 0 / 0 | 0 / 0 | 0 / 0 |
| `ERROR ` / `panicked` | 0 / 0 | 0 / 0 | 0 / 0 |

NoMesh raster link 拒绝原因直方图（两局一致，共 342 条，~30 个 GFX10 偏移）：`0xe5c` ×68、`0xc2c` ×30、`0x2b64` ×28、`0x68d4` ×24、`0x65fc` ×18 为主，其余单偏移个位数（详见各局 `analysis.json` 的 `evidence.refusal_reasons`）。与 Stage62 完全一致（本轮改动未触及这些链路的拒绝路径）。

## 6. 限制与未覆盖

- 第三方用户 GPU 计算进程全程在场（见 §2 偏差 1）：测量是在非独占背景下的相对比较，Stage61/62/63 同条件可比；绝对帧时间不可直接在空闲 GPU 外推，建议空闲复核。
- 0.6–0.7 fps 下 60 s 只有 9 条统计行 / 36 个 present 帧，1% low / P99 粒度粗（每行 ~6.7 s、~4 帧）。
- 正式计时仅 1 局（任务 `min_runs=1`）；diag-d1 仅 2 条窗口记录，只用于 scratch/packet 证据，不用于计时。
- recorder 计数为 CPU 侧记录命令合计（`active GPU counts unknown`），非活动 GPU 计数；d1 区间时长（~5–6 s）与 Stage62（~6.5 s）略有差异，packet 对比按区间与中位保守表述；packet 下降的类别构成未细分。
- 运行结束为 WM_CLOSE 30 s 超时后终止自己的子进程（rc=1）；非崩溃（0 ERROR / 0 panic / 0 DRED / 0 GPU_TIMING）。
- 未测 720p（本任务未要求；Stage61/62 已证无收益）；未测其它场景/路线（仅 series-s Key Lento 街景）；未用 DRED / GPU_TIMING / 原版 builder。
- 宽 scratch 的 `headroom` 判定依赖运行期 DXGI 预算（选择前显存行：r1 own used 1070 MB、d1 2813 MB，预算均 15,376 MB）；若换成显存更紧的场景或其它卡，可能回落到 128/64 MiB 分支，本报告只覆盖本机本场景。
- 未做视觉正确性判定：截图显示与 Stage62 相同的 Key Lento 街景，但 256 MiB scratch 下画面是否逐像素等价、是否存在分组错位/几何瑕疵，本测试未做差异比对，不做推断。

## 7. 结论

1. Stage63（`93afb01e`，artifact `17938626292`，sha 已核验）在 V100 上以 `LMB_NOMESH_WIDE_SCRATCH=1` 运行：两局均进入并渲染 3D 世界（Key Lento 街景），0 ERROR / 0 panic / 0 DRED / 0 GPU_TIMING。
2. 宽 scratch **生效**：`selected actual=268435456`（256 MiB，×4 Stage62 的 64 MiB），recorder `max_scratch_bytes` 12 条区间全部 268,435,456。
3. **改善可测但不足以可玩**：1080p 世界 0.6–0.7 fps、帧间隔中位 1521.6 ms（Stage62 2313–2356 ms，-34%~-35%）、GPU 侧 1322.9 ms（-12%~-17%）、packet 中位 259,992.5/区间（-24%）；仍 100% GPU busy、CPU prepare ~1.6 ms、~9.5k draws/帧、0 帧 <200 ms。
4. VRAM own 9094 MB（+1.2–1.8 GB），显存仍不紧张；拒绝计数（NoMesh raster 342、host pipeline 1256/1284、packed sibling 2418/2436）与 Stage62 同量级。
5. **不建议发布**：绝对性能仍 ~1.5 s/帧。下一步方向不变——削减每帧 ~9.5k draws 的 NoMesh 模拟量 / GPU 侧 ~1.3 s 工作量，或走真正原生 GPU 路径。
6. 全程有 owner 侧第三方 GPU 计算进程在场（脱敏，未触碰）；建议在空闲 GPU 上复核一轮帧时间绝对值。
