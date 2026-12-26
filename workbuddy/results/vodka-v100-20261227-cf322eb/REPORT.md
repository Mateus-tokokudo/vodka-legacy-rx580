# Vodka 0.9.2 · V100 · `cf322eb` 候选三组对比（A 官方 0.9.2-a / B 候选默认 / C 候选 + Private BVH GPU builder 开关）

- 任务：`vodka-v100-20261227-cf322eb`（`workbuddy-queue` 任务 JSON，`kind=vodka_v100_benchmark`）
- 结果目录：`workbuddy/results/vodka-v100-20261227-cf322eb/`（本分支 `workbuddy-queue`）；同内容副本另见 `vodka-dev` 分支 `tests/reports/vodka-092-v100-1225-cf322eb-gpu-blas-research/`
- 候选包：GitHub Actions run `51982538238` / artifact `17926362824`，名称 `vodka-legacy-092-gpu-blas-research-cf322eb57516c486a2c936b9f2c07e37851c9021`（仓库 `cgz12345/vodka-legacy`，wrapper commit `cf322eb57516c486a2c936b9f2c07e37851c9021`，workflow `private-bvh-gpu-builder.yml`，run conclusion `failure`）
- 候选声明的源码树：`b8ba5ccac9bdf587f39275c3d8f83a27ab8b0dfa`（`candidate092.json` 读出并已核对，与实际解包 `BUILD-ID.txt` / exe 哈希一致）
- 构建 ID：候选 `e501bde2e8ef-20261226173832`；官方基线 `65a06186a950-20261225110622`
- 测试机：本机 NVIDIA Tesla V100（`LARP_ADAPTER=V100`），1920×1080，XeSS Balanced，帧生成关，borderless，zh-CN
- 测试时间：2026-12-27 02:56–03:48（本机） / 2026-12-26 18:56–19:48 UTC
- 判定：**三组均完整跑完、无闪退、无挂死、无 device removed、全部 `rc=0`；但 C 组证据门槛未通过（unproved，不是成功）**；性能 A≈B≈20 fps，C 掉到 15.4–15.6 fps

## 0. 一句话结论

| 问题 | 结果 |
|---|---|
| 候选包/源码树是否匹配任务要求？ | 是。`candidate092.json`：`source_tree=b8ba5ccac9bdf587f39275c3d8f83a27ab8b0dfa`、`source_commit=e501bde2e8efb89a0d6a965311f57c6cab4472cb`、`maintenance_stage=isolated-private-bvh-gpu-builder`、`candidate=true`、`production_ready=false`、147 个 post patch（末项 `maintenance-private-bvh-gpu-builder.patch`）；内层 zip sha256 与 `SHA256SUMS.txt` 一致 |
| 运行库是否按包内脚本安装？ | 是。三组各用 `scripts/get-runtimes.ps1 -Destination <play>` 安装 D3D12/DLSS/Streamline/MFG/FSR/XeSS/SDL3，均 `RC=0`；三组缓存互相独立（junction 到各自空目录） |
| A 官方 0.9.2-a 基线 | 世界内 60 s：**19.89 fps**，1% low 18.45，p50 50.0 / p99 53.44 / max 55.95 ms；≥50 ms 帧 736/1193（按严格 `>50 ms` 计 706），≥100 ms 0，≥200 ms 0 |
| B 候选 cf322eb 默认 | 世界内 60 s：**20.00 fps**，1% low 18.80，p50 50.0 / p99 52.61 / max 53.95 ms；≥50 ms 帧 538/1200（严格 `>50` 520），≥100 ms 0，≥200 ms 0；**`mesh mixed PREP_FAST actual dispatch reduction` 实际生效：约 5,071 次/帧派发（每帧省 ~18,160 次）** |
| C 候选 + GPU BVH 开关 | 世界内 60 s：**15.61 fps**，1% low 14.51，p50 64.24 / p99 68.41 / max 70.59 ms；≥50 ms 帧 936/936（100%），≥100 ms 0，≥200 ms 0。**比 A/B 慢约 22%，单帧约 +14 ms**；v0 短测 15.37 fps 一致 |
| C 是否拿到真实 GPU BLAS？ | **否**。`private BVH GPU-resident BLAS build landed` **0 条**（w0/r1/q1 三次均为 0） |
| C 是否拿到 TLAS scene landing？ | **部分**。`private BVH GPU-resident TLAS snapshot landed; no CPU readback` 2,890 条（r1 全程）+ `private BVH GPU-resident TLAS copy recorded` 3,276 条（r1 全程）；均带真实 frame/generation，说明 GPU-resident TLAS 快照与拷贝在跑，但它不是完整场景（`opaque geometry snapshot landed; partial scene only generation=3 triangles=2609 selected_triangles=2609` 1 条） |
| C 是否发生 query dispatch / 正命中？ | **否**。`SSGI GPU-resident TLAS join and partial BVH query dispatched` **0**、`native BVH SSGI query GPU readback` **0**、`known_opaque_hits=` **0**；`native BVH SSGI exact diffuse trace receipts … scene_ready=0` 全程为 0；`LARP_CARD_TIMES` 的卡计时显示 **compute queue 0.00 ms（0 kinds）**，即世界内根本没有 GPU compute 派发；另按任务要求补跑了一局 `LARP_TITLE_BVH_QUERY_STATS=1`（C-q1，不计性能），结论相同（同样 0 条 query readback / 0 正命中） |
| 为什么没落地？ | 日志证据：`private BVH GPU input receipt` 22 条（`UnprovedPiece`/`PlanRefused`/`NoExactCopy`/`Recorded` 计数梯度至 32），`private BVH input refused: unsupported or unproved source top=false/true count=1..32 gpu_requested=true` 10 条 —— 喂给 GPU builder 的源数据未被证明为“精确 GPU 拷贝”，因此 `register_resident_blas` 前置校验不过，BLAS 从未构建/落地，join 与 query 自然没有派发。世界入口只出现 `private BVH opaque geometry snapshot landed; partial scene only generation=5 triangles=3634 selected_triangles=3640` 一次（部分场景），SSGI 在每局只打印一次 `SSGI native BVH requested but no validated game scene snapshot yet; ordinary screen PSO, BVH requests skipped`，随后全部走屏幕空间路径 |
| 是否启用 DRED / 原生 BVH builder？ | 否，三组日志 `DRED/Dred`、`GPU_TIMING`、`native title BVH builder` 全为 0 条；BASE 与 C 的 `LARP_TITLE_BVH_SSGI=0`、`LARP_TITLE_BVH_BUILD_PROBE=0` 保持 |
| 是否有闪退/挂死？ | 无。全部测试共 10 局（A/B/C 计测 6 局 + 截图局 3 局 + C-q1 短局 1 局）全部 `rc=0` 正常关闭；`ERROR` 0、`panic` 0、`unhandled` 0、`DEVICE_REMOVED`/`device removed` 0、crash log 无新增、stall log 无新增 |
| 画面 | 三组同路线共 18 张桌面截图 + 10 张引擎内部 scene-plane 帧图/组，另有 A\|B\|C 并排对比图 9 张；见 `screenshots/`，覆盖门廊长椅、外墙窗台（ICE PACK 海报）、门、停车场/船/车、转身视角；**未到达室内床、雨湿地面**；“黑洞/黑地面”异常在任一组画面中都没有出现（详见 §5） |

## 1. 包核验、部署与隔离

| 项 | 值 |
|---|---|
| artifact | run `51982538238`，artifact `17926362824`，59,883,248 B，digest `sha256:67538cfcf4db81a823db10c3fb0f0ad6198438ee175eb9d632e10317061005ff` |
| `candidate092.json` | 33,503 B（见 `artifact/candidate-cf322eb/candidate092.json`）；`hardware_test_base=300cd2be…`、`hardware_test_wrapper=a04ff0f9…`、`base_source_tree=af3624dd…`、`upstream_commit=330ec304…`、`shader_cache_identity=source-only` |
| 内层 `vodka-win64.zip` | 59,986,136 B · sha256 `59b06fc5e8ba276f938967af14188c80167d4d452ad96b5c9f679d6c109c1b7d`（与 `SHA256SUMS.txt` 一致）；`shader-replace` 342 个文件（zip 清单 360 条） |
| 候选 `vodka.exe` | 40,257,536 B · sha256 `521b66852af9c36745f7690e84fd5f76cc670db868512a3b2879ff4eb893c247` |
| 候选 `vodka-launcher.exe` | 21,387,776 B · sha256 `387d849f…`（完整值见 `build-info.json`） |
| 官方 0.9.2-a | zip sha256 `5a38f4dae3e701000c687716b3de4021cbfe59ef7f9f655bb1a3d7700d619213`；`vodka.exe` 39,665,664 B · sha256 `d6f5f3dadb72b83b13fa7e206fb50b464778d4e1b8e0fd56737584a9aabda08c`；launcher 21,280,768 B · sha256 `9b5874d0…`；342 个 shader-replace 文件 |
| 运行库 | `scripts/get-runtimes.ps1` 三组均 `RC=0`；D3D12/dlss/streamline/mfg/fsr/xess/SDL3.dll 安装进各自 `play/`（日志 `logs/get-runtimes.log` 本地留存，未入包） |
| 目录与缓存隔离 | `C:/v100-work-gpubvh/grp-{a,b,c}/play`，每组的 `cache` 为 junction → 独立空目录 `C:/v100-caches/gpubvh-{a,b,c}`；每组 `runs/<tag>/data` 从 `test-1225/shared/data-master` 整份复制，互不共享；`LARP_HOME` 指向本次 run 目录；`LARP_CACHE_DIR` 按组隔离。A 组为官方 zip，B/C 为同一份候选解包（B、C 各自独立副本） |
| 启动方式 | `vodka.exe run --execute --console series-s --card-budget 14848 <game_scarlett_master.exe>`；每组完整 env 写入 `logs/<G>-<tag>/env.txt` |

## 2. 方法与偏差披露

**共同环境（BASE，原 NoMesh 启动配置原样保留）**：`LARP_RT=off; LARP_RT_MISS=1; LARP_ALLOW_NO_RT=1; LARP_AMBIENT_EXACT_DEPTH=0; LARP_AMBIENT_WORLD_VISIBILITY=0; LARP_AMBIENT_WORLD_DIFFUSE=0; LARP_AMBIENT_WORLD_CACHE=0; LARP_AMBIENT_SSGI_BITMASK=1; LARP_AMBIENT_SSGI_BVH_REQUESTS=0; LARP_AMBIENT_HISTORY=0; LARP_AMBIENT_ONCE=0; LARP_AMBIENT_STABLE=0; LARP_AMBIENT_TINTED_FILL=0; LARP_AMBIENT_REFLECTION_CONFIDENCE=1; LARP_EXPOSURE_WAIT=1; LARP_TITLE_BVH_SSGI=0; LARP_TITLE_BVH_QUERY_STATS=0; LARP_TITLE_BVH_BUILD_PROBE=0; LARP_TITLE_BVH_FULL_CAPTURE=0; LARP_TITLE_BVH_HEADER_PROBE=0; LARP_TITLE_BVH_RELAXED_SUBMIT=0; LARP_SOFTWARE_BVH_CAPTURE_STATS=0; LARP_RESOLUTION=1920x1080; LARP_UPSCALER=xess; LARP_UPSCALER_SCALE=balanced; LARP_FRAME_GENERATION=off; LARP_ADAPTER=V100; LARP_SKIP_SHADOW_MESH=0; LARP_PROMPTS=auto; LARP_DSP_REVERB=1; LARP_LANGUAGE=zh-CN; LARP_LAZY_PIPELINES=1; LARP_DISPLAY_MODE=borderless; LARP_LOG=info`，另加 `LARP_BENCH_CPU=1`（仅诊断列，与旧 V100 矩阵口径一致，不改渲染开关）。

- **A**：官方 0.9.2-a，BASE。
- **B**：候选 `e501bde2e8ef-…`，BASE（默认）。
- **C**：候选 + 任务指定 10 个变量：`LARP_RT=off; LARP_RT_MISS=1; LARP_PRIVATE_BVH_SSGI=1; LARP_PRIVATE_BVH_GPU_INPUT=1; LARP_PRIVATE_BVH_GPU_RESIDENT=1; LARP_PRIVATE_BVH_GPU_BLAS=1; LARP_TITLE_BVH_SSGI=0; LARP_TITLE_BVH_BUILD_PROBE=0; LARP_D3D12_DRED=0; LARP_CARD_TIMES=1`（其余与 BASE 相同；未开 DRED、未开原生 builder）。
- **C-q1**：C + `LARP_TITLE_BVH_QUERY_STATS=1`，短局（30 s 暖 + 15 s 测），**不计入性能**，只为尝试拿到 query 回读/正命中证据。
- **截图局（A/B/C-cap）**：BASE（+C 的 C_ENV 对 C 组）再追加 `LARP_CAPTURE=<dir>; LARP_CAPTURE_SCENE=1; LARP_CAPTURE_FRAMES=4`，仅作画面取证，不计性能。

**采样口径**：
- 每局新起游戏进程；标题画面出现（中位 `frame_us ≤ 20 ms`）后每 4 s 用真实按键注入 Enter（`focus_game` + `key(0x0D)`）；进入世界判定 = 世界内行数 >60 且 `frame_us` 中位 ≥28 ms 且 `local_used ≥ 2 GB`。
- 计测窗口 = 游戏自身 elapsed 计时 `[world_elapsed_us + warmup, +measure]`：正式 r1 为 45 s 暖 + 60 s 计测；w0 为 30+20 暖缓存局。窗口内每帧一行 `bench.csv`（`frame_us, hwnd, used`），指标由窗口内全部行直接统计：真实 FPS=1e6/平均 `frame_us`（并与 `present` 计数交叉核对：A 1193 次 present / 59.94 s = 19.9；B 1200/59.95 = 20.0；C 936/59.903 = 15.6）；1% low = 最慢 1% 帧的平均间隔的倒数；P50/P95/P99/Max 为帧间隔分位；50/100/200 ms 卡顿 = 窗口内帧间隔 ≥50 / ≥100 / ≥200 ms 的帧数（同时给出严格 `>50 ms` 计数以避 50.00 ms 边界歧义）。
- **每处都只有 1 局正式 60 s 计测**（任务 `min_runs=1, preferred_runs=3`；为控制本机时间与用户 GPU 并发只做了 1 局，另加 1 局短 w0 一致性检查）。建议后续补到 3 局。
- 达到窗口终点后用 `PostMessage(WM_CLOSE)` 正常关闭窗口，等待进程自行退出（全部 2.2–2.4 s 内退出，`rc=0`）。
- **偏差披露（重要）**：全部测试期间 `nvidia-smi --query-compute-apps` 始终列出用户的一个第三方 GPU 计算进程（非游戏、非 WorkBuddy；名称/路径已脱敏，全程 PID 稳定，显存占用 0.5–0.9 GiB；`nvidia-smi` 显示 GPU util 持续 100% 但无法把该 100% 归因于它）。按队列协议未触碰用户进程，也未因此停测；三组受同一背景负载影响，**公平性可能受影响，建议 owner 在 GPU 空闲时复核一轮**。原始 `gpu-procs.txt`（已脱敏）与 `gpu.csv` 入包。
- 截图局与 C-q1 前，曾见另一个用户 GPU 计算进程（已脱敏，非游戏）一度存在后自行退出；正式 A/B/C 六局期间不在。上述稳定存在的第三方进程在 A/B/C 六局、C-q1 与三局截图局期间均存在。

## 3. 性能结果（窗口内逐帧统计）

### 3.1 正式/预热局总表

| 局 | 构建 | 进入世界 | 窗口 | 帧数 | 真实 FPS | 1% low | P50 | P95 | P99 | Max | ≥50 ms | >50 ms | ≥100 ms | ≥200 ms | VRAM 中位/峰 (MiB) | 退出 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A-w0 | 65a06186a950 | 43.0 s | 20 s | 401 | 20.01 | 18.94 | 50.00 | 51.45 | 52.41 | 53.29 | 177 | 164 | 0 | 0 | 6432 / 6521 | rc=0 |
| **A-r1** | 65a06186a950 | 42.3 s | 59.94 s | 1193 | **19.89** | **18.45** | **50.00** | 52.34 | **53.44** | 55.95 | 736 (61.7%) | 706 (59.2%) | 0 | 0 | 6409 / 6489 | rc=0 |
| B-w0 | e501bde2e8ef | 98.2 s | 20 s | 405 | 20.26 | 19.09 | 49.34 | 50.99 | 51.96 | 52.77 | 58 | 58 | 0 | 0 | 6340 / 6341 | rc=0 |
| **B-r1** | e501bde2e8ef | 40.7 s | 59.95 s | 1200 | **20.00** | **18.80** | **50.00** | 51.57 | **52.61** | 53.95 | 538 (44.8%) | 520 (43.3%) | 0 | 0 | 6540 / 6588 | rc=0 |
| C-w0 | e501bde2e8ef+C | 97.1 s | 20 s | 307 | 15.37 | 13.53 | 65.01 | 67.38 | 68.72 | 82.61 | 307 | 307 | 0 | 0 | 6394 / 6422 | rc=0 |
| **C-r1** | e501bde2e8ef+C | 41.1 s | 59.90 s | 936 | **15.61** | **14.51** | **64.24** | 66.99 | **68.41** | 70.59 | 936 (100%) | 936 (100%) | 0 | 0 | 6634 / 6637 | rc=0 |
| C-q1（补充，不计性能） | e501bde2e8ef+C+QUERY_STATS | 39.9 s | 14.92 s | 242 | 16.15 | 14.85 | 61.77 | 64.53 | 66.45 | 68.00 | 242 | 242 | 0 | 0 | — | rc=0 |

- A 与 B 的帧间隔都钉在 20 fps 的 50 ms 节拍上（中位 50.00 ms，P99 ≈52–53 ms，无 ≥100 ms 卡顿帧），**候选默认（B）与官方基线（A）性能等同**（A 19.89 vs B 20.00，差 0.5%，低于单局噪声；B P99 52.61 略好于 A 53.44）。
- **C 组掉帧明显**：中位 64.24 ms（15.61 fps），相对 A/B 单帧多约 14 ms（**慢约 22%**），1% low 14.51；w0 短测 15.37 fps 复现同一水平；C-q1（去掉 CARD_TIMES 仅留 QUERY_STATS，但很短）16.15 fps 也在同一档。三局 C 都没有 ≥100 ms 的卡顿帧，即不是偶发卡顿，而是**稳定变慢**。
- 进入世界耗时不稳定（B-w0 98.2 s、C-w0 97.1 s vs 其余 40–43 s），发生在预热缓存/首次加载阶段，**与计测窗口无关**；全部 10 局能稳定进世界并正常退出，没有闪退/挂死。

### 3.2 GPU wait 与卡顿诊断

- `WARN … hitch: frame interval exceeded threshold`（窗口内，带 `gpu_wait_ms/thin_wait_ms/reflex_ms/prep_ms/present_ms/pso_wait_ms/frame_wait_ms`）：
  - A-r1：**1 条**（窗口起点 dt 539.7 ms，thin_wait 495.9、pso_wait 924.8、gpu_wait 0.0、prep 3.4）——进入世界后的一次性加载长帧；其余帧间隔未达 WARN 阈值。
  - B-r1：**0 条**。
  - C-r1：**351 条**（帧间隔普遍 66 ms 触发 WARN）——`gpu_wait_ms` 中位 0.0/最大 0.0，`thin_wait_ms` 中位 8.9，`reflex_wait_ms` 中位 54.7，`prep_ms` 中位 2.6，`present_ms` 中位 0.4，`frame_wait_ms` 0.0，`pso_wait_ms` 中位 0.0/最大 8.8。
- `bench.csv` CPU 诊断列（ms 每墙钟秒，窗口内均值 / 最大）：
  | 列 | A-r1 | B-r1 | C-r1 |
  |---|---|---|---|
  | submission_prepare_us | 2.47 / 4.23 | 2.34 / 3.69 | 2.57 / 3.93 |
  | present_call_us | 0.47 / 1.34 | 0.40 / 1.32 | 0.39 / 1.17 |
  | thin_wait_us | 8.10 / 15.20 | 7.31 / 9.72 | 8.57 / 11.74 |
  | reflex_wait_us | 38.46 / 40.67 | 39.01 / 40.75 | **53.39 / 57.19** |
  | pso_wait_us | 0.01 / 6.99 | 0.01 / 7.03 | 0.01 / 8.80 |
  | heapfeed_us | 0.18 / 0.96 | 0.20 / 1.17 | 0.32 / 1.05 |
  - GPU wait 直读（hitch `gpu_wait_ms`）三组都是 0；真正变长的是 `reflex_wait_us`（呈现端等卡/节拍）38.5 → 39.0 → **53.7 ms/s**，配合帧间隔 50→64 ms，指向**卡侧每帧工作量增加**，而非 CPU 提交变慢（submission_prepare 只从 2.34 到 2.57 ms/s）。
- `LARP_CARD_TIMES=1` 卡计时（仅 C 组有，窗口内 8 组 82–84 帧采样，取中段一条 82 帧样本）：
  - `the card's time by what ran … per frame over 82 frames: graphics queue 58.16 ms in 1203 kinds, compute queue 0.00 ms in 0 kinds`
  - 最重项（ms/帧，最长一次/持续 ms）：`mesh emulation compute 11.450`、`mesh emulation raster 6.363`、`between lists 4.166`、`between lists: a submission sent and not begun 2.054`、`draws: pixel 3f1c61d954b46f31 2.046`、`mesh emulation prepare 2.026`；
  - `the time submissions stood sent and not begun`：排在前面的 wait 多为 copy queue（`behind a wait for the copy queue 1.755 ms in 4.0 stretches`），无 wait 情况 0.305 ms；`the title's frame in the layer`：`ExecuteCommandLists 12.64 ms (8.0 calls, 6.10 max)`；`the title's own Sleep calls` 总 244.66 ms/帧级别记录中 `Sleep(16)` 62.1 ms、`Sleep(1000)` 61.0 ms 等。
  - **关键负证据：`compute queue 0.00 ms in 0 kinds`** —— 世界内一帧都没有 GPU compute 派发，说明 GPU BLAS 构建 / TLAS join / SSGI query 计算着色器一次都没被提交（与 §4 证据门槛互相印证）；C 组多出来的卡时间集中在小规模拷贝/上传（每帧 TLAS copy / fed-heap copy）与 mesh emulation，而不是 BVH 计算。16 条 `the card's time by what ran` 全进程样本均如此。

### 3.3 Mesh preparation 与合并派发（窗口内 `mesh_emu/frame` 与 `mesh … PREP_FAST actual dispatch reduction` 日志）

| 组 | `mesh_emu/frame` 中位（direct / indirect / direct_groups / flushes / hwm_seen） | prep_root_elided | extra_root_elided | fast_direct/fast_indirect/prep_skipped | mixed PREP_FAST 实际派发/帧 | 合并省下/帧 | grouped |
|---|---|---|---|---|---|---|---|
| A-r1（官方） | 5581 / 23531 / 30589 / 1297.5 / 383.5 | 16581.5 | 39234.5 | 0 / 0 / 0 | 无此日志（0 条） | — | 0 条 |
| A-w0 | 5180.5 / 22705.5 / 29919 / 1289.5 / 368 | 16176 | 37922.5 | 0 / 0 / 0 | 无此日志 | — | 0 |
| **B-r1** | 5494 / 23700 / 31605 / 1309.5 / 404 | 0 | 39557.5 | 0 / 0 / 0 | **5070.6**（max 5135） | **18159.6** | 0 |
| B-w0 | 5538 / 23580 / 31760.5 / 1411 / 364.5 | 0 | 39224 | 0 / 0 / 0 | 5092.4 | 18017.1 | 0 |
| **C-r1** | 5388.5 / 23504.5 / 30375 / 1251 / 389 | 0 | 38857 | 0 / 0 / 0 | **5013.4**（max 5208） | **18019.4** | 0 |
| C-w0 | 5501.5 / 23406 / 31840 / 1351.5 / 357 | 0 | 38986.5 | 0 / 0 / 0 | 5037.5 | 17899.9 | 0 |

- 口径说明：`mesh_emu/frame` 是每 ~5 s 一条的 INFO 聚合行，窗口内 12 条取中位；`actual dispatch reduction` 行同为 ~5 s 一条（B/C 全进程 21 条、窗口内 12 条），`dispatches_per_frame` 是**实际提交的合并派发数**，`saved_dispatches_per_frame` 是相对未合并路径省下的派发数。总计：B 每帧约 5.1k 实际 / 18.2k 省下；C 约 5.0k / 18.0k；官方 A 无该路径也没有该日志（其 `prep_root_elided≈16.6k`、`flushes≈1298` 是另一套旧计数，不能与 B/C 直接相加比较）。
- B 组启动日志有 `mesh emulation runtime buffers ready …`，并出现 `mesh mixed PREP_FAST pipeline unavailable` **0 条**（管线可用）；C 与 B 同。`grouped PREP_FAST` 全程 0 条（该场景走的是 mixed 路径，不是 grouped）。
- 结论：**B 的 mesh 合并 prep 是真实生效的（实际派发 ≈5.07k/帧，省 ≈18.16k/帧），但在这个 20 fps 的 V100 场景下没有换来高于 A 的帧率（两者都在 50 ms 节拍上，瓶颈在卡侧）**；C 同样生效（≈5.01k/18.02k）。

## 4. C 组证据门槛逐项核对（“必须有真实 GPU BLAS、TLAS scene landing、query dispatch 与正命中证据”）

| 门槛 | 要求 | C 实测（w0 / r1 / q1） | 判定 |
|---|---|---|---|
| 真实 GPU BLAS | `private BVH GPU-resident BLAS build landed`（含 generation、selected_triangles） | **0 / 0 / 0** | ❌ 未通过 |
| TLAS scene landing | `private BVH GPU-resident TLAS snapshot landed; no CPU readback` + `private BVH GPU-resident TLAS copy recorded` | r1：**2,890 条 snapshot / 3,276 条 copy**（frame 1235–2954，generation 254–3323，count 654–1761；w0：1,158 / 1,535；q1：1,028 / 1,466）；但 `private BVH opaque geometry snapshot landed; partial scene only` 仅 w0 1 条（gen=5, 3634/3640 tri）、r1 1 条（gen=3, 2609/2609 tri）、q1 无 | ⚠️ 仅“GPU-resident TLAS 快照与拷贝”落地，**非完整场景**，不构成 TLAS scene 证明 |
| query dispatch | `SSGI GPU-resident TLAS join and partial BVH query dispatched; scene hit/coverage not proved` | **0 / 0 / 0** | ❌ 未通过 |
| 正命中 | `native BVH SSGI query GPU readback`（`known_opaque_hits=`、`probes`）或任何 `known_opaque_hits>0` | **0 / 0 / 0**；`known_opaque_hits=` 0 条 | ❌ 未通过 |
| 场景验证回执 | `native BVH SSGI exact diffuse trace receipts missing_or_conflicting_trace=… bound_without_proved_scene=… scene_ready=…` | r1 13 条、w0 6 条、q1 2 条，**`scene_ready` 全部为 0**（如 r1 首次 `… missing_or_conflicting_trace=14 bound_without_proved_scene=106 scene_ready=0`；末尾 `… scene_ready=0`），`scene_ready=1` 0 条 | ❌ 场景始终未 ready |
| SSGI 回退路径 | `SSGI native BVH requested but no validated game scene snapshot yet; ordinary screen PSO, BVH requests skipped` | 三局各 1 条（世界入口）；`ambient SSGI: sparse BVH request planner; traversal requires verified native scene native_query_requested=true` 三局各 1 条 | 说明 SSGI 实际运行在屏幕空间 PSO，BVH 请求被跳过 |
| 输入拒绝 | `private BVH input refused: unsupported or unproved source`、`private BVH GPU input receipt e=…` | r1：input refused 10 条（top=false ×8、top=true ×2，count 1..32，`gpu_requested=true`）；receipt 22 条（`UnprovedPiece` 阶梯至 32、`PlanRefused` 阶梯至 16、`NoExactCopy` 至 3）；w0：refused 10 / receipt 24；q1：refused 9 / receipt 22 | 解释了 BLAS 未落地的直接原因（源数据未被证明为精确 GPU 拷贝/计划被拒） |
| 卡侧 compute 实际派发 | `LARP_CARD_TIMES` `the card's time by what ran` | 全部样本 `compute queue 0.00 ms in 0 kinds` | 独立佐证：世界内没有任何 GPU compute（BVH builder/join/query）提交 |
| 原生 builder / DRED | 不得启用 | `native title BVH builder` 0、`DRED/Dred` 0、`GPU_TIMING` 0、`native BVH pipeline lookup` 0 | ✅ 符合要求 |

**综合判定：C 组“真实 GPU BLAS + query dispatch + 正命中”证据门槛未通过 → 按任务规则记为 `unproved`（negative result），不得写成成功。** 实际发生的是：候选里 `LARP_PRIVATE_BVH_GPU_*` 开关确实把 GPU-resident TLAS 快照/拷贝与 GPU 输入回执路径激活了，但输入的几何/索引源被 `UnprovedPiece / PlanRefused / NoExactCopy` 拒绝，`register_resident_blas` 前置条件（需要 `opaque_triangles` 且源被证明为精确 GPU 拷贝）无法满足 → `BLAS build landed` 从未发生 → join/query 的 `resident_scene_packet` 无有效 BLAS 表可发 → SSGI 停在 screen-only PSO，`scene_ready=0`。这同时解释了为什么 C 比 A/B 慢：新增的 GPU-resident TLAS 快照/拷贝每条路径都在做（每帧约 2 条 snapshot / 2 条 copy 日志量级），却没有产出任何 BVH 加速/可用查询，只增加了卡侧拷贝与 CPU/日志开销。

补充短局 **C-q1**（C + `LARP_TITLE_BVH_QUERY_STATS=1`，30+15 s，不计性能）：同样 **0 条** `query GPU readback`/`known_opaque_hits=`/`join dispatched`/`BLAS build landed`；`scene_ready=0`（2 条回执）；`SSGI native BVH requested but no validated game scene snapshot yet` 1 条；`diffuse trace receipts` 6 条中 `bound_without_proved_scene` 从 109 到 31，`scene_ready` 始终 0。即补跑 QUERY_STATS 也无法制造出正命中证据（没有 query 被派发）。

## 5. 画面取证（`screenshots/`）

- 方式：对 A/B/C 三组各起一局（各自独立缓存/存档副本），进入世界后同一脚本路线：`base`（长椅门廊）→ `up`（抬头看檐口/外墙，0.25 s）→ `down`（低头起身，0.30 s）→ `turn1..turn4`（鼠标右转 4 步，每步 1800 计数，覆盖约一整圈）→ `w1`（前进 1.6 s）→ `w2`（再前进 5 s，靠到 ICE PACK 窗台/周转箱）→ `back`（转身 3600 计数回看停车场）。每步用 `LARP_CAPTURE` 触发引擎内部 scene-plane 帧（4 连拍，取首帧，960×540），同时用 PIL 抓游戏窗口桌面图（1707×960，压到 1280 宽）。
- 产物：`screenshots/<A|B|C>/scene/<stage>.jpg`（10 张/组，引擎直接输出）、`screenshots/<A|B|C>/desktop/<stage>-N.jpg`（18 张/组）、`screenshots/compare/<stage>.jpg`（A|B|C 并排 9 张，优先看这个）。
- 对用户指定视觉目标的实际覆盖：
  - **窗台 / 窗**：`w2`、`w1`、部分 `turn3/turn4` 覆盖外墙窗台与 ICE PACK 海报窗（阳光直射、亮窗格、窗框阴影）；三组都有。
  - **转视角亮斑**：`turn1..turn4` 覆盖转视角看停车场、路灯杆、树影、天空过曝区；三组逐张对比未见新的异常亮斑/闪烁斑块。
  - **门廊长椅 / 外墙**：`base`/`up`/`down` 覆盖（第一张 `base-1` 即人物坐在长椅上，左上是木墙/窗、右侧车道与车）。
  - **床**：**未覆盖**——这条脚本路线（此存档出生点在门廊长椅）没有进入室内床铺视角，也没有镜头能到达的床；本包不声称有床画面。
  - **湿地**：**未覆盖**——场景是晴天干燥停车场/门廊，路线内没有积水/湿地反光面。
  - **“黑地面”/黑洞异常**：三组所有 scene/desktop 画面里均未观察到黑色地面空洞或黑洞伪影；C 组与 A/B 画面亮度、阴影、天空、水面/车身反光在目测下同类（细节评定请以 `compare/` 并排图为准）。
- 其它观察（供判断）：C 组截图局中有一名红发 NPC（白上衣）从左侧走过进入 `w2` 画面，属游戏内路人随机出现，不是渲染伪影；B 组 `w2` 的周转箱偏紫蓝、A 组同位置偏暗蓝——两组亮度/材质观感略有差异，但因路线帧时机并非逐帧对齐（鼠标计时有抖动），不能据此断定是版本差异，需逐帧对齐复核。桌面 JPG 与引擎 scene 帧是同一时刻的两路取样（scene 帧先触发、桌面图在其后 0.6–3 s 内抓取），两者不必逐像素一致。

## 6. 限制与风险

1. **GPU 并发噪声**：全程存在用户第三方 GPU 计算进程（已脱敏；稳定存在、显存 0.5–0.9 GiB、util 100% 无法归因）。三组同受影响，但不能排除对 1% low/P99 的 1–2 ms 级影响；**建议 owner 在 GPU 空闲时复核一轮（尤其 A/B 的 0.5% 差距在噪声量级内）**。
2. **C 的性能数字包含 `LARP_CARD_TIMES=1` 开销**（任务要求该开关）；日志侧每帧多 1–2 行 INFO、CPU `submission_prepare` 仅 +0.2 ms/s，卡时间多约 14 ms/帧主要来自 C 开关激活的 GPU-resident TLAS 快照/拷贝路径本身（compute 0.00 ms，说明不是 BVH 计算）。w0（15.37）与 r1（15.61）一致，排除了偶然性；q1 去掉 CARD_TIMES 但仍 16.15 fps（样本短），说明掉帧不是 CARD_TIMES 所致。
3. **单局 60 s**：每组仅 1 局正式计测（另有 1 局 20 s 预热一致性局）；未做 3 局重复，置信区间未评估。
4. **q1 局不是性能局**：仅用于补充 query 证据，时长 15 s，不参与任何性能对比。
5. **C 证据门槛未过**是结论而非失败：任务规则明确“没有真实正命中证据就写未证明，不写成成功”；本次按规则记 `unproved`。三组游戏进程均健康（无闪退/挂死/device removed/ADD 错误）。
6. **画面未覆盖床与湿地**（见 §5）；转视角取景三组时间点略有抖动，不构成逐帧精确对齐的对照。

## 7. 文件清单与复现

```
workbuddy/results/vodka-v100-20261227-cf322eb/
├─ STATUS.json            # 终态 complete + 结论/证据门槛 unproved + 时间戳
├─ REPORT.md              # 本报告
├─ summary.json           # 机器可读：各局指标/证据计数/结论/限制
├─ build-info.json        # 候选与基线包哈希、BUILD-ID、exe/launcher/sha
├─ sha256.txt             # 包内文件校验和
├─ artifact/              # candidate092.json、SHA256SUMS、BUILD-ID、SOURCE-LEDGER
├─ evidence/              # key-lines.txt（各局证据串计数+首末示例）、脚本副本
├─ logs/                  # A/B/C 各局 env/timeline/analysis/run.log、脱敏 larp.log(.gz)、bench.cpu.csv.gz、gpu.csv、gpu-procs-redacted.txt；cap 局日志
└─ screenshots/           # A/B/C scene+desktop 图、compare 并排图、README
```

- 本地工作目录（不随仓库上传）：`C:/v100-work-gpubvh/`，包含 `deploy3.py`（解包/校验/独立缓存 junction）、`run3.py`（单局运行器：注入 Enter、世界/窗口判定、定时关闭、采样）、`analyze3.py`（窗口解析）、`cap3.py`（同路线截图）、`mkresults.py`（本包脱敏打包）、`grp-{a,b,c}/`（play 安装、runs、logs）。
- 复现命令（本机）：
  - `python C:/v100-work-gpubvh/run3.py --group A|B|C --tag r1 --warmup 45 --measure 60 --focus`
  - `python C:/v100-work-gpubvh/analyze3.py C:/v100-work-gpubvh/grp-<a|b|c>/runs/r1 --out <...>/r1-analysis.json`
  - `python C:/v100-work-gpubvh/cap3.py --group A|B|C --tag cap`
  - C-q1：`run3.py --group C --tag q1 --warmup 30 --measure 15 --focus --extras "LARP_TITLE_BVH_QUERY_STATS=1"`
- 结果同时提交在 `workbuddy-queue` 的 `workbuddy/results/vodka-v100-20261227-cf322eb/`（任务 `report_path` 指向 REPORT.md）与 `vodka-dev` 的 `tests/reports/vodka-092-v100-1225-cf322eb-gpu-blas-research/`（按 owner “报告和日志上传 vodka-dev”的要求；未改主分支、未打 tag/release、未发布）。

## 8. 结论与建议（给 owner）

1. **候选 cf322eb 默认（B）**：世界内性能与官方 0.9.2-a 持平（20.00 vs 19.89 fps；P99 52.61 vs 53.44 ms；无 ≥100 ms 卡顿），`mesh mixed PREP_FAST` 合并派发真实生效（≈5.07k 实际 / ≈18.16k 省下每帧）；进入世界耗时与官方相近（40.7 s vs 42.3 s，预热局有一次 98 s 的偶发）。没有闪退/挂死/错误。**默认档可用，但 V100 帧率没有提升（仍 20 fps 节拍）。**
2. **C 组 GPU BVH 开关**：**不可用/未证明**——GPU BLAS 从未落地（0）、无 query 派发（0）、无正命中（0）、`scene_ready=0`，GPU 输入被 `UnprovedPiece/PlanRefused/NoExactCopy` 拒绝；同时性能从 20.0 掉到 15.6 fps（-22%，+14 ms/帧）。卡计时 compute queue 0.00 ms 说明世界内根本没有 BVH compute 在跑，额外的卡时间花在 GPU-resident TLAS 拷贝/快照上。
3. **建议维护者看的方向**：在 NoMesh（`LARP_RT=off; LARP_RT_MISS=1`）配置下，GPU builder 的 `BuildInput::Gpu` 源需要“精确 GPU 拷贝/被证明的 piece”，日志显示输入在第一关就被拒（`UnprovedPiece/NoExactCopy/PlanRefused`）；以及 `resident_scene_packet`/join 依赖已落地 BLAS 表，因此在 BLAS 不落地时整条 GPU-resident 路径只会增加拷贝成本而无收益。另请确认 `opaque geometry snapshot` 为何只拿到 partial scene（2.6k–3.6k tri）。
4. **复核建议**：在 GPU 空闲（无第三方计算进程）时补 3 局 60 s 重复（A/B/C 各 3 局），并用本文档 `run3.py`/`analyze3.py` 重跑即可；若需床/湿地画面，需要另一条能进室内/雨天的存档路线，本包不含。
