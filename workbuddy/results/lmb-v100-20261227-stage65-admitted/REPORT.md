# LMB Stage65 · V100 短诊断：`lmb-dev` `2201a067`（GPU-admitted 非空 single-record 计数器）

- 任务：`lmb-v100-20261227-stage65-admitted`（`workbuddy/tasks/lmb-v100-20261227-stage65-admitted.json`，`schema=1`，`kind=lmb_v100_benchmark`，`state=ready`，owner 提交；前置 `lmb-v100-20261227-stage64` 已 `complete`；`vodka-v100-20261227-fdcc47a` 前置为本任务终态、`lmb-v100-20261227-stage66` 前置为 `fdcc47a`，均未满足 → 本轮执行最老可执行的 Stage65）
- 结果目录：`workbuddy/results/lmb-v100-20261227-stage65-admitted/`（分支 `workbuddy-queue`）
- 任务性质：**短诊断（short diagnostic only）**，`measure_seconds=15`，`min_runs=1`，`LMB_NOMESH_METRICS=1` 为 instrumentation 构建；**不是性能证据，不报告 Stage65 FPS 结论**
- 候选包：GitHub Actions run `52022461532` / artifact `17940479962`，仓库 `cgz12345/vodka-legacy`，分支 `lmb-dev`，wrapper `2201a06795a56539440742596cdbd91b4156603f`，source_tree `d4f845a339d53a0607b02f9d5c09f75dfb415b35`，source_commit `34d100e0ac6589dfecfb1cd2a141cc45d977c1ad`（上游 `eb5ba056…`）；`BUILD.json`：`production_ready=false`、`includes_game_assets=false`、`compiled_override_count=0`、`uses_built_in_shader_translation=true`、`variant="minimal Windows x64; no optional vendor DLLs"`
- 相对 Stage64 的源码差异（本地逐文件 diff 两份 source ZIP）：**仅 `crates/larp-gpu/src/host.rs` 与 `crates/larp-gpu/src/indirect.rs`**，纯 metrics 改动：
  - prep 常量 `has_count` 改为 `flags = count_present | (metrics_enabled << 1)`，shader 中 count 检查相应改为 `(has_count & 1u) == 0u || count_buf[count_offset/4] != 0`（修正 metrics bit 与 count 标志的交互）；
  - 当 `(has_count & 2u) != 0 && total != 0` 时，prep shader 用原先未用的 budget 字：`budget[3] += total`（**admitted groups**）、`budget[4] += ceil(total/cap)`（**nonempty packets**）；
  - host 仅在 `nomesh_metrics_enabled()`（`LMB_NOMESH_METRICS=1`）时，在读取现有 delayed budget receipt 的 deferral 处累加 `budget[3]/[4]` 到 `NOMESH_ADMITTED[0]/[1]`，并在每个 host 统计 tick 输出 `LMB NoMesh GPU-admitted single-record interval (delayed budget receipts, not a timing or completed raster count) groups=N packets=M`（`swap(0)` 清零，间隔统计）；
  - WARP 单测增加 metrics on/off 断言（`actual[packets*8+3]==expected`、`+4==ceil(expected/cap)`）。**无**任何时候/管线/perf 逻辑改动，无新增 readback 或 CPU 估算。
- 测试机：本机（WorkBuddy local V100 tester，owner 授权，`DESKTOP-07RSBUG`），NVIDIA Tesla V100-SXM2-16GB（`LARP_ADAPTER=V100`，无原生 mesh shader，驱动 582.78），桌面 2560×1440，窗口模式，帧生成关，zh-CN
- 测试时间：2026-12-27 01:22:12Z 启动 → 01:26:32Z 结束（本机 09:22–09:26）；**1 局** `s65-d1`（标签 `diag-d1`，1080p，冷缓存，warmup 30 s + measure 15 s）
- 判定：**诊断完成（complete）**。V100 上 GPU-admitted 计数器可用且世界阶段**非空**：计时窗口 10/10 tick 非零，admitted groups 10,899–53,249（中位 35,064；合计 341,900），nonempty admitted packets 1,271–4,812（中位 3,783.5；合计 34,726）。但**非空 admitted packets 只占同区间 CPU 记录 compute/raster packets 的 1.70%–6.63%（12 个完整世界区间，中位 4.53%；合计 147,102 / 3,171,894 = 4.64%）**，即记录的 packet 包络绝大多数为空；admitted groups 为 recorder `single` 的 1.14–6.52 倍（中位 4.02 倍）。0 ERROR / 0 panic / 0 DRED / 0 GPU_TIMING；拒绝计数与 Stage64 同量级（raster 342、host pipeline 1262、packed sibling 2412）。**仅诊断结论，不做性能/发布判断。**

## 0. 任务问题逐项回答

| 问题 | 结果 |
|---|---|
| 候选包是否与任务一致？ | 是。外层归档 `artifact-17940479962.zip`（30,393,737 B）sha256 `725fa5892e76a286c14ffbb52056ec7b30b591976d8bbf1b76745045efe8230d` = 任务 `artifact_sha256`；内层 dev `lmb-legacy-dev-2201a06795a5.zip` sha256 `4a3627d8327200470d1e8e0e36abec55de28398ebd95f67ba35b3d79ad42e965`、source `lmb-legacy-source-34d100e0ac65.zip` sha256 `3702157fb9db8fc6771942db4efa187dbaa902c3ecdeacb6d2a9da4163be1571`；解包后 `sha256sum -c SHA256SUMS.txt` 8 文件全 OK；`BUILD.json` wrapper/source_tree 逐字一致 |
| 是否进入世界并产生可用 receipt？ | 是。启动 182.7 s（driver 记录；分析 183.6 s）首次进入 3D 世界（`draws>=1000`），日志 01:25:15.622Z 起进入世界；世界阶段 frame 汇总行 13 条、GPU-admitted tick 49 条且**全部非零**；标题阶段 169 tick 全为 `groups=0 packets=0`。计时窗口（首次世界帧 +30 s..+45 s，01:25:45.622Z–01:26:00.622Z）内 10/10 非零 |
| admitted groups / nonempty packets（GPU receipt，核心） | 窗口 10 tick：groups 10,899–53,249（中位 **35,064**，均值 34,190，合计 **341,900**）；packets 1,271–4,812（中位 **3,783.5**，均值 3,472.6，合计 **34,726**）。全日志 218 行均含 `groups=`/`packets=` 字段；非零 49 tick（全在 world 阶段，合计 groups 1,355,359 / packets 147,590；中位 groups 25,485、packets 2,802）；零 169 tick（全在标题/编译阶段） |
| CPU 记录的 compute/raster packets（对照） | 窗口 2 条 recorder 区间：`compute_packets=raster_packets` **251,911 / 257,512**（中位 254,711.5）；`single` 26,325 / 26,556（中位 26,440.5），`multi=0`，`refused` 811 / 972（中位 891.5），`max_recorded_packets=253`，`max_scratch_bytes=268,435,456`，`record_cpu_ms` 2576.47 / 2593.98（中位 2585.22）。日志自称 CPU 侧记录命令合计（active GPU counts unknown） |
| admitted 与记录 packets 的比例 | 按 recorder 区间对齐（每个 recorder 区间含 4 个 admitted tick，约 5.7 s；receipt 为延迟一拍的预算字，非同一帧因果）：12 个完整世界区间 admitted packets 合计 **147,102** vs 记录 compute/raster packets 合计 **3,171,894** → **4.64%**；逐区间 **1.70%–6.63%，中位 4.53%**（首段含 169 个标题零 tick + 世界首 tick 5583/488，单列不计入 12 段）。admitted groups 合计 1,349,776 vs recorder `single` 合计 331,815；逐区间 groups/single **1.14–6.52 倍，中位 4.02 倍** |
| receipt 有效性与帧关联 | 218/218 行 `groups=`、`packets=` 字段齐全且为整数；10/10 窗口 tick 非零、49/49 世界 tick 非零、169/169 标题 tick 为零（字段齐全、值合法）。GPU-admitted 行与 frame 汇总行/内存行在**同一 host 统计 tick 发出**（时间戳相差 <0.1 ms，如 01:25:49.832670Z vs 01:25:49.832712Z = 0.042 ms）；但 receipt 来自现有 mapped budget buffer 的 **delayed budget receipt（一去一回，滞后一拍）**，日志原文即 `delayed budget receipts, not a timing or completed raster count` → 只能做**区间级**关联（每 tick/每 recorder 区间），**不能**归因到具体帧、也不代表完成栅格化像素数；无额外 readback、无 GPU wait |
| corner 拒绝 / PSO 错误 | `NoMesh raster link refused` **342**（全部 `GFX10 code at 0x…: no input row left for emulated mesh corner is not supported`，报文/偏移分布与 Stage64 一致，如 0xe5c×68、0xc2c×30、0x2b64×28、0x68d4×24…）；`host pipeline: refused error=参数错误。 (0x80070057)` **1262**；`packed sibling refuses` **2412**。完整分布见 `evidence/refusal-reasons.json` 与 `logs/diag-d1/larp.log.gz` |
| GPU/CPU 帧时间（仅背景，非计时） | 窗口 2 条 frame 行：0.7 fps，帧间隔 1485.4 / 1474.7 ms（中位 1480.05），GPU 侧 1329.2 / 1297.6 ms（中位 1313.4），CPU prepare 1.6 / 2.1 ms，draws 9297 / 9196（世界全阶段中位 9297），100% busy。世界阶段 13 条 frame 行帧间隔中位 1474.7 ms、GPU 中位 1297.6 ms。**instrumentation 构建，不能与 Stage64 1548.35 ms 作性能比较**；对照 Stage64 仅说明量级一致 |
| VRAM / scratch / 环境 | 窗口 own VRAM 8779 / 8844 MB（中位 8811.5；预算 15,376 MB），shared 1364 MB；世界全阶段 own 中位与窗口一致量级（见 analysis.json）。`LMB NoMesh private indirect scratch selected actual=268435456`（256 MiB，与 Stage63/64 相同）；`LMB NoMesh: real enhanced compute/raster route selected automatic=true packed=true`；`mesh shaders supported=false`；`pipelines: every queued one is made` |
| 错误 / 崩溃 | 0 条 `ERROR `、0 条 `panicked`、0 条 DRED 提及、0 条 GPU_TIMING 提及；无 TDR/device removed。结束方式：WM_CLOSE 30 s 超时后驱动强制终止自身子进程 rc=1（非崩溃） |
| 画面 | 6 张截图：`title-ready/world-entry/world-plus10/warm/measure-mid/measure-end`，世界截图同一 **Welcome to Key Lento** 路牌街景（与 Stage64 同路线同场景） |

## 1. 包核验、部署与隔离

| 项 | 值 |
|---|---|
| artifact | run `52022461532`（repo `cgz12345/vodka-legacy`，分支 `lmb-dev`），artifact `17940479962`（30,393,737 B），归档 sha256 `725fa589…230d` = 任务字段；`gh run download` 首次遇 EOF，重试 3 次后内层 zip 完整且与 `SHA256SUMS.txt` 逐项校验通过，外层 zip 经 API 复核 sha256 一致、`unzip -t` OK |
| 内层包 | dev `lmb-legacy-dev-2201a06795a5.zip`（sha256 `4a3627d8…`）解包到 `C:/v100-work-lmb/stage65/`；source `lmb-legacy-source-34d100e0ac65.zip`（sha256 `3702157f…`）解包到 `C:/v100-work-lmb/src-stage65/`（仅用于与 src-stage64 逐文件 diff，不出现在结果包） |
| `bin/larp.exe` | 44,899,840 B，sha256 `09f99885cf00e1f08e61d7bf184abcb29448fe6b800546a80e63c11a6445664f`，与 `SHA256SUMS.txt` 一致 |
| `larp-launcher.exe` | 10,342,912 B，sha256 `505afe6e1177bc9089fe908b1b81ebcc3f795faac5cb078a4a5c5b9289edd3e2`，与 `SHA256SUMS.txt` 一致 |
| `bin/shader_tune_table.json` | sha256 `240a83a1675a983f9e458c26fd91ab7d67d2404b33cc01941626553577478e53`（与 Stage61–64 相同），与 `SHA256SUMS.txt` 一致 |
| 目录/缓存/存档隔离 | 独立安装 `C:/v100-work-lmb/stage65/`（不覆盖 Vodka/其它 LMB 目录）；独立新缓存目录 `C:/v100-caches/lmb65`（未复用 lmb61–64）；每局独立存档副本 `runs/s65-d1/data`（从 `test-1225/shared/data-master` 复制）；`LARP_HOME=runs/s65-d1`；未使用任何 Vodka 目录/开关 |
| 启动命令 | `stage65\bin\larp.exe run <GAME_EXE> --execute --console series-s --card-budget 14848` |
| env | 驱动先清除所有继承的 `LMB_*`/`LARP_*`，再设置任务 env `LMB_NOMESH_WIDE_SCRATCH=1`、`LMB_NOMESH_METRICS=1`（均由驱动显式写入，非依赖 harness 解析）；通用 `LARP_*` 同 Stage61–64（`LARP_ADAPTER=V100`、`LARP_FRAME_GENERATION=off`、`LARP_RESOLUTION=1920x1080`、`LARP_CARD_CLOCK=1`、`LARP_SKIP_NV_PROFILE_PROMPT=1` 等，见 `logs/diag-d1/env.json`）；未开 DRED/GPU_TIMING，未强制原版 builder |
| 分辨率验证 | `out.txt`：`the title's output size this run: 1920x1080 from …settings.ini`；`ours put in: resolution 1920x1080` |
| 隔离与提交范围 | 只读写 `workbuddy-queue`（领取 commit `f1e8256`）；未改 main、未发 release/tag、未调用 Codex；未提交 EXE/DLL/着色器包/缓存/完整存档 |

## 2. 执行摘要（单局 `s65-d1`，1080p，冷缓存）

- 启动 `2026-12-27T01:22:12Z` → 标题首帧 9.4 s → 首次 3D 世界帧 +182.7 s（driver）/ 183.6 s（analyzer，相对 launch）→ 世界阶段持续到 01:26:30.9Z → WM_CLOSE 30 s 超时强制终止 rc=1，总 259.5 s。
- 冷缓存从空目录 `C:/v100-caches/lmb65` 建立（00:19Z 创建空目录，本次首次运行）；世界进入耗时 182.7 s 与 Stage64 冷缓存 184.3 s 同量级、与 Stage63 冷 186.9 s 一致（warm 参考 Stage64 d1 102.2 s，本轮未做 warm 复跑）。
- 窗口定义（analyzer）：`world_first_frame_ts + 30 s .. + 45 s` = `01:25:45.622Z–01:26:00.622Z`。
- 运行时 GPU 采样 `gpu.csv`：81 采样点，util 中位 97%（4%–100%），memory.used 534–11,980 MiB（中位 1,507；含第三方负载瞬时波动）。启动/结束 `gpu-procs.txt` 均显示**第三方用户 GPU 计算进程**（脱敏，未触碰、未停止）与桌面常驻启动器/覆盖层进程；与 Stage61–64 同一背景负载。本方 `larp.exe` 自身显存以日志 `card memory` 行为准（窗口 own 8779–8844 MB）。

## 3. 核心数据：GPU-admitted receipt（窗口逐 tick）

字段含义（源码确认）：`groups` = budget[3] 累加的 admitted mesh groups（prep shader 对每个逻辑命令算出的 `total`，仅在通过 budget 准入且 `total!=0` 时计入）；`packets` = budget[4] 累加的**非空** emulated packets `ceil(total/cap)`（cap 为每 packet 组数上限；非空 packet 才计）；两字段由 **GPU prep shader** 写入预算缓冲，CPU 在 deferral 处通过既有 mapped budget receipt 读取（滞后一拍），仅 `LMB_NOMESH_METRICS=1` 时产生。

计时窗口 10 个 GPU-admitted tick（均非零）：

| tick (UTC) | groups | packets | 同 tick frame 行（ms / GPU ms / draws） |
|---|---:|---:|---|
| 01:25:46.867124Z | 26,752 | 2,552 | 该 tick 无 frame 汇总行（frame 行每 ~5.7 s 一条） |
| 01:25:48.347226Z | 10,899 | 1,271 | 无 |
| 01:25:49.832670Z | 17,774 | 1,512 | **1485.4 ms / 1329.2 ms GPU / 9297 draws（0.7 fps）** |
| 01:25:51.198430Z | 30,923 | 3,495 | 无 |
| 01:25:52.676826Z | 44,943 | 4,267 | 无 |
| 01:25:54.026379Z | 53,249 | 4,738 | 无 |
| 01:25:55.501110Z | 42,523 | 4,582 | **1474.7 ms / 1297.6 ms GPU / 9196 draws（0.7 fps）** |
| 01:25:56.992215Z | 32,457 | 3,425 | 无 |
| 01:25:58.341295Z | 37,671 | 4,812 | 无 |
| 01:25:59.823351Z | 44,709 | 4,072 | 无 |

> 说明：窗口内 frame 汇总行只有 2 条（01:25:49.832712Z：0.7 fps、1485.4 ms/frame、1329.2 ms GPU；01:25:55.501147Z：0.7 fps、1474.7 ms/frame、1297.6 ms GPU），而 GPU-admitted 行每 ~1.4 s 一条（约每渲染帧 1 条）；日志时间戳与 frame 行同一 tick（差 0.042 ms 级），精确逐 tick 数值见 `logs/diag-d1/gpu-admitted-lines.txt` 与 `logs/diag-d1/analysis.json`（`gpu_admitted_window.records`）。

窗口汇总：groups min 10,899 / 中位 35,064 / max 53,249 / 合计 341,900；packets min 1,271 / 中位 3,783.5 / max 4,812 / 合计 34,726。世界全阶段（49 个非零 tick）：groups 合计 1,355,359（中位 25,485 / max 107,336），packets 合计 147,590（中位 2,802 / max 10,949）。标题/编译阶段 169 tick 全为 0（`groups=0 packets=0`），与"未进入世界、无 mesh 世界工作"一致 → 计数器不是恒发非零噪声。

## 4. 核心对照：CPU 记录的 compute/raster packets 与 admitted 的比值

按 recorder 区间对齐（每区间 = 相邻两条 `LMB NoMesh recorder interval` 行之间出现的的非零 admitted tick；世界稳态恰为 4 tick/区间；receipt 滞后一拍，故为**区间级**比较，不是同一帧因果）：

| recorder 行 (UTC) | admitted groups 合计 | admitted packets 合计 | recorder single | recorder compute_packets(=raster) | admitted packets / recorded | admitted groups / single |
|---|---:|---:|---:|---:|---:|---:|
| 01:25:20.879973Z | 29,606 | 4,035 | 26,045 | 236,735 | 1.70% | 1.14× |
| 01:25:26.532225Z | 52,075 | 6,664 | 26,582 | 254,359 | 2.62% | 1.96× |
| 01:25:32.391547Z | 68,206 | 7,059 | 27,224 | 263,663 | 2.68% | 2.51× |
| 01:25:38.195299Z | 104,182 | 11,208 | 26,887 | 249,861 | 4.49% | 3.87× |
| 01:25:44.013666Z | 110,798 | 12,211 | 26,639 | 267,303 | 4.57% | 4.16× |
| 01:25:49.832715Z | 87,423 | 9,132 | 26,556 | 251,911 | 3.63% | 3.29× |
| 01:25:55.501150Z | 171,638 | 17,082 | 26,325 | 257,512 | 6.63% | 6.52× |
| 01:26:01.178281Z | 133,836 | 14,473 | 26,316 | 251,996 | 5.74% | 5.09× |
| 01:26:13.622654Z | 204,175 | 22,498 | 39,899 | 375,740 | 5.99% | 5.12× |
| 01:26:19.425141Z | 99,942 | 10,782 | 26,785 | 255,859 | 4.21% | 3.73× |
| 01:26:25.006567Z | 150,878 | 16,145 | 26,435 | 252,118 | 6.40% | 5.71× |
| 01:26:30.892766Z | 137,017 | 15,813 | 26,122 | 254,837 | 6.21% | 5.25× |
| **12 段合计** | **1,349,776** | **147,102** | **331,815** | **3,171,894** | **4.64%**（逐段中位 4.53%，范围 1.70–6.63%） | 中位 4.02×（范围 1.14–6.52×） |

（首个 recorder 段 01:25:15.622546Z 覆盖进程启动到世界首 tick，含 169 个标题零 tick + 世界首 tick groups 5,583 / packets 488，单列不纳入 12 段。总计核对：12 段 admitted groups 1,349,776 + 5,583 = 1,355,359 = 世界全部非零 tick 合计；packets 147,102 + 488 = 147,590。）

解读边界：
- 两套计数器单位/语义不同：`compute_packets` 是 CPU 侧记录阶段展开的 packet 槽位总数（每条记录最多 253 个 packet，`max_recorded_packets=253`、`single`≈26k 条单记录/区间）；`admitted packets` 是 GPU prep shader 通过预算准入后**真正带非零组数**的 packet 数。因此 1.7%–6.6% 说明"记录包络远大于实际 GPU 准入的非空工作"，**不能**反推为某条 draw 执行比例或像素数。
- `admitted groups`（1.14–6.52× `single`）超过 `single` 是因为一个逻辑 mesh 命令的 `groups.x` 可含多个组；`single` 是记录命令计数，不是组数，二者不可直接等同。
- 每 recorder 区间 4 个 admitted tick（稳态）与 recorder 自身"每 4 个 host tick 汇总一次"节奏一致；日志同 tick 时间戳对齐（差 <0.1 ms）。

## 5. 拒绝、错误、显存与背景上下文

| 项 | 值 |
|---|---|
| `NoMesh raster link refused` | 342（全部 `no input row left for emulated mesh corner is not supported`；与 Stage64 r1/d1 相同 342；全量报文与偏移见 `evidence/refusal-reasons.json`） |
| `host pipeline: refused … (0x80070057)` | 1,262（Stage64 r1=1256、d1=1284，同量级，因单局运行时长/世界帧数略多） |
| `packed sibling refuses` | 2,412（Stage64 r1=2412、d1=2430） |
| `ERROR ` / `panicked` / DRED / GPU_TIMING | 0 / 0 / 0 / 0 |
| scratch / route | `LMB NoMesh private indirect scratch selected actual=268435456`（256 MiB）；`LMB NoMesh: real enhanced compute/raster route selected automatic=true packed=true`；`mesh shaders supported=false`；`pipelines: every queued one is made made=60627 resident_graphics=660 …` |
| VRAM（日志 card memory，窗口 2 条） | own 8,779 / 8,844 MB（中位 8,811.5；预算 15,376 MB），shared 1,364 MB |
| 帧时间背景（**非计时证据**） | 窗口 2 条 frame 行 0.7 fps、1,485.4 / 1,474.7 ms/frame，GPU 1,329.2 / 1,297.6 ms，CPU prepare 1.6 / 2.1 ms，busy 100%；世界 13 条 frame 行中位 1,474.7 ms / GPU 1,297.6 ms。与 Stage64（1548.35 ms / 1371.3 ms）量级一致，但本轮为 metrics instrumentation 且仅 15 s 窗口，**不构成 Stage65 性能结论** |
| 第三方 GPU 负载 | 全程在场（`gpu-procs.txt` 启动与结束均列出；脱敏为 `<third-party-process>`），未触碰未停止；`gpu.csv` util 中位 97%、memory.used 534–11,980 MiB 含其波动；与 Stage61–64 同一背景，便于相对诊断但非干净空闲 GPU |
| 截图 | `screenshots/diag-d1/` 6 张（title-ready、world-entry、world-plus10、warm、measure-mid、measure-end）；世界画面为 Key Lento 路牌街景（同路线同场景） |

## 6. 限制（不得外推）

1. 单局短诊断（任务要求 1080p、30 s warmup + 15 s measure、metrics on、WIDE_SCRATCH=1）；无计时矩阵、无 720p、无盲重试。
2. Metrics instrumentation 构建：帧时间/GPU ms 仅作背景，不能作为 Stage65 的 FPS 结果；不得与 Stage64 做百分比性能比较。
3. Receipt 为延迟一拍的预算字（源码注释与日志原文均声明 `delayed budget receipts, not a timing or completed raster count`）：证明 GPU prep shader 确实写出非零 admitted work（非 CPU 估算、非零噪声），但只能区间级关联，无逐帧因果归因、不代表已完成栅格化像素。
4. 两套计数器的统计区间不同（recorder ~5.7 s = 4 tick；admitted ~1.4 s/tick），按时间戳分桶对齐；首段含标题阶段，已单列剔除。
5. 窗口仅 2 条 frame 行 / 2 条 recorder 行（0.7 fps × 15 s），但 10 个 admitted tick 均非零、计数完整（218/218 字段齐全）。
6. 后台第三方 GPU 负载全程在场（脱敏未停），同 Stage61–64；不影响"非零 admitted 存在/占比量级"结论，但背景计时不干净；建议空闲 GPU 复核。
7. WM_CLOSE 30 s 超时强制终止自身子进程 rc=1 非崩溃；0 ERROR / 0 panic。
8. 与 Stage61–64 相同：`LARP_SKIP_NV_PROFILE_PROMPT=1`、`LARP_CARD_CLOCK=1`；minimal 包无 vendor DLL；FG off；未开 DRED/GPU_TIMING；仅 `series-s` 单路线单场景。

## 7. 结论

- **诊断问题回答**：V100 上 Stage65 的 GPU-admitted 计数器**有效且世界阶段非空**——世界阶段 49/49 tick 非零、计时窗口 10/10 tick 非零（groups 中位 35,064、packets 中位 3,783.5；全世界合计 groups 1,355,359 / packets 147,590），标题阶段 169 tick 恒零，说明 receipt 真实来自 GPU 执行而非噪声。
- **与 CPU 记录 packet 的关系**：非空 GPU-admitted packets 仅为 recorder `compute/raster_packets` 的 **1.70%–6.63%（中位 4.53%；12 段合计 4.64%）**；即 93%–98% 的记录 packet 槽位对应零准入组/空包，非空实际工作量集中在极少数 packet。admitted groups 为 recorder `single` 的 1.14–6.52 倍（中位 4.02 倍），单位不同不可等同。
- **有效性/关联**：字段 218/218 齐全、与 frame 汇总行同 tick（<0.1 ms）、但为滞后一拍的 delayed budget receipt，只能区间级关联，不是逐帧/完成栅格计数。
- **错误/拒绝**：0 ERROR/panic/DRED/GPU_TIMING；raster 342、host pipeline 0x80070057 1262、packed sibling 2412，与 Stage64 同量级（诊断构建未改变拒绝行为）。scratch 256 MiB 不变。
- **定位**：本报告是诊断证据，**不是性能证据、不发布、不建议据此改变 release 决定**；Stage66（依赖 `fdcc47a` 终态，仍未满足）与 `vodka fdcc47a`（依赖本任务终态，现已满足 → 下一轮可执行）按队列顺序推进。

## 8. 证据文件

- `REPORT.md`（本文件）、`summary.json`、`STATUS.json`、`sha256.txt`
- `artifact/`：`BUILD.json`、`DEV-README.txt`、`SHA256SUMS.txt`、`SOURCE-LEDGER.json`、`CREDITS.md`、`LICENSE`、`DOWNLOAD.txt`
- `logs/diag-d1/`：`env.json`、`timeline.json`、`analysis.json`、`run.log`、`out.txt`、`gpu-procs-redacted.txt`、`gpu.csv`、`larp.log.gz`（精简脱敏 gz）、`gpu-admitted-lines.txt`（218 行原文）、`recorder-lines.txt`（13 行原文）、`resolution-lines.txt`、`caption.csv.gz`
- `evidence/`：`key-lines.txt`、`refusal-reasons.json`、`run_lmb65.py.txt`、`analyze_lmb65.py.txt`、`diag65_stats.py.txt`
- `screenshots/diag-d1/`：6 张（1600 宽 JPEG）
