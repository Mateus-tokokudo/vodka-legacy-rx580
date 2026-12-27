# LMB 候选 Stage64 · V100 基准：`lmb-dev` `83b40b32`（饱和私有 corner 行共享）对比 Stage63 基线

- 任务：`lmb-v100-20261227-stage64`（`workbuddy-queue` 任务 JSON，`kind=lmb_v100_benchmark`，`schema=1`，owner 提交；`lmb-v100-20261227-stage65-admitted` 与 `vodka-v100-20261227-fdcc47a` 的前置 `stage65-admitted` 尚无终态，故本轮执行最老可执行的 Stage64）
- 结果目录：`workbuddy/results/lmb-v100-20261227-stage64/`（分支 `workbuddy-queue`）
- 候选包：GitHub Actions run `52018943449` / artifact `17940207789`，仓库 `cgz12345/vodka-legacy`，分支 `lmb-dev`，wrapper `83b40b32a3055e909eb3199510f87adbe5ee2eba`，源码树 `0f55c35d4853c1d865581d3f26236e9063d2278a`（源码提交 `e83da0d4b8beae40a4444c468cc32c7fa82af2d4`，上游 `eb5ba056…`）；`BUILD.json`：`production_ready=false`、`includes_game_assets=false`、`uses_built_in_shader_translation=true`、`variant="minimal Windows x64; no optional vendor DLLs"`
- 相对 Stage63 的源码差异（本地逐文件 diff 两份 source ZIP）：**仅 `crates/larp-shader/src/emit/lower.rs`**。新增 `emulated_corner_spare_row()`：32 个完整输入行占满后，允许把 emulated mesh corner 的输入共享到一条已私有的 emulated-corner 行上（要求同一全宽类型 `comp` 为 4/5/9、非 packed、非 half、`cols` 不越界、`interp==1`、占用者均为 `EMULATED_CORNER` 且物理列互不相交）；`emulated_corner_input()` 在 `emulated_input_row()` 失败时回退到它，仍失败才返回 `"no input row left for emulated mesh corner"`。新增 2 个单测（`saturated_private_corner_rows_share_only_disjoint_full_width_columns`、`saturated_private_corner_ps_and_mesh_producer_validate`）。无其它改动。
- 测试机：本机（WorkBuddy local V100 tester，owner 授权，`DESKTOP-07RSBUG`），NVIDIA Tesla V100-SXM2-16GB（`LARP_ADAPTER=V100`，无原生 mesh shader，驱动 582.78），桌面 2560×1440，窗口模式，帧生成关，zh-CN
- 测试时间：2026-12-27 00:20–00:30 UTC（本机 12-27 08:20–08:30）；1 局 60 s 正式计测（`1080p-r1`，冷缓存）+ 1 局短诊断（`diag-d1`，任务允许的 `LMB_NOMESH_METRICS=1` 可选诊断，**不计入计时**）
- 判定：**负结果（零效果）。** Stage64 的饱和私有 corner 行共享在 V100 上**没有减少任何一条** `no input row left for emulated mesh corner` 拒绝：两局均仍为 **342** 条，24 条不同报文、偏移直方图与 44 个 hash 多重集与 Stage63 **逐条完全一致（解决 0 条）**；PSO E_INVALIDARG（`host pipeline: refused error=参数错误。 (0x80070057)`）1256/1284 也**完全不变**。帧间隔 1521.6 → **1548.35 ms（+1.8%，无改善）**，GPU 侧 1322.9 → 1371.3 ms（+3.7%），recorder packet +2.7%，仍 0.6–0.7 fps、完全不可玩，**不建议发布**。0 ERROR / panic / DRED / GPU_TIMING。

## 0. 一句话结论（Stage64 vs Stage63）

| 问题 | 结果 |
|---|---|
| 候选包是否与任务要求一致？ | 是。artifact 归档 sha256 `9038e3b8fae8f80a7875fd309d2a5497c74f0933a647f9d6b129ba875cb54d43` 与任务一致；解包后 `bin/larp.exe`（44,919,296 B，sha256 `ed8275ddbfccecb0ceb2093e10016fd9c5e9aa6e488fc1a3be345eb6a9d822c1`）、`larp-launcher.exe`（10,342,912 B，`b5fa3ff8…`）、`bin/shader_tune_table.json`（`240a83a1…`）、`BUILD.json`/`CREDITS.md`/`DEV-README.txt`/`LICENSE`/`SOURCE-LEDGER.json` 全部 `sha256sum -c` OK；`BUILD.json` wrapper/source_tree 与任务字段逐字一致 |
| 安装与隔离是否合规？ | 是。独立目录 `C:/v100-work-lmb/stage64/`（与 Stage61/62/63/Vodka 分离）；自有缓存 `C:/v100-caches/lmb64`（新空目录，未复用 `lmb63`）；每局独立存档副本 `runs/<tag>/data`（从 `test-1225/shared/data-master` 复制）；未借任何 Vodka 开关/目录；未提交 EXE/DLL/着色器包/缓存/存档 |
| 是否进入并渲染 3D 世界？ | 是，两局都进入（`draws>=1000` 的 3D 世界帧：r1 21 条、d1 11 条），截图均为 Key Lento 街景。r1 首次 3D 世界帧 +184.3 s（司机记录 183.9 s）、d1 暖缓存 +102.2 s |
| 实际 FPS / 帧间隔（1080p） | 1080p-r1（唯一正式计时局，60 s 窗口 10 条记录 / 40 个 present 帧）：显示 fps **0.6–0.7（中位 0.6；按帧间隔折算 0.646 fps）**；帧间隔中位 **1548.35 ms**（1512.7–1577.1，均值 1544.26），present 中位 1542.85 ms，P99 中位 **1553.95 ms**（max 1602.2）。Stage63：0.6–0.7（中位 0.7；0.657 fps），1521.6 ms（1476.2–1565.7），P99 1528.9（max 1565.6）→ **+1.8% 更慢，无改善** |
| 1% low / 卡顿 | 1% low（粗，最慢 present 1602.2 ms）≈ **0.6 fps**（Stage63 ≈0.6）；≥50 / ≥100 / ≥200 ms 帧 10/10 全部，**0 帧 < 200 ms**；窗口内无 50 ms 级卡顿概念可言（每帧 ~1.5 s） |
| GPU busy / wait、GPU 与 CPU 时间 | 每条窗口记录 `the card about 100% busy`（10/10）；`ms on the GPU` 中位 **1371.3 ms**（1343.8–1440.0，Stage63 1322.9 / 1300.1–1411.4 → **+3.7%**），占帧间隔 ~88.6%；CPU `preparing` 中位 **1.65 ms**（1.3–3.5；Stage63 1.6，持平）。仍 GPU 侧受限；`card wait ended what="the relay"` 为每帧 ~1.0–1.16 s 的正常 GPU 等待采样，无 stall/freeze |
| packet / mesh prepare 计数 | diag-d1（`LMB_NOMESH_METRICS=1`，仅验证用）：`compute_packets`=`raster_packets` 窗口 2 条区间 **261,485–272,638（中位 267,061.5）**；世界阶段 11 条区间含进/出世界离群（161,371 与 602,958），中位 266,487。Stage63 d1：窗口 255,664–264,321（中位 259,992.5），世界阶段中位 266,110.5 → **+2.7%**。`single` 26,437–26,705（中位 26,571；Stage63 25,917.5，**+2.5%**）；`refused` 767–816 中位 791.5（Stage63 882，**-10.3%**）；`multi` 0、`windows` 0、`mapped_windows` 0、`max_recorded_packets` 253（不变）、`max_scratch_bytes` **268,435,456（256 MiB，不变）**、`record_cpu_ms` 2,334.79–2,495.45（中位 2,415.12，Stage63 2,444.05，-1.2%）。读数为 CPU 侧记录命令合计（日志自称 active GPU counts unknown），不是活动 GPU 计数 |
| VRAM | 窗口 own 中位 **9113 MB**（8985–9242，峰值 9242；预算 15,376 MB），shared 中位 1646 MB；d1 own 中位 8984 MB（max 9048）。Stage63：r1 9094（max 9224）、d1 9145（max 9211）→ **基本持平（~±0.2 GB 内）** |
| corner signature 拒绝（本轮核心指标） | `NoMesh raster link refused` **342 条/局**（r1 与 d1 均 342），全部为 `GFX10 code at 0x…: no input row left for emulated mesh corner is not supported`；24 条不同偏移报文、偏移直方图（0xe5c ×68、0xc2c ×30、0x2b64 ×28、0x68d4 ×24、0x65fc ×18、0xec0 ×18、0x6848 ×18、0x2b3c ×16 …）、44 个不同 hash 与 Stage63 **完全一致，解决 0 条、新增 0 条**。完整报文见 `evidence/refusal-reasons.json`、`logs/*/larp.log.gz` |
| PSO E_INVALIDARG 计数 | `host pipeline: refused error=参数错误。 (0x80070057)`（0x80070057 = E_INVALIDARG）：r1 **1256**、d1 **1284**，与 Stage63 r1 1256 / d1 1284 **完全相同**；日志中无字面 `E_INVALIDARG` 字符串（0 条），全部为该 HRESULT 文本。`packed sibling refuses`：r1 2412 / d1 2430（Stage63 2418 / 2436，各 **-6**，-0.25%） |
| 错误 / 崩溃证据 | 两局 0 条 `ERROR `、0 条 `panicked`、0 条 DRED、0 条 GPU_TIMING；无 device removed / TDR；两局均 WM_CLOSE 30 s 超时后由驱动强制终止自身子进程 rc=1（非崩溃） |
| 画面取证 | 两局均有世界截图（同一 Key Lento 街景：`welcome to Key Lento` 路牌与花丛）；`screenshots/1080p-r1/` 与 `screenshots/diag-d1/` 各 6 张（title-ready、world-entry、world-plus10、warm、measure-mid、measure-end）。r1 `warm` 窗口标题 `Americas \| larp 1 fps 1515.2 ms/frame 9429 draws/frame` |
| 结论 | **Stage64 饱和私有 corner 行共享对 V100 无效：342 条 `no input row left for emulated mesh corner` 拒绝原样保留（报文/偏移/hash 多重集全同），PSO E_INVALIDARG 1256/1284 不变，帧时间 +1.8%（无改善）、GPU ms +3.7%、packet +2.7%；仍 0.6–0.7 fps、不可玩，不可发布。** 另：全程有 owner 侧第三方 GPU 计算负载在场（脱敏，未触碰），建议空闲 GPU 复核 |

## 1. 包核验、部署与隔离

| 项 | 值 |
|---|---|
| artifact | run `52018943449`（仓库 `cgz12345/vodka-legacy`，分支 `lmb-dev`），artifact `17940207789`；归档 `artifact-17940207789.zip`（30,398,080 B，本地 `dl-stage64/` 留存，不入包），sha256 `9038e3b8fae8f80a7875fd309d2a5497c74f0933a647f9d6b129ba875cb54d43`（=任务 `artifact_sha256`） |
| 内层包 | `lmb-legacy-dev-83b40b32a305.zip` sha256 `c93b67895e45837fd138e6deb7f65623806ba552aefb094e3fd67900e6cd96fd`；`lmb-legacy-source-e83da0d4b8be.zip` sha256 `d3d91e054b58569d627f300429a30d0b5addb022afc493585c329b5d2147f0c0`，均与包内 `SHA256SUMS.txt` 一致；dev 包解包至 `C:/v100-work-lmb/stage64/`，source 包解包至 `C:/v100-work-lmb/src-stage64/`（仅供 diff 核对） |
| `bin/larp.exe` | 44,919,296 B，sha256 `ed8275ddbfccecb0ceb2093e10016fd9c5e9aa6e488fc1a3be345eb6a9d822c1`（与 Stage63 的 44,918,784 B / `d3baf78f…` 不同），与 `SHA256SUMS.txt` 一致 |
| `larp-launcher.exe` | 10,342,912 B，sha256 `b5fa3ff8981959e7faa121aaa21f1ff46b3773b4cf91578cae4d1d98f82df810`，与 `SHA256SUMS.txt` 一致 |
| `bin/shader_tune_table.json` | sha256 `240a83a1675a983f9e458c26fd91ab7d67d2404b33cc01941626553577478e53`，与 `SHA256SUMS.txt` 一致（与 Stage61–63 相同） |
| `BUILD.json` | wrapper_commit `83b40b32…`、source_commit `e83da0d4b8beae40a4444c468cc32c7fa82af2d4`、source_tree `0f55c35d…`、upstream_commit `eb5ba056…`、`production_ready=false`、`includes_game_assets=false`、`compiled_override_count=0`、`uses_built_in_shader_translation=true`、`variant="minimal Windows x64; no optional vendor DLLs"`（全文见 `artifact/BUILD.json`） |
| 目录与缓存隔离 | 安装 `C:/v100-work-lmb/stage64/`；`LARP_CACHE_DIR=C:\v100-caches\lmb64`（新空目录，独立于 lmb61/lmb62/lmb63 与 Vodka 的 gpubvh-*）；每局 `runs/<tag>/data/7952987A/` 为独立存档副本；`LARP_HOME=runs/<tag>`；未使用任何 Vodka 目录/开关，未复用 Stage63 缓存 |
| 启动方式 | `stage64\bin\larp.exe run <GAME_EXE> --execute --console series-s --card-budget 14848`；逐局完整 env 写入 `logs/<label>/env.json`（`LMB_NOMESH_WIDE_SCRATCH=1` 由驱动显式设置，继承的 `LMB_*`/`LARP_*` 先清空） |
| 文件入包策略 | 仅文本证据/脱敏日志（gzip）/截图/元数据；无 EXE/DLL/着色器包/缓存/完整存档；EXE 仅以哈希记录；gpu-procs 已脱敏为 `<third-party-process>` |

## 2. 方法与偏差披露

- 任务要求：1920×1080（LMB 相同 profile）、FG off、同 Stage63 世界场景（Key Lento 街）、独立存档副本与独立缓存；`measure_seconds=60`、`min_runs=1`、`preferred_runs=1`；1 局基线等价正式局 + 任务允许的短 `LMB_NOMESH_METRICS=1` 诊断（不计时）；无 720p 复测、无盲目重试。
- 执行：`python run_lmb64.py --tag s64-r1 --warmup 45 --measure 60`（冷缓存 lmb64，进世界后 45 s 暖机 + 60 s 计测，无 recorder）；`python run_lmb64.py --tag s64-d1 --warmup 30 --measure 15 --extras LMB_NOMESH_METRICS=1`（暖缓存，诊断，不计时）。
- 计数口径：3D 世界帧 = `draws>=1000`；本两局无 `100<=draws<1000` 的过场/2D 记录（r1 0、d1 0）。帧间隔取日志 `host: x fps, y ms/frame (... z ms on the GPU ...), N draws/frame`；present 分布取 `times between presents over N frames` 行；VRAM 取 `card memory` 行 own in use；拒绝计数为日志全文逐条统计（analyzer `analyze_lmb64.py`，与 Stage63 同一脚本同一正则，确保可比）。
- E_INVALIDARG：日志以中文系统错误文本 `参数错误。 (0x80070057)` 输出，0x80070057 即 E_INVALIDARG；字面量 `E_INVALIDARG` 出现 0 次，报告按 HRESULT 计数。
- 源码 diff：`diff -rq src-stage63 src-stage64` 仅 `crates/larp-shader/src/emit/lower.rs` 一处不同；已核对 `zip` 时间戳一致仅内容差异。

## 3. 关键时刻与启动耗时

| 指标 | s64-r1（冷） | s64-d1（暖） | Stage63 r1（冷） |
|---|---|---|---|
| 首条帧统计（title） | +9.2 s | +10.2 s | +11.3 s |
| 首次 3D 世界帧（从 launch） | **+184.3 s**（driver 183.9 s） | **+102.2 s**（driver 101.8 s） | +186.9 s（暖 102.1 s） |
| 计测窗口 | 进世界后 45–105 s（10 条记录 / 40 present 帧） | 进世界后 30–45 s（2 条记录 / 8 present 帧） | 45–105 s（9 条 / 36 帧） |
| 总时长 / 返回码 | 320.8 s / rc=1（WM_CLOSE 30 s 超时后强制终止） | 178.7 s / rc=1（同上） | 316.9 s / rc=1（同上） |
| cache | 冷（新 `C:/v100-caches/lmb64`） | 暖（同缓存） | 冷（新 `lmb63`） |
| scratch 选择行 | `actual=268435456` | `actual=268435456` | `actual=268435456` |

## 4. 世界内性能总表（Stage64，并与 Stage63 基线对照）

| 指标（窗口内） | **s64-r1（1080p 正式）** | s64-d1（诊断，不计时） | Stage63 r1 | Stage64 vs Stage63 |
|---|---|---|---|---|
| 窗口记录数 / present 帧 | 10 / 40 | 2 / 8 | 9 / 36 | — |
| 显示 fps（记录） | 0.6–0.7（中位 **0.6**，均值 0.63） | 0.7 | 0.6–0.7（中位 0.7） | — |
| fps（按帧间隔折算） | 0.646 | 0.663 | 0.657 | **-1.7%** |
| 帧间隔中位（ms） | **1548.35**（1512.7–1577.1） | 1508.3（1501.3–1515.3） | 1521.6（1476.2–1565.7） | **+1.8%（更慢）** |
| 帧间隔均值（ms） | 1544.26 | 1508.3 | 1520.91 | +1.5% |
| present 中位（ms） | 1542.85 | 1518.3 | 1521.6 | +1.4% |
| P99（ms，中位 / max） | **1553.95 / 1602.2** | 1525.35 / 1527.5 | 1528.9 / 1565.6 | +1.6% |
| 1% low（粗，fps） | ~0.6 | ~0.7 | ~0.6 | 持平 |
| ≥50 / ≥100 / ≥200 ms 帧 | 10/10 全部 | 2/2 全部 | 9/9 全部 | — |
| `ms on the GPU` 中位（ms） | **1371.3**（1343.8–1440.0） | 1336.9（1324.1–1349.7） | 1322.9（1300.1–1411.4） | **+3.7%** |
| CPU `preparing` 中位（ms） | 1.65（1.3–3.5） | 2.05 | 1.6（1.4–2.3） | 持平 |
| draws/frame 中位 | **9632.5**（9436–9940） | 9352（9281–9423） | 9533（9290–9861） | +1.0% |
| dropped（无 host pipeline）/ 帧 | 43（40–50） | 36.5 | 43 | 持平 |
| GPU busy | 100% busy（10/10） | 100% busy（2/2） | 100% busy | — |
| VRAM own 中位 / max（MB） | **9113 / 9242**（预算 15,376） | 8984 / 9048 | 9094 / 9224 | 持平（+0.2%） |
| recorder compute=raster packets（窗口） | 未开（见 d1） | **261,485–272,638（中位 267,061.5）** | 255,664–264,321（中位 259,992.5，d1） | **+2.7%** |
| recorder single / refused（窗口） | — | 26,571 / 791.5 | 25,917.5 / 882 | +2.5% / -10.3% |
| `max_scratch_bytes` / `record_cpu_ms` | — | 268,435,456 / 2,415.12 | 268,435,456 / 2,444.05 | 不变 / -1.2% |

> packet / recorder 数字为 CPU 侧记录命令合计（日志自称 active GPU counts unknown），且 d1 窗口仅 2 条区间（15 s 计测），只作量级对照，不用于计时。

## 5. 证据计数（逐局，来自日志全文统计）

| 证据项 | s64-r1 | s64-d1 | Stage63 r1 / d1 | 判读 |
|---|---|---|---|---|
| `NoMesh raster link refused`（corner 报文） | **342** | **342** | 342 / 342 | **完全不变**；24 条报文/44 个 hash/偏移直方图与 Stage63 r1 **完全一致** |
| `host pipeline: refused`（0x80070057 = E_INVALIDARG） | **1256** | **1284** | 1256 / 1284 | **完全不变** |
| `NoMesh packed sibling refuses` | 2412 | 2430 | 2418 / 2436 | 各 -6（-0.25%，量级不变） |
| `LMB NoMesh: real enhanced compute/raster route selected` | 1 | 1 | 1 / 1 | 自动路线选中 |
| `LMB NoMesh private indirect scratch selected actual=268435456` | 1 | 1 | 1 / 1 | 256 MiB 宽 scratch 生效 |
| `mesh shaders supported=false` | 1 | 1 | 1 / 1 | V100 无原生 mesh shader |
| `pipelines: every queued one is made` | 1 | 1 | 1 / 1 | — |
| `audio spatial stream activated` | 2 | 2 | 2 / 2 | — |
| `DRED` / `GPU_TIMING` | 0 / 0 | 0 / 0 | 0 / 0 | 任务禁止项未启用 |
| `panicked` / `ERROR ` | 0 / 0 | 0 / 0 | 0 / 0 | 无崩溃 |
| device removed / TDR | 0 | 0 | 0 | 无 |

corner 拒绝报文（与 Stage63 相同，节选；全部 24 条见 `evidence/refusal-reasons.json`）：
- `GFX10 code at 0xe5c: ...` ×68；`0xc2c` ×30；`0x2b64` ×28；`0x68d4` ×24；`0x65fc` ×18；`0xec0` ×18；`0x6848` ×18；`0x2b3c` ×16；`0x6900` ×12；`0x6840` ×12；`0x6b7c` ×12；`0x56bc` ×12；`0x2c38`/`0x5a24`/`0x576c`/`0x5a54`/`0x575c`/`0x561c` 各 ×8；`0x6404` ×6；`0x66a4`/`0x62e4`/`0x6744`/`0x625c`/`0x69dc` 各 ×4。24 条报文合计 342，报文全文均为 `GFX10 code at 0x…: no input row left for emulated mesh corner is not supported`

## 6. 并发负载披露（脱敏）

- 两局运行期间 `nvidia-smi` 计算进程列表显示本机存在第三方用户 GPU 计算负载（脱敏为 `<third-party-process>`，非本次测试、未触碰未中止）以及桌面常驻启动器/覆盖层进程（同样脱敏）；`gpu.csv` 采样 util 中位 99%（min 3%，首尾采集）、`memory.used` 534–12,057 MiB（含本测试自身 ~9 GB）、功耗中位 ~73–74 W。
- 按协议不停止、不修改该负载；与 Stage61–63 处于同一背景负载下，相对差值可比，但绝对帧时间建议 owner 在空闲 GPU 复核。原始与脱敏后的进程列表见 `logs/<label>/gpu-procs-redacted.txt`、`gpu.csv`。

## 7. 限制与未覆盖

1. **零效果的原因未由日志直接给出**：候选回退逻辑本身无专门日志行；日志只能证明 342 条拒绝的报文、偏移与 hash 多重集完全不变。由源码前置条件（全宽 `comp` 4/5/9、`interp==1`、非 packed/half、占用者为 `EMULATED_CORNER` 且列不交叠）推断这些失败 shader 可能使用 packed/half corner 输入或占用者不可共享，但这只是源码推断，非实测。
2. 0.6–0.7 fps 采样很粗：r1 60 s 仅 10 条帧统计 / 40 个 present 帧，1% low 与 P99 只是量级值。
3. 只做 1 局正式 1080p + 1 局 15 s 诊断（任务要求 min/preferred runs=1，且 no 720p repeat、无盲目重试）；未做 720p、未做重复局，无法给出方差估计；+1.8% 帧时间差在噪声量级内，但方向与“改善”相反。
4. d1 recorder 窗口仅 2 条区间；世界阶段 11 条区间含进/出世界离群值（161,371 与 602,958），仅中位可比。
5. 两局均因 WM_CLOSE 30 s 超时被驱动强制终止自身子进程 rc=1，非崩溃（0 ERROR / 0 panic）。
6. r1 冷缓存（新 `lmb64`，进世界 184.3 s），d1 暖缓存（102.2 s）；未复用 Stage63 缓存。
7. 仅测 `series-s` 路线 / 单一存档场景（Key Lento 街）；未启用 DRED/GPU_TIMING/原生 builder；未做像素等价性检查。
8. `LARP_SKIP_NV_PROFILE_PROMPT=1`（交互式 NVIDIA shader-heap 提示的既有 QA 旁路，未改驱动 profile）与 `LARP_CARD_CLOCK=1`（GPU busy 采样）沿用 Stage61–63；FG off；最小包无 vendor DLL，xess profile 走内置回退路径。

## 8. 结论

Stage64（`lmb-dev` `83b40b32`，source_tree `0f55c35d`）在 V100 上两局都正常进入并渲染 3D 世界（Key Lento 街景截图），0 ERROR / 0 panic / 0 DRED / 0 GPU_TIMING。正式 1080p 局 `s64-r1`：**0.6–0.7 fps**、帧间隔中位 **1548.35 ms**（1512.7–1577.1）、P99 中位 1553.95 ms、GPU 侧中位 1371.3 ms、CPU prepare 1.65 ms、9632.5 draws/frame、GPU 100% busy、VRAM own 中位 9113 MB（max 9242 / 预算 15,376 MB）、首次进世界 +184.3 s（冷）/ +102.2 s（暖）。

与 Stage63 基线对比：帧时间 1521.6 → 1548.35 ms（**+1.8%**，无改善），GPU ms +3.7%，recorder packet +2.7%，draws +1.0%，VRAM 持平。**本轮目标指标——corner signature 拒绝——没有任何变化：342 条 `no input row left for emulated mesh corner` 拒绝在报文、偏移直方图与 44 个 hash 上与 Stage63 逐条一致（解决 0 条），PSO E_INVALIDARG（`host pipeline: refused 0x80070057`）1256/1284 也完全不变。** Stage64 饱和私有 corner 行共享在 V100 上未产生可测收益，是负结果；绝对性能仍约 1.55 s/帧、完全不可玩，**不建议发布**。并发第三方 GPU 计算负载在场（脱敏、未触碰），建议 owner 在空闲 GPU 复核。

> 不给 main 分支/release/tag 做任何改动；未调用 Codex；本任务为 LMB 任务，未推送 vodka-dev。
