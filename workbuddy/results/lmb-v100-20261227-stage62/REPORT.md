# LMB 候选 Stage62 · V100 基准：`lmb-dev` `dbbca7c8`（前缀预算原子竞争削减）对比 Stage61 基线

- 任务：`lmb-v100-20261227-stage62`（`workbuddy-queue` 任务 JSON，`kind=lmb_v100_benchmark`，`schema=1`，owner 提交）
- 结果目录：`workbuddy/results/lmb-v100-20261227-stage62/`（分支 `workbuddy-queue`）
- 候选包：GitHub Actions run `51994388069` / artifact `17931291164`，仓库 `cgz12345/vodka-legacy`，分支 `lmb-dev`，wrapper `dbbca7c8445c4d67091303c9e5f75854ea08d34d`，源码树 `0961abd1cf3dcdda562f66ba316691670fb01f0c`（源码提交 `d27164aa…`，上游 `eb5ba056…`）；`BUILD.json`：`production_ready=false`、`includes_game_assets=false`、`uses_built_in_shader_translation=true`、`variant="minimal Windows x64; no optional vendor DLLs"`
- 相对 Stage61 的源码差异（本地逐文件 diff 两份 source ZIP）：**仅 `crates/larp-gpu/src/indirect/nomesh_window.rs` 一个文件**——每 list 前缀预算字（单调递增，直到命令列表完成）的原子竞争削减：复用上一次原子观测作为乐观 CAS expected value，饱和后粘滞跳过后续 record 的原子操作，并新增等价性单测；语义/语义结果不变。无其它改动（未涉及渲染管线、着色器翻译、启动路径）。
- 测试机：本机（WorkBuddy local V100 tester，owner 授权），NVIDIA Tesla V100-SXM2-16GB（`LARP_ADAPTER=V100`，无原生 mesh shader），桌面 2560×1440，窗口模式，帧生成关，zh-CN
- 测试时间：2026-12-26 21:21–21:38 UTC（本机 12-27 05:21–05:38）；计测 4 局：`1080p-r1/r2/r3`、`720p-r1`
- 判定：**四局全部成功进入并渲染 3D 游戏世界（同一 Key Lento 街景，截图可证），0 ERROR / panic / DRED / GPU_TIMING；但世界内一律 0.4 fps（约 2.3–2.36 s/帧，约 9.2k draws/帧），720p 无差别 —— 与 Stage61 基线（0.4 fps、2.30–2.34 s/帧、720p 2.33 s/帧）在帧率与帧时间上无可见差异。Stage62 的前缀原子竞争削减没有转化为可测量的帧时间收益，仍完全不可玩。** GPU 侧 `ms on the GPU` 中位在 1080p 上比 Stage61 略低（约 -3%~-10%），显存 own 中位低约 0.5–0.9 GB，但总帧时间反而在噪声内略高（+0.3%~+2%），属于瓶颈未动的旁证而非性能改进。**不建议发布。**

## 0. 一句话结论（Stage62 vs Stage61）

| 问题 | 结果 |
|---|---|
| 候选包是否与任务要求一致？ | 是。artifact 归档 sha256 `df82e10432347a3e8c4b8d6d4864945a7ac8311f7483133e658056b2d225c06a` 与任务一致；内层 dev 包 sha256 `c55e6ef5…` 与包内 `SHA256SUMS.txt` 一致；解包 `bin/larp.exe`（44,854,272 B，sha256 `71968ddab004b166ee5a3249ab0cd2ad03bb601721e62471647b40095a0a1a9c`）、`larp-launcher.exe`（`89685767…`）、`bin/shader_tune_table.json`（`240a83a1…`）均与 `SHA256SUMS.txt` 一致；`BUILD.json` wrapper/source_tree 与任务字段逐字一致 |
| 安装与隔离是否合规？ | 是。独立目录 `C:/v100-work-lmb/stage62/`（与 Stage61/Vodka 目录分离）；自有 cache junction → 新目录 `C:/v100-caches/lmb62`（**未复用** Stage61 的 `lmb61`）；每局独立存档副本 `runs/<tag>/data`（从 `test-1225/shared/data-master` 复制）；未借任何 Vodka 开关/目录；未提交 EXE/DLL/着色器包/缓存/存档 |
| 1920×1080 是否可玩？ | 否。世界内 **0.4 fps**（3 局，窗口各 8 条记录全部 0.4 fps），帧间隔中位 **2313.1 / 2350.3 / 2356.4 ms**（present 中位 2321–2357 ms，最慢 2365–2396 ms），draws/帧中位 9231–9273（范围 9138–9562）。100% 帧 ≥200 ms。与 Stage61（2302.0–2342.65 ms）无差别 |
| 1280×720 单独 profile 是否改善？ | 否。`720p-r1` 经 `out.txt` 证实标题以 `1280x720 from …settings.ini` 输出，世界内仍 **0.4 fps**，中位 **2340.8 ms**，9237 draws/帧，GPU 侧 1624.3 ms/帧；与 Stage61 720p（0.4 fps / 2325.2 ms）相同 → 降分辨率仍零收益 |
| 首次进世界时间 | 标题首帧 10.3–12.0 s；管线 `every queued one is made`：r1（新冷缓存）made=60,627、loaded_with_blob=5,039，21:23:06（+106 s）；r2–r4（热缓存）made=83,319–87,855、loaded_with_blob=30,652–34,342，+75–76 s（21:28:03 / 21:31:59 / 21:35:50）。首个 3D 世界记录：**r1 +197.8 s**（冷缓存），**r2–r4 +109.7–109.8 s**（热缓存，驱动判定 102.7–103.4 s）——与 Stage61（189.4 s / 105.4–111.0 s）同一量级，冷缓存局还略慢 |
| GPU busy / wait | 每条窗口记录均为 `the card about 100% busy`（8/8）；`ms on the GPU` 中位 **1602.05 / 1543.95 / 1496.65 ms**（1080p）/**1624.3 ms**（720p），占每帧 ~2.3–2.36 s 的约 63–70%；CPU `preparing` 仅 1.6–1.9 ms；Reflex `slept_ms` 0.00–0.01（无主动限帧休眠）。帧仍为 GPU 侧受限 |
| mesh prepare / packet dispatch | 每 ~7 s 记录区间（约 3 帧）：`compute_packets`=`raster_packets` 中位 **340,860–342,582.5**（1080p）/ **339,777.5**（720p）（≈11 万 packet/帧，较 Stage61 的 334,567.5–337,685 略高约 1.5–2.3%，属同量级波动）；`single` 19,856–19,959.5（Stage61 19,613–19,798.5）；`refused` 571–627（Stage61 575–606.5）；`multi` 0、`windows` 0、`mapped_windows` 0、`max_recorded_packets` 253、`max_scratch_bytes` 64 MiB（67,108,864 B）、`record_cpu_ms` 3,768.43–4,104.31（CPU 侧记录合计，非活动 GPU 计数） |
| VRAM | 窗口内 own 中位 **7309 / 7377.5 / 7916 MB**（1080p）、**7344.5 MB**（720p），峰值 7446–7930 MB（预算 15,376 MB）；shared 中位 1771–2094 MB。较 Stage61（own 中位 7895–8427.5 MB，shared 2261–2435）低约 0.5–0.9 GB / 0.4–0.6 GB —— 显存仍远非瓶颈，下降原因未定位（缓存内容/场景阶段差异可能） |
| 错误 / 崩溃证据 | 四局均 0 条 `ERROR `、0 条 `panicked`、0 条 DRED、0 条 GPU_TIMING；`host pipeline: refused` **1262–1278** 条（全部 0x80070057 参数错误，Stage61 1258–1284）；`NoMesh raster link refused` **342** 条/局（全部 `GFX10 code at 0x…: no input row left for emulated mesh corner is not supported`，Stage61 342）；`packed sibling refuses` 2428–2448 条（Stage61 2448–2490）；`mesh shaders supported=false` 1 条；自动 NoMesh 路线 1 条/局 |
| 画面取证 | 四局均有世界截图：1080p-r1 的 `measure-mid`（`Key Lento` 招牌/三角梅/棕榈街景，窗口标题 `Americas | larp 0 fps 2335.3 ms/frame 9408 draws/frame`，overlay `1 FPS | 994.2 ms | VRAM 7.2/15G`）；r2/r3 同场景；720p-r4 的 `measure-mid` 为同场景 1280×720（标题 `larp 0 fps 2330.3 ms/frame 9176 draws/frame`，overlay `1 FPS | 928.8 ms | VRAM 7.3/15G | RAM 20.4G`） |
| 结论 | **Stage62 仅在 `nomesh_window.rs` 削减了前缀预算字的原子竞争；V100 上世界帧仍 0.4 fps、约 2.3 s/帧、~9.2k draws/帧、GPU 100% busy，帧率与 Stage61 完全相同，prefix 原子竞争不是瓶颈。读数为阴性结果，不建议发布；下一步仍须减少每帧 draws/NoMesh 模拟量或走真正原生 GPU 路径。** 另：全程有 owner 侧第三方 GPU 计算进程在场（脱敏，未触碰），需在空闲 GPU 复核 |

## 1. 包核验、部署与隔离

| 项 | 值 |
|---|---|
| artifact | run `51994388069`（仓库 `cgz12345/vodka-legacy`），artifact `17931291164`；下载归档 `artifact-17931291164.zip` 本地留存（不入包），sha256 `df82e10432347a3e8c4b8d6d4864945a7ac8311f7483133e658056b2d225c06a`（=任务 `artifact_sha256`） |
| 内层包 | `lmb-legacy-dev-dbbca7c8445c.zip` sha256 `c55e6ef5e9cf0fc103b70d677636b0b0fb15cce28705b4bc0a630f7c2dba04e3`；`lmb-legacy-source-d27164aaf229.zip` sha256 `74b3258dafb80cc051a7145c47a2e505df385182d2f291fe576ee91b08945579`（与 `SHA256SUMS.txt` 一致）；dev 包解包至 `C:/v100-work-lmb/stage62/`，source 包解包至 `C:/v100-work-lmb/src-stage62/`（仅供 diff 核对） |
| `bin/larp.exe` | 44,854,272 B，sha256 `71968ddab004b166ee5a3249ab0cd2ad03bb601721e62471647b40095a0a1a9c`，与 `SHA256SUMS.txt` 一致（与 Stage61 的 `32467d7d…` 不同） |
| `larp-launcher.exe` | sha256 `89685767db6522cff5b7cc8d8ce3c8ee7426539c51dd6102bb59c92430293e8c`，与 `SHA256SUMS.txt` 一致 |
| `bin/shader_tune_table.json` | sha256 `240a83a1675a983f9e458c26fd91ab7d67d2404b33cc01941626553577478e53`，与 `SHA256SUMS.txt` 一致（与 Stage61 相同） |
| `BUILD.json` | wrapper_commit `dbbca7c8…`、source_commit `d27164aaf2294d13c3f3ac0d0eccf779a2bffa1b`、source_tree `0961abd1…`、upstream_commit `eb5ba056…`、`production_ready=false`、`includes_game_assets=false`、`compiled_override_count=0`、`uses_built_in_shader_translation=true`、`variant="minimal Windows x64; no optional vendor DLLs"`（全文见 `artifact/BUILD.json`） |
| 目录与缓存隔离 | 安装 `C:/v100-work-lmb/stage62/`；cache junction `stage62/cache` → 新空目录 `C:/v100-caches/lmb62`；每局 `runs/<tag>/data/7952987A/` 为独立存档副本（自 `test-1225/shared/data-master` 整份复制）；`LARP_HOME` 指向本局目录；未使用任何 Vodka 目录/开关，未复用 Stage61 缓存 |
| 启动方式 | 与 Stage61 同：`larp.exe run <GAME_EXE> --execute --console series-s --card-budget 14848`；逐局完整 env 写入 `logs/<label>/env.json` |
| 文件入包策略 | 仅文本证据/脱敏日志/截图/元数据；无 EXE/DLL/着色器包/缓存/完整存档；EXE 仅以哈希记录 |

## 2. 方法与偏差披露

**BASE（每局清空 `LARP_*`/`LMB_*` 后设置；均写入 `logs/<label>/env.json`）**：
`LARP_GAME_DIR=<game dir>; LARP_CACHE_DIR=C:\v100-caches\lmb62; LARP_DATA_DIR=<run>\data; LARP_HOME=<run>; LARP_DISPLAY_MODE=windowed; LARP_RESOLUTION=1920x1080; LARP_FRAME_GENERATION=off; LARP_LOG=info; LARP_LANGUAGE=zh-CN; LARP_PROMPTS=auto; LARP_ALLOW_NO_RT=1; LARP_ADAPTER=V100; LARP_CARD_CLOCK=1; LARP_SKIP_NV_PROFILE_PROMPT=1`

- 与 Stage61 完全同一套测试方法/环境/路线（series-s、card-budget 14848、zh-CN、windowed、FG off、暖缓存后 warmup 30 s + measure 60 s），保证可比；唯一差异是全新缓存目录 `lmb62` 与独立安装目录 `stage62`。
- `LARP_CARD_CLOCK=1`：按文档开启 GPU queue busy-time 采样（用于 `the card about 100% busy` 与 `ms on the GPU`）；不改渲染路径。
- `LARP_SKIP_NV_PROFILE_PROMPT=1`：文档化 QA bypass，绕过 V100 上交互式 NVIDIA 着色器堆（2048 MiB）profile 提示弹窗（与 Stage61 同）；不改驱动 profile。
- `LMB_NOMESH_METRICS=1`（`1080p-r2`、`1080p-r3`、`720p-r1`；`1080p-r1` 未开）：开启 `LMB NoMesh recorder interval` packet 遥测；日志自称 “CPU totals, recorded commands; active GPU counts unknown”。有 recorder 的 r2/r3 帧时间（2350.3/2356.4 ms）与无 recorder 的 r1（2313.1 ms）差 <2%，未把帧率拖慢。
- **四局明细**：
  - `1080p-r1`（tag `s62-r1`）：BASE，1920×1080（`out.txt`：`the title's output size this run: 1920x1080 from …settings.ini`）；新空缓存 `lmb62`（冷启动局）。
  - `1080p-r2`（tag `s62-r2`）：BASE + `LMB_NOMESH_METRICS=1`，1920×1080，热缓存。
  - `1080p-r3`（tag `s62-r3`）：BASE + `LMB_NOMESH_METRICS=1`，1920×1080，热缓存。
  - `720p-r1`（tag `s62-r4`）：BASE + `LMB_NOMESH_METRICS=1`，驱动启动前把本局运行副本 `data/7952987A/settings.ini` 的 `resolution` 改为 `1280x720` → 真正 1280×720 独立 profile（`out.txt`：`the title's output size this run: 1280x720 from …settings.ini`、`ours put in: resolution 1280x720 (the title's 1920x1080)`；见 `logs/720p-r1/resolution-lines.txt`）。未改共享模板 `data-master`。
- **默认存档设置 / Upscaler / FG**：同 Stage61：`data-master` settings.ini 默认 `resolution=1920x1080`、质量多为 medium/low；saved profile 文本 `scaling_mode 1/1`（xess/balanced），但 Stage62 仍是 minimal 包无 vendor DLL → 日志 `dlss not used`，实际走内建路径；`LARP_FRAME_GENERATION=off`。
- **进世界判定与窗口**：同 Stage61：**3D 世界帧 = `draws ≥ 1000`**；`100 ≤ draws < 1000` 记为过场/2D（不计入性能）。窗口 = 首个 3D 世界记录 + warmup(30 s) 至 +measure(60 s)。四局窗口内各恰好 **8 条**统计行、present 行覆盖 **24 个**实际 present 帧 —— 0.4 fps 下 60 s 的全部样本，**1% low / P99 粒度粗**（每行 ~7 s 含 ~3 帧），只能作量级参考。
- **收尾**：四局窗口终点后都发送 `PostMessage(WM_CLOSE)` 等 30 s；0.4 fps 下窗口未在 30 s 退出 → 驱动 `terminate()` 自己的子进程，记为 `rc=1, forced_terminate=true, close_seconds=30`，**不是崩溃**（日志 0 ERROR / 0 panic）。
- **采样与截图**：同 Stage61：每 3 s 采 `nvidia-smi`（`gpu.csv`）；窗口标记时刻截桌面（`shots/`：title-ready、world-entry、world-plus10、warm、measure-mid、measure-end）。
- **偏差披露**：
  1. **第三方用户 GPU 计算进程**：四局全程 `nvidia-smi --query-compute-apps` 均列出用户侧第三方 GPU 计算进程（脱敏为 `<third-party-process>`；PID 在各局间变化，显存约 534 MiB，GPU util 采样 99–100%），另有桌面常驻的启动器/覆盖层进程（脱敏/非测试进程，未触碰）。按队列协议**未触碰、未终止**，也**未因此停测**；四局受同一背景负载影响。`gpu-procs-redacted.txt` 与 `gpu.csv` 已入包。**建议 owner 在 GPU 空闲时复核一轮**。
  2. **交互式 NVIDIA 着色器堆 profile 弹窗**：与 Stage61 一样以 `LARP_SKIP_NV_PROFILE_PROMPT=1` 文档化 QA bypass 处理；不改驱动 profile。
  3. **r1 为冷缓存局**：`lmb62` 新建空缓存，r1 管线 `made=60,627 / loaded_with_blob=5,039`，进世界 197.8 s；r2–r4 热缓存 `made=83,319–87,855 / loaded_with_blob=30,652–34,342`，进世界 109.7–109.8 s。与 Stage61 的 189.4 s（半冷）/105.4–111.0 s（热）同量级。
  4. **recorder 读数性质**：`LMB NoMesh recorder interval` 的 packet 计数是 CPU 侧记录/派发命令合计（每 ~7 s 区间覆盖 ~3 帧），日志自称 `active GPU counts unknown`，不是 GPU 实际执行的 packet 计数。
  5. **720p 只做 1 局**：任务 `min_runs=1, preferred_runs=3`；1080p 做了 3 局（preferred），720p 做 1 局（与 Stage61 同，且 Stage61 已证明 720p 无收益）。
  6. **过场/2D 帧**：r2 进世界前有 1 条（21:28:32，22.1 fps / 45.3 ms / 176 draws）；r3 有 1 条（21:32:27，15.2 fps / 65.9 ms / 302 draws）；r4 有 1 条（21:36:18，18.0 fps / 55.4 ms / 248 draws）；r1 无。这些不是 3D 世界性能，不计入结论。**r2/r4 的 `world-entry` 截图恰好截在这类 2D 过场画面上（截图时刻早于/紧邻首条 3D 记录），3D 世界画面见同局 `world-plus10`/`warm`/`measure-mid`/`measure-end`。**
  7. **未启用**：DRED（0 条）、GPU_TIMING（0 条）、未改原生 builder、未借 Vodka 开关、未开 Codex。

## 3. 关键时刻与启动耗时

| 局（tag） | 启动 UTC | 标题首帧 | NoMesh 路线选中 | 管线 `made`（条） | 管线完成（自启动） | 过场/2D | 首个 3D 世界（自启动） | 结束 |
|---|---|---|---|---|---|---|---|---|
| 1080p-r1（`s62-r1`） | 21:21:20 | +12.0 s | +24.1 s `automatic=true packed=true` | 60,627（resident 660 / blob 5,039 / skipped 5,446） | 21:23:06.18（**+106.0 s**） | — | 21:24:37.796（**+197.8 s**，驱动 197.0 s） | total 319.3 s，rc=1 强杀（30 s） |
| 1080p-r2（`s62-r2`） | 21:26:49 | +10.4 s | +6.5 s | 83,319（1,518 / 30,652 / 390） | 21:28:03.36（+74.3 s） | 21:28:32.22（22.1 fps / 176 draws） | 21:28:38.779（**+109.8 s**，驱动 103.4 s） | total 225.4 s，rc=1 强杀（30 s） |
| 1080p-r3（`s62-r3`） | 21:30:44 | +10.3 s | +5.1 s | 87,855（1,902 / 34,225 / 472） | 21:31:59.13（+75.2 s） | 21:32:27.03（15.2 fps / 302 draws） | 21:32:33.685（**+109.7 s**，驱动 102.7 s） | total 224.7 s，rc=1 强杀（30 s） |
| 720p-r1（`s62-r4`） | 21:34:35 | +11.7 s | +6.4 s | 87,855（1,905 / 34,342 / 471） | 21:35:50.38（+75.4 s） | 21:36:18.26（18.0 fps / 248 draws） | 21:36:24.845（**+109.8 s**，驱动 103.2 s） | total 225.1 s，rc=1 强杀（30 s） |

共同事件：每局 1 条 `host device: mesh shaders supported=false`；1 条 `LMB NoMesh private indirect scratch selected`；2 条 `audio spatial stream activated`（48000 Hz）；1 条 `pipelines: every queued one is made`（弃帧行 `M being made` 恒为 0）。
读法：热缓存局管线 `made` 83k–87.9k、其中 30.7k–34.3k 命中 `lmb62` blob 缓存，仍需新做 ~49k–53k 条；进世界耗时 = 管线完成 + 约 34–35 s。与 Stage61 基本一致（Stage61 热缓存 105.4–111.0 s）。

## 4. 世界内性能总表（Stage62，并与 Stage61 基线对照）

窗口 = 首个 3D 世界记录 +30 s 至 +60 s，各局 n=8 条记录（覆盖 24 个 present 帧）。

| 指标 | 1080p-r1（s62-r1） | 1080p-r2（s62-r2） | 1080p-r3（s62-r3） | 720p-r1（s62-r4） | Stage61 基线（1080p / 720p） |
|---|---|---|---|---|---|
| 实际输出分辨率（out.txt 证） | 1920×1080 | 1920×1080 | 1920×1080 | **1280×720** | 1920×1080 / **1280×720** |
| FPS（窗口 8 条） | 0.4（8/8） | 0.4（8/8） | 0.4（8/8） | 0.4（8/8） | 0.4（8/8）/ 0.4 |
| 帧间隔 ms：中位 / 均值 / 范围 | **2313.1** / 2321.11 / 2306.0–2353.2 | **2350.3** / 2346.29 / 2314.2–2387.2 | **2356.4** / 2357.61 / 2324.9–2395.9 | **2340.8** / 2340.97 / 2302.4–2369.2 | 2302.0–2342.65 / 2325.2（中位） |
| 1% low（粗，按 present 行最慢帧） | ≈0.4 fps（最慢 2365.1 ms） | ≈0.4 fps（最慢 2387.2 ms） | ≈0.4 fps（最慢 2395.9 ms） | ≈0.4 fps（最慢 2386.3 ms） | ≈0.4 fps |
| P95（present 行中位） | 2348.96 ms | 2371.75 ms | 2383.85 ms | 2371.25 ms | 2335.33–2419.61 ms |
| P99（present 行中位 / 最大） | 2331.7 / 2365.1 ms | 2352.75 / 2387.2 ms | 2364.35 / 2395.9 ms | 2343.85 / 2386.3 ms | 2309–2360 / 2346.8–2443.5 ms |
| ≥50 / ≥100 / ≥200 ms 帧 | 8/8 全部 | 8/8 | 8/8 | 8/8 | 8/8 全部 |
| draws/帧（中位，范围） | 9270（9225–9338） | 9231.5（9138–9562） | 9273（9172–9523） | 9237（9164–9586） | 9149–9432（中位） |
| GPU 侧 ms/帧（`ms on the GPU` 中位 / 最大） | 1602.05 / 2081.7 | 1543.95 / 1555.1 | 1496.65 / 1511.1 | 1624.3 / 1666.1 | 1607.75–1666.35（中位） |
| CPU `preparing` ms（中位） | 1.9 | 1.65 | 1.6 | 1.65 | 1.75–1.9 |
| dropped（无 host pipeline）/ 帧（中位） | 27.5（M being made=0） | 27.5 | 29 | 36.5 | 22–49.5 |
| indirect executions / 帧（中位） | 205.5 | 212.5 | 195.5 | 206 | 198.5–235.5 |
| GPU busy | the card about 100% busy ×8 | ×8 | ×8 | ×8 | ×8 |
| Reflex slept_ms（中位 / 最大） | 0.00 / 0.01 | 0.00 / 0.01 | 0.00 / 0.00 | 0.00 / 0.01 | 0.00 / 0.01 |
| VRAM own 中位 / 最大 MB（预算 15,376） | 7309 / 7468 | 7377.5 / 7463 | 7916 / 7930 | 7344.5 / 7446 | 7895–8427.5 / 8003–8448 |
| VRAM shared 中位 MB | 1825 | 1771 | 2094 | 2046 | 2261–2435 |
| recorder compute/raster packets 中位（区间≈3 帧） | —（未开 recorder） | 340,860 | 342,582.5 | 339,777.5 | 334,567.5–337,685 |
| recorder refused / single / multi / windows（中位，区间） | — | 627 / 19,944.5 / 0 / 0 | 571 / 19,959.5 / 0 / 0 | 612 / 19,856 / 0 / 0 | 575–606.5 / 19,613–19,798.5 / 0 / 0 |
| recorder max_recorded_packets / max_scratch_bytes | — | 253 / 64 MiB | 253 / 64 MiB | 253 / 64 MiB | 253 / 64 MiB |
| recorder record_cpu_ms（中位，区间） | — | 4,104.31 | 4,069.91 | 3,768.43 | 3,396.94–3,706.72 |

差异读法（Stage62 − Stage61，实测）：
- **帧率 / 帧时间：无可测差异。** 四局窗口内 fps 恒为 0.4；1080p 中位 2313.1–2356.4 ms（Stage61 2302.0–2342.65），720p 2340.8 ms（Stage61 2325.2 ms）。差值 +0.3%~+2.4%，在 0.4 fps 下 8 条样本的噪声范围内，无任何可感知收益。
- **GPU 侧 ms/帧略低：** 1080p 中位 1496.65–1602.05 ms（Stage61 1636.25–1666.35 ms），约 -2.6%~-10%；720p 1624.3 ms（Stage61 1607.75 ms，+1%）。由于总帧时间未降、且 GPU busy 仍 100%，`ms on the GPU` 的这点下降被等待/呈现路径或测量相位差抵消，**不能算帧率改善**。
- **packet 计数同量级略高：** compute/raster packets 中位 +1.5%~+2.3%；`single` +0.8%~+1.7%；`refused` 571–627（Stage61 575–606.5）—— 前缀原子竞争削减只作用在 GPU 侧预算字更新，未改变派发/拒绝数量。
- **显存 own 中位低约 0.5–0.9 GB**（7309–7916 vs 8201–8427.5 1080p；7344.5 vs 7895 720p），shared 低约 0.4–0.6 GB；预算 15.4 GB 下仍远不紧张，**不是瓶颈**，成因未定位。
- **启动/进世界、错误计数、拒绝计数与 Stage61 持平**（未因改名/重打包产生回退）；无不稳定崩溃（0 ERROR/0 panic/0 DRED/0 GPU_TIMING）。
- **综合：Stage62 的前缀预算原子竞争削减在 V100 上是阴性结果 —— 该原子竞争不在世界帧的关键路径上；瓶颈仍是每帧 ~9.2k draws 的 NoMesh 模拟与 GPU 侧 ~1.5–1.6 s 工作量。**

## 5. 证据计数（逐局，来自日志全文统计）

| 计数 | 1080p-r1 | 1080p-r2 | 1080p-r3 | 720p-r1 |
|---|---|---|---|---|
| `host pipeline: refused`（0x80070057） | 1262 | 1278 | 1278 | 1278 |
| `NoMesh raster link refused` | 342 | 342 | 342 | 342 |
| `packed sibling refuses` | 2428 | 2436 | 2432 | 2448 |
| `LMB NoMesh: real enhanced compute/raster route selected` | 1 | 1 | 1 | 1 |
| `LMB NoMesh private indirect scratch selected` | 1 | 1 | 1 | 1 |
| `mesh shaders supported=false` | 1 | 1 | 1 | 1 |
| `pipelines: every queued one is made` | 1 | 1 | 1 | 1 |
| `audio spatial stream activated` | 2 | 2 | 2 | 2 |
| `DRED` / `GPU_TIMING` | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| `ERROR ` / `panicked` | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

NoMesh raster link 拒绝原因直方图（每局一致，共 342 条，~30 个不同 GFX10 偏移）：以 `GFX10 code at 0xe5c` ×68、`0xc2c` ×30、`0x2b64` ×28、`0x68d4` ×24 为主，其余单偏移个位数（详见各局 `analysis.json` 的 `evidence.refusal_reasons`）。与 Stage61 完全一致。

## 6. 限制与未覆盖

- 第三方用户 GPU 计算进程全程在场（见 §2 偏差 1）：测量是在非独占、GPU util 被钉在 99–100% 的背景下的相对比较，Stage61/Stage62 同条件可比；绝对帧时间不能在空闲 GPU 上直接外推，建议空闲复核。
- 0.4 fps 下 60 s 只有 8 条统计行 / 24 个 present 帧，1% low / P99 粒度很粗（~7 s/行）。
- 720p 只做 1 局；1080p 3 局。
- 冷缓存只 1 次（r1，新空 `lmb62`）；热缓存 3 局。
- `ms on the GPU` 为引擎自报 GPU 队列忙时（`LARP_CARD_CLOCK=1` 采样），非 Nsight/PIX 级硬件计数器；第三方 GPU 负载会与之竞争。
- 只测了 `series-s` 一条路线/一个存档场景（Key Lento 街景）；未测其它场景/过场/标题帧率（标题 60 fps 级为 2D UI 帧，非世界性能）。
- 未覆盖：DRED、GPU_TIMING、原生 mesh builder、其它 upscaler/FG、其它分辨率（仅 1080p/720p 两档）。

## 7. 结论

1. Stage62（`dbbca7c8`，artifact `17931291164`）四局在 V100 上均稳定进入 3D 世界（+197.8 s 冷 / +109.7–109.8 s 热），无错误/崩溃证据，画面为与 Stage61 相同的 Key Lento 街景。
2. 世界内 **0.4 fps**（帧间隔中位 2313.1–2356.4 ms，1080p；2340.8 ms，720p），**~9.2k draws/帧，GPU 100% busy，GPU 侧 ~1.5–1.6 s/帧，CPU prepare ~1.6–1.9 ms，VRAM 峰值 7.4–7.9 GB / 15.4 GB** —— 与 Stage61 基线在帧率与帧时间上无统计差异。
3. Stage62 对 `nomesh_window.rs` 每 list 前缀预算字原子竞争的削减**没有转化为可测量的性能收益**（GPU 侧 ms 微降、显存略降，但帧时间持平），属于阴性结果；仍未达可玩，**不建议发布**。
4. 下一步仍应聚焦减少每帧 draws/NoMesh 模拟工作量或真正原生 GPU 路径；仅在空闲 GPU 上复核一次即可确认绝对值。
