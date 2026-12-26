# LMB 候选 Stage61 · V100 基准：`lmb-dev` `083de72f`（自动 NoMesh）1920×1080 三局 + 1280×720 一局

- 任务：`lmb-v100-20261227-stage61`（`workbuddy-queue` 任务 JSON，`kind=lmb_v100_benchmark`，`schema=1`）
- 结果目录：`workbuddy/results/lmb-v100-20261227-stage61/`（分支 `workbuddy-queue`）
- 候选包：GitHub Actions run `51982111844` / artifact `17925643504`，仓库 `cgz12345/vodka-legacy`，分支 `lmb-dev`，wrapper `083de72f45f0f54138fb39d7e6bdb186bdf5e564`，源码树 `86cb678a913fed4fb41e941ebdacf7dff5310dd4`（源码提交 `d5d14ff9…`，上游 `eb5ba056…`）；`BUILD.json`：`production_ready=false`、`includes_game_assets=false`、`uses_built_in_shader_translation=true`、`variant="minimal Windows x64; no optional vendor DLLs"`
- 测试机：本机（WorkBuddy local V100 tester，owner 授权），NVIDIA Tesla V100-SXM2-16GB（`LARP_ADAPTER=V100`，无原生 mesh shader），桌面 2560×1440，窗口模式，帧生成关，zh-CN
- 测试时间：2026-12-26 20:42–21:09 UTC（本机 12-27 04:42–05:09）；计测 4 局：`1080p-r1/r2/r3`、`720p-r1`
- 判定：**四局全部成功进入并渲染 3D 游戏世界（Key Lento 街景，截图可证），无 ERROR / panic / DRED / GPU_TIMING；但世界内一律 0.4 fps（约 2.3 s/帧，约 9.2k draws/帧），720p 与 1080p 无差别，仍完全不可玩。** 相对 Stage41 旧基线（0.1–0.2 fps、10m45s 进世界、20,026 条 NoMesh 拒绝）在启动与管线拒绝上有数量级改善，但物理性能瓶颈未解决。

## 0. 一句话结论

| 问题 | 结果 |
|---|---|
| 候选包是否与任务要求一致？ | 是。artifact 归档 sha256 `12bdd39098880f37c7f8c89b29841e125a6d47c80eaa9fe092abeac4faf92b8b` 与任务一致；解包 `bin/larp.exe`（44,854,272 B，sha256 `32467d7d7b782bcf004386b083cc3d0e4541f720ed6409d1109e63fd498f048a`）、`larp-launcher.exe`（`bcfb66b9…`）、`bin/shader_tune_table.json`（`240a83a1…`）均与包内 `SHA256SUMS.txt` 一致；`BUILD.json` wrapper/source_tree 与任务字段逐字一致 |
| 安装与隔离是否合规？ | 是。独立目录 `C:/v100-work-lmb/stage61/`（独立于 Vodka 目录）；cache junction → 独立 `C:/v100-caches/lmb61`；每局独立存档副本 `runs/<tag>/data`（从 `test-1225/shared/data-master` 复制）；未借任何 Vodka 开关/目录；未提交 EXE/DLL/着色器包/缓存/存档 |
| 1920×1080 是否可玩？ | 否。世界内 **0.4 fps**，帧间隔中位 2303–2343 ms（四局均值 2303–2355 ms，最慢 2429 ms），draws/帧 9149–9432（中位）。100% 帧 ≥200 ms |
| 1280×720 单独 profile 是否改善？ | 否。`720p-r1` 经 `out.txt` 证实标题以 `1280x720 from settings.ini` 输出，世界内仍 **0.4 fps**，中位 2325.2 ms，9256.5 draws/帧，GPU 侧 1607.75 ms/帧；与 1080p 无统计差别 → 瓶颈不是像素填充，而是每帧 ~9.2k draws 的 NoMesh 模拟计算量 |
| 首次进世界时间 | 标题首帧 9.4–11.6 s；管线全部 `made` 83,312–87,858 条，r1 用 160 s（半冷缓存），r2–r6 用 75–77 s（热缓存）；首个 3D 世界记录 **189.4 s**（r1，半冷）/**105.4–111.0 s**（r2–r6，热）自启动 |
| GPU busy / wait | 每条窗口记录均为 `the card about 100% busy`；`ms on the GPU` 中位 1607.75–1666.35 ms，占每帧 ~2.3 s 的约 70%；CPU `preparing` 仅 1.4–2.4 ms；Reflex `slept_ms` 0.00–0.01（无主动限帧休眠）。**世界帧是 GPU 侧受限**（NoMesh 模拟 ~9.2k draws/帧） |
| mesh prepare / packet dispatch | 每 ~7 s 记录区间（约 3 帧）：`compute_packets`=`raster_packets` 中位 **334,567.5–337,685**（≈11 万 packet/帧）；`single` 19,613–19,798.5（≈6.5k/帧）；`refused` 575–606.5（≈190–200/帧）；`multi` 0、`windows` 0、`max_recorded_packets` 253、`max_scratch_bytes` 64 MiB（67,108,864 B）、`record_cpu_ms` 3,396.94–3,706.72（CPU 侧记录合计，非活动 GPU 计数） |
| VRAM | 窗口内 own 中位 7895–8427.5 MB / 峰值 8003–8448 MB（预算 15,376 MB）；shared 中位 2261–2435 MB → 显存不是瓶颈 |
| 错误 / 崩溃证据 | 四局均 0 条 `ERROR `、0 条 `panicked`、0 条 DRED、0 条 GPU_TIMING；`host pipeline: refused` 1,258–1,284 条（全部 0x80070057 参数错误）；`NoMesh raster link refused` **342 条**（全部 `GFX10 code at 0x…: no input row left for emulated mesh corner is not supported`，约 30 个不同偏移，最多 0xe5c ×68）；`packed sibling refuses` 2,448–2,490 条；`mesh shaders supported=false` 1 条；自动 NoMesh 路线 1 条/局 |
| 与 Stage41 旧基线相比 | 进世界 10m45s → 189 s（半冷）/ 104–111 s（热）；标题管线 60,632 → 83k 条但耗时 6.5 min → 75–160 s（blob 缓存命中 30.7k–34.0k）；NoMesh raster link 拒绝 20,026 → 342（**-98.3%**，主导的 `unsupported unpack component type` 全部消失）；`host pipeline refused` 1,258 → 1,258–1,284（无变化）；世界帧 0.1–0.2 fps（6.3–8.1 s/帧）→ 0.4 fps（2.3 s/帧，后段 0.7 fps / 1.4 s），约 2–3 倍但仍 sub-1 fps |
| 画面取证 | 四局均有世界截图：`1080p-r1` 的 Key Lento 招牌/三角梅/棕榈街景（窗口标题 `Americas | larp 0 fps 2374.9 ms/frame 9562 draws/frame`，内嵌 overlay `1 FPS | 1536.7 ms | VRAM 8.2/15G`）；`1080p-r2/r3`、`720p-r1` 的 `world-entry`/`world-plus10`/`warm`/`measure-mid`/`measure-end`；r2 的 `world-entry` 是进世界前的 2D 过场（角色坐船美术图，P 标） |
| 结论 | **Stage61 让 V100 每次都能稳定进世界并快速启动，NoMesh link 拒绝几乎清零；但世界内 0.4 fps、GPU 100% busy、~9.2k draws/帧、GPU 侧 1.6 s/帧，距离可玩（≥30 fps 或至少 ≥10 fps）仍差 25–75 倍。不建议发布；下一步必须减少每帧 draws/NoMesh 模拟量或走真正的原生 GPU 路径。** 另：全程有 owner 侧第三方 GPU 计算进程在场（脱敏，未触碰），需在空闲 GPU 复核 |

## 1. 包核验、部署与隔离

| 项 | 值 |
|---|---|
| artifact | run `51982111844`（仓库 `cgz12345/vodka-legacy`），artifact `17925643504`；下载归档 `artifact-17925643504.zip` 本地留存（不入包），sha256 `12bdd39098880f37c7f8c89b29841e125a6d47c80eaa9fe092abeac4faf92b8b`（=任务 `artifact_sha256`） |
| 内层包 | `lmb-legacy-dev-083de72f45f0f54138fb39d7e6bdb186bdf5e564.zip`，解包至 `C:/v100-work-lmb/stage61/` |
| `bin/larp.exe` | 44,854,272 B，sha256 `32467d7d7b782bcf004386b083cc3d0e4541f720ed6409d1109e63fd498f048a`，与 `SHA256SUMS.txt` 一致 |
| `larp-launcher.exe` | sha256 `bcfb66b9…`（完整值见 `artifact/SHA256SUMS.txt`），与 `SHA256SUMS.txt` 一致 |
| `bin/shader_tune_table.json` | sha256 `240a83a1…`，与 `SHA256SUMS.txt` 一致 |
| `BUILD.json` | wrapper_commit `083de72f…`、source_commit `d5d14ff92e85bf5b2dba135e7583f1fb3be7f7ef`、source_tree `86cb678a…`、upstream_commit `eb5ba056…`、`production_ready=false`、`includes_game_assets=false`、`compiled_override_count=0`、`uses_built_in_shader_translation=true`、`variant="minimal Windows x64; no optional vendor DLLs"`（全文见 `artifact/BUILD.json`） |
| 目录与缓存隔离 | 安装 `C:/v100-work-lmb/stage61/`；cache junction → `C:/v100-caches/lmb61`；每局 `runs/<tag>/data/7952987A/` 为独立存档副本（自 `test-1225/shared/data-master` 整份复制）；`LARP_HOME` 指向本局目录；未使用任何 Vodka 目录或开关 |
| 启动方式 | `larp.exe run <GAME_EXE> --execute --console series-s --card-budget 14848`；逐局完整 env 写入 `logs/<label>/env.json` |
| 文件入包策略 | 仅文本证据/脱敏日志/截图/元数据；无 EXE/DLL/着色器包/缓存/完整存档；EXE 仅以哈希记录 |

## 2. 方法与偏差披露

**BASE（每局清空 `LARP_*`/`LMB_*` 后设置；均写入 `logs/<label>/env.json`）**：
`LARP_GAME_DIR=<game dir>; LARP_CACHE_DIR=C:\v100-caches\lmb61; LARP_DATA_DIR=<run>\data; LARP_HOME=<run>; LARP_DISPLAY_MODE=windowed; LARP_RESOLUTION=1920x1080; LARP_FRAME_GENERATION=off; LARP_LOG=info; LARP_LANGUAGE=zh-CN; LARP_PROMPTS=auto; LARP_ALLOW_NO_RT=1; LARP_ADAPTER=V100; LARP_CARD_CLOCK=1; LARP_SKIP_NV_PROFILE_PROMPT=1`

- **`LARP_CARD_CLOCK=1`**：按文档开启 GPU queue busy-time 采样，用于报告/overlay 的 “the card about 100% busy” 与 `ms on the GPU`；不改渲染路径。
- **`LARP_SKIP_NV_PROFILE_PROMPT=1`**：文档化的 QA bypass，用于绕过 V100 上首次启动出现的交互式 NVIDIA 着色器堆（2048 MiB）profile 提示弹窗（该弹窗卡住首次启动，见 §2 偏差）；不改驱动 profile。
- **`LMB_NOMESH_METRICS=1`**（仅 `1080p-r2`、`1080p-r3`、`720p-r1`）：开启 `LMB NoMesh recorder interval` packet 遥测（源码 `crates/larp-gpu/src/draw.rs:744` 附近已核对）；日志自称 “CPU totals, recorded commands; active GPU counts unknown”。有 recorder 的局帧时间（2302–2325 ms 中位）与无 recorder 的 `1080p-r1`（2343 ms 中位）一致 → 未把帧率拖慢，但记录的 `record_cpu_ms` 3.4–3.7 s/区间是额外 CPU 开销，读数按“每 ~7 s 区间约 3 帧的 CPU 合计”解读。
- **四局明细**：
  - `1080p-r1`（tag `s61-r3`）：BASE，1920×1080（`out.txt`：`the title's output size this run: 1920x1080 from …settings.ini`）。本局被本机作业窗口在 +601 s 外部结束，未记录 `rc`/关闭耗时；数据来自驱动每 10 s 写入的 `stats.json`/`timeline.json` 与游戏日志。
  - `1080p-r2`（tag `s61-r4`）：BASE + `LARP_RESOLUTION=1280x720`（**未生效**，`out.txt` 仍 1920×1080）+ `LMB_NOMESH_METRICS=1` → 实为 1080p 重复局。
  - `1080p-r3`（tag `s61-r5`）：BASE + `LARP_NATIVE_OUTPUT=1280x720`（**未生效**，`out.txt` 仍 1920×1080，`ours put in: resolution 1920x1080`）+ `LMB_NOMESH_METRICS=1` → 实为 1080p 重复局。
  - `720p-r1`（tag `s61-r6`）：BASE + `LARP_RESOLUTION=1280x720` + `LMB_NOMESH_METRICS=1`，但驱动在启动前把本局运行副本 `data/7952987A/settings.ini` 的 `resolution` 改为 `1280x720` → **真正 1280×720**（`out.txt`：`the title's output size this run: 1280x720 from …settings.ini`、`ours put in: resolution 1280x720 (the title's 1920x1080)`；见 `logs/720p-r1/resolution-lines.txt`）。
  为什么必须改 settings.ini：源码 `crates/larp-hle/src/settings.rs`（`use_saved_output`/`env()`）与 `settings/extra.rs`、`settings/store.rs` 显示已保存的输出分辨率优先于 `LARP_RESOLUTION`/`LARP_NATIVE_OUTPUT`；两次环境变量尝试（r4、r5）被 `out.txt` 判定无效后，改为改“运行副本”的 settings.ini，得到独立 720p profile（未改共享模板 `data-master`）。
- **默认存档设置**：`data-master` 的 settings.ini 自带 `resolution=1920x1080`；标题首次设置应用日志显示质量多为 medium/low（`directional_shadow_quality medium`、`reflection_quality medium`、`bvh_quality low`、`rt_*` 多数 low/off）—— 这是 LMB 自带存档的默认值，未人为调低/调高。
- **Upscaler / FG**：saved profile 文本含 `scaling_mode 1/1`（xess/balanced），但 Stage61 是 minimal 包、无 vendor DLL（无 `libxess.dll`/DLSS），日志 `dlss not used`，实际走内建路径；`LARP_FRAME_GENERATION=off`。
- **进世界判定与窗口**：驱动在标题可见（draws ≥4）时每若干秒置前+发送 Enter；日志帧行 `X fps, Y ms/frame (… ms preparing; … ms on the GPU; …), N draws/frame; dropped per frame: D without a host pipeline (M being made), I indirect executions; the card about …% busy`。口径：**3D 世界帧 = `draws ≥ 1000`**，`100 ≤ draws < 1000` 记为过场/2D/过渡帧（不计入性能）。计测窗口 = 首个 3D 世界记录时间 + warmup(30 s) 至 +measure(60 s)。四局窗口内各恰好 **8 条**统计行、present 行覆盖 **24 个**实际 present 帧 —— 这是 0.4 fps 下 60 s 能拿到的全部样本，**1% low / P99 粒度粗**（每行 ~7 s 含 ~3 帧），只能作量级参考。
- **收尾**：窗口终点后 `PostMessage(WM_CLOSE)` 等 25 s；0.4 fps 下窗口未响应，四局中 r2–r4（`s61-r4/r5/r6`）25 s 未退出 → `terminate()` 自己的子进程，记为 `rc=1, forced_terminate=true, close_seconds=25`，**不是崩溃**（日志 0 ERROR / 0 panic）。`1080p-r1` 被作业窗口外部结束（见上）。
- **采样与截图**：驱动每 2 s 采 `nvidia-smi`（`gpu.csv`：util/mem/power/temp）；窗口标记时刻截桌面（`shots/`）；`1080p-r1` 的 `world-entry.jpg` 为进世界瞬间，另有手动 `world-live-044717.jpg`（窗口标题可见）。
- **偏差披露（重要）**：
  1. **第三方用户 GPU 计算进程**：四局全程 `nvidia-smi --query-compute-apps` 均列出一个用户侧第三方 GPU 计算进程（脱敏为 `<third-party-process>`；PID 在各局间变化，显存恒定约 534 MiB，GPU util 采样 99–100%，功耗 ~240 W 峰值）。按队列协议**未触碰、未终止**，也**未因此停测**；四局受同一背景负载影响。`gpu-procs-redacted.txt` 与 `gpu.csv` 已入包。**建议 owner 在 GPU 空闲时复核一轮**。
  2. **交互式 NVIDIA 着色器堆 profile 弹窗**：首次启动（未计入四局）卡在该弹窗；加 `LARP_SKIP_NV_PROFILE_PROMPT=1` 后正常。此为文档化 QA bypass，不改驱动 profile。
  3. **r1 作业窗口结束**：本机作业运行器外部结束于 +601 s（历史记录有两次更早的中断），因此 r1 的缓存为“半热”（`made=83312` vs 热缓存 `87853/87858`）；r1 的计测数据完整（窗口在 20:46:16–20:47:16，20:52:37 才结束），但无 `total_seconds/rc`。r1 之后（r4/r5/r6）改为显式长超时，均正常在 ~221 s 自行收尾。
  4. **recorder 读数性质**：`LMB NoMesh recorder interval` 的 packet 计数是 CPU 侧记录的已生成/已派发命令合计（每 ~7 s 区间覆盖 ~3 帧），日志自己也写 `active GPU counts unknown`，不能当作 GPU 实际执行的 packet 计数。
  5. **只做 1 次真正 720p 局**：任务 `min_runs=1, preferred_runs=3`；本机时间与用户 GPU 并发限制下做了 4 局（3 局 1080p 重复 + 1 局 720p），**未做到每个 profile 3 局**。
  6. **过场/2D 帧**：r2 进 3D 世界前有 1 条 2D/过场帧记录（20:55:00，21.3 fps / 46.9 ms / 205 draws，截图 `world-entry-2d-cutscene.jpg`）；r6 有 1 条（21:06:57，12.2 fps / 81.8 ms / 382 draws）；r1 在世界后段（20:50:27）有 1 条（19.9 fps / 50.3 ms / 291 draws）。这些不是 3D 世界性能，不计入结论。
  7. **未启用**：DRED（0 条）、GPU_TIMING（0 条）、未改原生 builder、未借 Vodka 开关、未开 Codex。

## 3. 关键时刻与启动耗时

| 局（tag） | 启动 UTC | 标题首帧 | NoMesh 路线选中 | 管线 `made`（条） | 管线完成（自启动） | 过场/2D | 首个 3D 世界（自启动） | 结束 |
|---|---|---|---|---|---|---|---|---|
| 1080p-r1（`s61-r3`） | 20:42:37 | +9.4 s | +4.96 s `automatic=true packed=true` | 83,312（resident 1748 / blob 31619 / skipped 385） | 20:45:16.92（**+159.9 s**） | 20:50:27（后段） | 20:45:46.398（**+189.4 s**） | 作业窗口 +601 s 外部结束 |
| 1080p-r2（`s61-r4`） | 20:53:16 | +11.6 s | +6.44 s | 83,322（1781 / 30729 / 385） | 20:54:31.33（+75.3 s） | 20:55:00.01（21.3 fps / 205 draws） | 20:55:06.410（**+110.4 s**，驱动判定 104.1 s） | total 221.2 s，rc=1 强杀 |
| 1080p-r3（`s61-r5`） | 21:01:15 | +11.4 s | +6.89 s | 87,858（1906 / 33765 / 471） | 21:02:31.80（+76.8 s） | —（无，窗前后无 100–999 帧） | 21:03:00.377（**+105.4 s**，驱动 105.0 s） | total 222.1 s，rc=1 强杀 |
| 720p-r1（`s61-r6`） | 21:05:13 | +11.5 s | +6.97 s | 87,853（1907 / 33995 / 471） | 21:06:29.74（+76.7 s） | 21:06:57.40（12.2 fps / 382 draws） | 21:07:03.983（**+111.0 s**，驱动 103.8 s） | total 220.9 s，rc=1 强杀 |

共同事件：每局 1 条 `host device: mesh shaders supported=false`（硬件事实）；1 条 `LMB NoMesh private indirect scratch selected`；2 条 `audio spatial stream activated`（48000 Hz 空间音频流）；1 条 `pipelines: every queued one is made, the title gets its input made=…`（无管线仍处于 making，弃帧行 `M being made` 恒为 0）。

读法：
- 半冷缓存（r1）到管线完成要 160 s；热缓存（r2–r6）管线数 83k–88k 但 75–77 s 完成，且 30k–34k 条是 `loaded_with_blob`（命中 `C:/v100-caches/lmb61` 的 blob 缓存）——说明缓存有效，但每次仍要新做 ~53k–54k 条管线（made − loaded_with_blob）。
- 进世界耗时 = 管线完成 + 约 29–35 s（加载/过场/首帧）。

## 4. 世界内性能总表

窗口 = 首个 3D 世界记录 +30 s 至 +60 s，各局 n=8 条记录（覆盖 24 个 present 帧）。

| 指标 | 1080p-r1（s61-r3） | 1080p-r2（s61-r4） | 1080p-r3（s61-r5） | 720p-r1（s61-r6） |
|---|---|---|---|---|
| 实际输出分辨率（out.txt 证） | 1920×1080 | 1920×1080（尝试 720p 失败） | 1920×1080（尝试 720p 失败） | **1280×720** |
| FPS（窗口 8 条记录） | 0.4（8/8） | 0.4（8/8） | 0.4（8/8） | 0.4（8/8） |
| 帧间隔 ms：中位 / 均值 / 最慢 | **2342.65** / 2354.78 / 2428.6 | **2306.75** / 2302.62 / 2336.9 | **2302.0** / 2309.93 / 2361.0 | **2325.2** / 2322.21 / 2346.2 |
| 1% low（粗，按 present 行最慢帧） | ≈0.4 fps（最慢 2443.5 ms） | ≈0.4 fps（最慢 2346.8 ms） | ≈0.4 fps（最慢 2361.1 ms） | ≈0.4 fps（最慢 2356.7 ms） |
| P95（present 行中位） | 2419.61 ms | 2337.76 ms | 2353.09 ms | 2335.33 ms |
| P99（present 行中位 / 最大） | 2360.25 / 2443.5 ms | 2309.45 / 2346.8 ms | 2310.9 / 2361.1 ms | 2327.5 / 2356.7 ms |
| ≥50 ms 帧 / 行数 | 8/8（全覆盖） | 8/8 | 8/8 | 8/8 |
| ≥100 ms | 8/8 | 8/8 | 8/8 | 8/8 |
| ≥200 ms | 8/8 | 8/8 | 8/8 | 8/8 |
| draws/帧（中位，范围） | 9432（9220–9632） | 9149（9021–9448） | 9176（9086–9342） | 9256.5（9141–9483） |
| GPU 侧 ms/帧（`ms on the GPU` 中位） | 1636.25 | 1660.75 | 1666.35 | 1607.75 |
| CPU `preparing` ms（中位） | 1.85 | 1.75 | 1.9 | 1.85 |
| dropped（无 host pipeline）/ 帧（中位） | 49.5（M being made=0） | 22 | 30.5 | 33 |
| indirect executions / 帧（中位） | 235.5 | 200 | 198.5 | 203 |
| GPU busy | the card about 100% busy ×8 | ×8 | ×8 | ×8 |
| Reflex slept_ms（中位 / 最大） | 0.00 / 0.01 | 0.00 / 0.01 | 0.00 / 0.01 | 0.00 / 0.01 |
| VRAM own 中位 / 最大 MB（预算 15,376） | 8201 / 8381 | 8322 / 8357 | 8427.5 / 8448 | 7895 / 8003 |
| VRAM shared 中位 MB | 2261 | 2367 | 2435 | 2354.5 |
| recorder compute/raster packets 中位（区间≈3 帧） | —（未开 recorder） | 334,567.5（329,177–340,427） | 334,991（331,185–343,347） | 337,685（334,122–342,671） |
| recorder refused / single / multi / windows（中位，区间） | — | 575 / 19,613 / 0 / 0 | 587.5 / 19,771 / 0 / 0 | 606.5 / 19,798.5 / 0 / 0 |
| recorder max_recorded_packets / max_scratch_bytes | — | 253 / 64 MiB | 253 / 64 MiB | 253 / 64 MiB |
| recorder record_cpu_ms（中位，区间） | — | 3,396.94 | 3,496.47 | 3,706.72 |

阶段读法：
- **窗口 60 s 内 fps 恒为 0.4**，帧间隔分布极窄（最小 2012 ms 出现在 r3/r5 的首个世界记录，窗口内最慢 2443.5 ms），即 0.4 fps 是稳定状态而非卡顿抖动。
- **r1 后段**（20:50:32–20:52:36，23 条，draws ≥1000 但降到 ~6.5k）：0.7 fps / 中位 1402.2 ms / GPU 中位 1282.1 ms / dropped 中位 145 / indirect 中位 334。世界后段（更空旷的街景）更快，说明**帧时间与 draws/帧 强相关**（9.2k draws ≈ 2.3 s，6.5k draws ≈ 1.4 s → 约 0.2–0.25 ms/draw 的边际成本）。
- **720p vs 1080p**：0.4 fps、中位 2325.2 vs 2306.8–2342.65 ms、9256.5 vs 9149–9432 draws、GPU 侧 1607.75 vs 1636.25–1666.35 ms —— 差异均在噪声内，**降分辨率零收益**。这与 “GPU 侧 1.6 s / CPU preparing 1.9 ms” 一起排除像素填充/后处理为瓶颈，指向每帧 ~9.2k draws 的 NoMesh 模拟（compute/raster packet 生成与执行）与 GPU 侧工作量。
- **VRAM 充足**：峰值 8.4 GB / 15.4 GB 预算，不是显存压力；shared 2.3–2.4 GB 稳定。
- **无卡顿抖动可分**：所有帧都 >2 s，50/100/200 ms 卡顿计数无区分意义（全部命中“全部帧”）。

## 5. GPU busy / wait、mesh prepare / packet dispatch

- **busy / wait**：世界窗口每条记录均为 `the card about 100% busy`；`ms on the GPU` 中位 1607.75–1666.35 ms（占帧 ~70%），余下 ~0.6–0.7 s 在 CPU/呈现/驱动侧等待（`preparing` 仅 1.4–2.4 ms，说明大部分等待不是 CPU 准备命令缓冲）。Reflex `slept_ms` 0.00–0.01 ms、`sleeps` 2–4/行 → 没有主动限帧/休眠拖延，0.4 fps 是真实渲染耗时。
- **mesh prepare**：日志 `… ms preparing; … ms on the GPU` 的 preparing 侧极低（中位 1.85 ms），与 Stage41 不同的一个新数字（Stage41 未测到该分解）。
- **packet dispatch**（仅 recorder 局，区间 ≈7 s≈3 帧的 CPU 合计）：compute_packets = raster_packets（两条相等）约 33.5 万/区间 ≈ 11 万/帧；`single` ≈ 1.96 万/区间 ≈ 6.5k/帧；`refused` ≈ 575–606/区间 ≈ 190–200/帧（recorder 自身拒收记录量，与管线拒绝计数不是同一口径）；`multi`=0（无多组批量）；`windows`/`mapped_windows`=0（没有任何 window 映射）；`max_recorded_packets`=253、`max_scratch_bytes`=64 MiB（私有间接 scratch 命中上限）。`record_cpu_ms` 3.4–3.7 s/区间（≈1.1–1.2 s/帧的 CPU 记录工作）——这是打开 recorder 时额外的 CPU 开销，但三局帧时间与未开 recorder 的 r1 相同，结论不受影响。
- **拒帧**：每帧 `dropped per frame: D without a host pipeline (M being made)` 的 D 为 22–50（窗口），M 恒 0 → 300 个左右管线被拒绝后其 draw 被直接丢弃（对应 `host pipeline refused`/`NoMesh raster link refused`），对画质可能有缺失（截图未见明显缺件，但无法逐项比对）。

## 6. 失败/拒绝证据计数（四局全日志）

| 证据模式 | 1080p-r1 | 1080p-r2 | 1080p-r3 | 720p-r1 | 备注 |
|---|---|---|---|---|---|
| `host pipeline: refused` | 1,258 | 1,284 | 1,278 | 1,278 | 原因全部 `参数错误。 (0x80070057)` |
| `NoMesh raster link refused` | 342 | 342 | 342 | 342 | 全部 `GFX10 code at 0x…: no input row left for emulated mesh corner is not supported`；偏移分布：0xe5c ×68、0xc2c ×30、0x2b64 ×28、0x68d4 ×24、0x6848/0xec0/0x65fc 各 ×18、0x2b3c ×16、0x6900/0x6b7c/0x6840 各 ×12… |
| `packed sibling refuses` | 2,490 | 2,448 | 2,462 | 2,456 | 标题像素副作用/不兼容视图警告 |
| `LMB NoMesh: real enhanced compute/raster route selected automatic=true packed=true` | 1 | 1 | 1 | 1 | 自动路线，未设实验开关 |
| `LMB NoMesh private indirect scratch selected` | 1 | 1 | 1 | 1 | |
| `host device: mesh shaders supported=false` | 1 | 1 | 1 | 1 | 硬件事实，未伪造 |
| `pipelines: every queued one is made…` | 1 | 1 | 1 | 1 | made=83312 / 83322 / 87858 / 87853 |
| `audio spatial stream activated` | 2 | 2 | 2 | 2 | |
| `DRED` / `GPU_TIMING` / `panicked` / `ERROR ` | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 输入大小写敏感匹配；另无 device removed / TDR |
| 3D 世界帧行数（draws ≥1000） | 63 | 14 | 15 | 15 | r1 运行 601 s 故更多 |
| 过场/2D 帧行（100 ≤ draws < 1000） | 1 | 1 | 0 | 1 | 不计性能 |

要点：Stage61 的 `NoMesh raster link refused` 只剩 Stage41 的 **1.7%（342 vs 20,026）**，且全部是 `no input row left for emulated mesh corner`，**Stage41 占 98.3% 的 `unsupported unpack component type` 已消失**。但 `host pipeline: refused 0x80070057` 仍在（与 Stage41 1,258 条持平），每帧依然丢 22–50 个 draw。

## 7. 与 Stage41 旧基线对比（`test-1225/stage-lmb2/REPORT.md`，c019538）

| 项 | Stage41（2026-12-25） | Stage61（本轮） | 变化 |
|---|---|---|---|
| 构建 / 源码 | c019538，源码树 4b863d20 | 083de72f，源码树 86cb678a | — |
| 自动 NoMesh 路线 | 已生效 | 已生效（1 条/局） | 无变化 |
| 标题到管线完成 | 约 6.5 min，60,632 条 | 75–77 s（热）/ 160 s（半冷），83k–88k 条（其中 30.7k–34.0k blob 命中、385–471 skipped） | 耗时 **-81%~-93%**；管线数变多但 blob 命中吸收 |
| 标题阶段 GPU 利用率 | 均值 5.9%（编译/翻译 CPU 侧受限） | 未单独统计标题阶段；r3 全程采样均值 82.3%（含世界阶段） | 不可直接比 |
| 启动到首帧 3D 世界 | **10m45s** | **189.4 s**（半冷）/ **104–111 s**（热） | **-71%~-84%** |
| 世界内 FPS | **0.1–0.2 fps** | **0.4 fps**（后段 0.7 fps） | **约 2–3 倍** |
| 帧时间 | 6,327–8,103 ms | 2,302–2,359 ms（窗口），后段 ~1,402 ms | 约 -63%~-70% |
| draws/帧 | 3,716–4,379 | 9,149–9,432（后段 ~6.5k） | draws 更多但更便宜（NoMesh 路径改变） |
| `NoMesh raster link refused` | 20,026 条 / 3,160 hash（98.3% `unsupported unpack component type`） | **342 条**（全部 `no input row left…`，约 30 个偏移） | **-98.3%** |
| `host pipeline refused 0x80070057` | 1,258 | 1,258–1,284 | 持平 |
| 画质 | 世界画面正常（植被/三角梅/棕榈/电线） | 同场景正常（Key Lento 招牌/植被/街景），未见明显破图 | 相当 |
| WM_CLOSE 退出 | 90 s 未退→强杀 | 25 s 未退→强杀（r2–r4；r1 外部结束） | 一致（0.4 fps 下窗口不处理关闭消息） |
| 结论 | 能进世界但不可用 | 能稳定进世界、启动大改善、仍 0.4 fps 不可玩 | 仍不够可玩 |

**判读**：Stage61 真正解决了 Stage41 的两个“启动/管线”痛点（标题编译时长、20k 条 NoMesh link 拒绝），进世界稳定在 1.7–3 分钟；但**世界帧的性能与可玩性没有跨过门槛**：~9.2k draws/帧 × NoMesh 模拟 → GPU 侧 1.6 s/帧、总帧 2.3 s，降到 720p 无效。0.4 fps 下键鼠交互、过场、菜单都不现实，**不具备发布/游玩条件**。

## 8. 画面取证

- `1080p-r1`：`title-ready.jpg`（标题/进度）、`world-entry.jpg`（进世界首帧）、`world-in-game.jpg`（`world-live-044717.jpg`：Key Lento 招牌、三角梅、棕榈树、街景，窗口标题 `Americas | larp 0 fps 2374.9 ms/frame 9562 draws/frame`，游戏内 overlay `1 FPS | 1536.7 ms | VRAM 8.2/15G | RAM 22.1G`）。
- `1080p-r2`：`world-entry-2d-cutscene.jpg`（角色坐船 2D 过场，带 P 标，证明过场帧不计入 3D 世界）、`world-plus10.jpg`、`warm.jpg`、`measure-mid.jpg`（Key Lento、overlay `1 FPS | 950.2 ms | VRAM 8.2/15G`）、`measure-end.jpg`。
- `1080p-r3`：`measure-mid.jpg`、`measure-end.jpg`（同场景）。
- `720p-r1`：`title-ready.jpg`、`world-entry.jpg`、`world-plus10.jpg`、`warm.jpg`、`measure-mid.jpg`、`measure-end.jpg`（1280×720 画面，窗口标题确认分辨率生效）。
- 限制：**未能**到达室内床、雨湿地面、夜晚等后续场景；只能从初始街道（Key Lento）取证；过场/加载画面只有 r2/r6 各 1 张窗口截屏；截图是桌面级 JPEG（≤1600 宽，q82），overlay 数字与日志帧行存在采样时刻差（如 overlay 1 FPS 是瞬时值/窗口平滑值，日志为 0.4 fps 的统计行）。

## 9. 限制与建议

**限制**
1. 四局全程有用户侧第三方 GPU 计算进程（0.5 GiB，util 持续 100%），无法排除其对帧时间的放大；虽然 GPU 已 100% busy 且 720p 无收益，主因仍指向候选本身，但**定量结论需在空闲 GPU 复核**。
2. 0.4 fps 下 60 s 窗口只有 8 条统计行/24 个 present 帧，**1% low / P99 只是量级粗估**（无法做毫秒级分位）。
3. 每个 profile 只做了 1 次真正测量（1080p 有 r1 半冷 + r2/r3 热共 3 局，720p 仅 1 局），未做 3 次重复统计方差。
4. `1080p-r1` 被作业窗口外部结束、无 `rc`/关闭耗时，其帧数据来自 10 s 增量快照 + 日志；`r2–r4` 强杀结束（`rc=1`，非崩溃）。
5. `LMB_NOMESH_METRICS=1` recorder 只是 CPU 侧记录量，不是 GPU 实际 packet 执行计数；`ms on the GPU` 来自文档化的 `LARP_CARD_CLOCK=1` 采样，粒度 1 帧级。
6. 标题阶段 GPU 利用率未单独统计（采样为整局均值，r1 82.3% / r2 85.3% / r3 82.3% / r4 84.6%，含世界阶段）。
7. 画质只做了肉眼同场景比对（Key Lento 街景），未做像素/帧级 diff；未能到达后续场景。

**建议（给 LMB 开发侧）**
1. **世界帧的 GPU 侧瓶颈**：~9.2k draws/帧、每帧 ~1.6 s on the GPU、CPU preparing 仅 1.9 ms、720p 与 1080p 无差别 → 先量化每帧 NoMesh compute/raster packet 的 GPU 成本（可加 per-pass 计时或减少 draws 的实验开关做消融），验证 `10 万 packets/帧` 与 `~0.2 ms/draw` 的关系；仅降分辨率/降画质不会救。
2. 清掉剩余的 **342 条 `no input row left for emulated mesh corner`** 与 **1,258 条 `host pipeline refused 0x80070057`**（至今未动），每帧因此丢 22–50 draw 且无 host pipeline 的 draw 被直接丢弃。
3. 0.4 fps 下 `WM_CLOSE` 25 s 不退出：可加低帧率下的即时关闭/无响应保护，避免测试与用户只能强杀。
4. 若目标仍是“可玩”，需要 25–75 倍的帧时间改善（0.4 → 10–30 fps）；在达到 ~5 fps 之前，性能与画质对比意义有限。建议 Stage62 若只做增量优化，先看是否触及 draws/帧 或 GPU packet 成本，否则仍是 0.4 fps 量级。
5. owner 在 GPU 空闲时用同一包重跑一局 `720p-r1` 或 1080p，可确认第三方进程的占比。

## 10. 本目录内容与复现

```
workbuddy/results/lmb-v100-20261227-stage61/
  REPORT.md                 本文件
  STATUS.json               终态（status=complete，含指标、结论、限制）
  summary.json              结构化摘要（candidate/host/startup/runs/verdict/limitations）
  sha256.txt                全包文件 sha256
  artifact/                 BUILD.json、DEV-README.txt、SHA256SUMS.txt、SOURCE-LEDGER.json、DOWNLOAD.txt
  logs/1080p-r1|1080p-r2|1080p-r3|720p-r1/
      env.json              argv/cwd/extras/生效 env/launch_time/warmup/measure
      timeline.json         驱动阶段时间线（启动、标题、世界、截图标记、收尾）
      analysis.json         日志解析结果（counts/world_window/window_present_lines/window_vram_mb/window_recorder_stats/evidence/milestones/refusal_reasons）
      out.txt               摘要日志（含 resolution 生效行，已脱敏）
      run.log               驱动 log（已脱敏）
      larp.log.gz           完整游戏日志去 ANSI 脱敏（gzip）
      caption.csv.gz        桌面截屏采样索引（gzip）
      gpu.csv               nvidia-smi 采样（2 s，util/mem/power/temp）
      gpu-procs-redacted.txt 计算进程列表（脱敏）
      recorder-lines.txt    LMB NoMesh recorder interval 原始行摘录（r2/r3/720p）
      resolution-lines.txt  out.txt 的分辨率生效行
  evidence/                 key-lines.txt（四局关键行摘录）、run_lmb61.py.txt、analyze_lmb61.py.txt
  screenshots/1080p-r1|1080p-r2|1080p-r3|720p-r1/*.jpg
```

**复现命令（本机）**
```powershell
# 安装（仅一次）
Expand-Archive C:\v100-work-lmb\dl-stage61\artifact-17925643504.zip C:\v100-work-lmb\dl-stage61\x -Force
# 提取内层 lmb-legacy-dev-083de72f...zip 至 C:\v100-work-lmb\stage61\ ；cache junction：
cmd /c mklink /J C:\v100-work-lmb\stage61\cache C:\v100-caches\lmb61
# 单局（例：720p + recorder；1080p 去掉 --set-resolution）
python C:\v100-work-lmb\run_lmb61.py --tag s61-r6 --stage C:\v100-work-lmb\stage61 `
  --game "D:\...\GTA6.Xbox.v1.0.2.1-CYBERLEEK\...\game_scarlett_master.exe" `
  --set-resolution 1280x720 --extras "LARP_RESOLUTION=1280x720;LMB_NOMESH_METRICS=1" `
  --warmup 30 --measure 60 --enter-every 4 --close-timeout 25
# 分析
python C:\v100-work-lmb\analyze_lmb61.py C:\v100-work-lmb\stage61\runs\s61-r6 C:\v100-work-lmb\analysis\s61-r6-analysis.json
```
（`--game` 路径按本机实际；驱动自动复制 `test-1225/shared/data-master` 到本局 `data/`，清空并设置 BASE env。）

**结论一句话**：Stage61 在 V100 上已做到“每次 ~1.7–3 分钟稳定进世界、NoMesh link 拒绝 -98%、画面正常”，但世界内 0.4 fps（~2.3 s/帧、GPU 侧 ~1.6 s/帧、~9.2k draws/帧、100% GPU busy），720p 无效，**未达到可玩/可发布门槛，任务以负结果（性能未解决）如实提交**；需 owner 在空闲 GPU 复核第三方进程影响，并由开发侧解决每帧 draws/NoMesh 模拟成本与残留 1,258 条 pipeline 拒绝。
