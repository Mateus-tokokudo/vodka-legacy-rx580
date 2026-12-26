# Vodka 候选 `e4cf4fa`（live-input Private GPU BVH）· V100 基准：C 组 1920×1080 + 诊断短局

- 任务：`vodka-v100-20261227-e4cf4fa`（`workbuddy-queue` 任务 JSON，`kind=vodka_v100_benchmark`，`schema=1`，owner 提交，commit `e667f26`）
- 结果目录：`workbuddy/results/vodka-v100-20261227-e4cf4fa/`（分支 `workbuddy-queue`；同一份报告/脱敏日志另推 `vodka-dev` 分支 `tests/reports/vodka-092-v100-1225-e4cf4fa/`）
- 候选包：`vodka-dev`，wrapper `e4cf4faa2781cb2168f7293c3413892a349ac51a`，源码树 `9f213af65af9e90b7b4e22a9a4bdb2433ffeb2a6`（源码提交 `54300479dd1b24792f87e7b726b0a0b04f1f1c47`，上游 `330ec304…`，`maintenance_stage=isolated-private-bvh-live-input`，`production_ready=false`）；GitHub Actions run `52004576400` / artifact `17935152901`，artifact 归档 sha256 `5078f3e8439dea2d0ffc67383a94c49c75e09901228e330a4106efd881cffefb`（=任务 `artifact_sha256`）
- 测试机：本机（WorkBuddy local V100 tester，owner 授权），NVIDIA Tesla V100-SXM2-16GB（`LARP_ADAPTER=V100`，无原生 mesh shader），1920×1080 窗口 borderless（窗口 1707×960），XeSS Balanced，帧生成 off，zh-CN
- 测试时间：2026-12-26 21:46–21:59 UTC（本机 12-27 05:46–05:59）；3 局：`w0`（暖缓存/一致性短局 30+20 s）、`r1`（正式计测 45+60 s）、`q1`（`LARP_TITLE_BVH_QUERY_STATS=1` 诊断短局 30+15 s，不计性能）
- 判定：**C 组 `e4cf4fa` 三局全部稳定进入 3D 世界并正常退出（`rc=0`，0 ERROR / 0 panic / 0 device removed / 0 DRED / 0 GPU_TIMING）。性能恢复到基线水平：正式 `r1` 60 s 窗口 native FPS 20.09（1% low 19.02，P99 52.01 ms），与旧基线 A 19.89 / B 20.00 持平，比旧 C（cf322eb，15.61 fps）快约 29%。但证据门槛仍未通过（unproved）：真实 GPU BLAS 落地 0 条、TLAS join/query 派发 0 条、GPU readback 0 条、正命中 0 个、`scene_ready` 恒为 0；GPU 输入仍被 `UnprovedPiece / PlanRefused` 拒绝（每局 19–21 条 receipt、13–17 条 input refused，逐级 1…4096）。按任务规则记为未证明，不能写成成功；不建议发布。**

## 0. 一句话结论

| 问题 | 结果 |
|---|---|
| 候选包是否与任务要求一致？ | 是。artifact 归档 sha256 `5078f3e8…` 与任务一致；解包内层 `vodka-win64.zip` sha256 `634348c0e2139be25fb6877929fae952004034afefe4ee46dca038441767155b` 与包内 `SHA256SUMS.txt` 一致；`candidate092.json` 的 `source_tree=9f213af6…` 与任务一致、`maintenance_stage=isolated-private-bvh-live-input`；`BUILD-ID=54300479dd1b-20261226204403`（与 source_commit 前缀一致） |
| 独立安装 / 隔离 / 缓存 / 存档？ | 是。新独立目录 `C:/v100-work-gpubvh/grp-e/play`（未覆盖 Vodka 旧组或 LMB 目录）；新独立缓存 junction `grp-e/cache → C:/v100-caches/gpubvh-e`（从空开始，`w0` 冷缓存预热、`r1`/`q1` 暖缓存）；每局独立存档副本 `runs/<tag>/data`（自 `test-1225/shared/data-master` 复制）；运行时用包内 `scripts/get-runtimes.ps1` 下载校验（D3D12 Agility 1.620.2、DLSS 310.9.16、Streamline 2.14.16、MFG 1.7.3、FSR 2.4.0、XeSS 3.0.2、SDL3 3.4.20） |
| 实际输出分辨率/开关？ | `LARP_RESOLUTION=1920x1080`、`LARP_UPSCALER=xess`+`balanced`、`LARP_FRAME_GENERATION=off`、`LARP_DISPLAY_MODE=borderless`、borderless 窗口 1707×960；C 组 env 与任务 `C_env` 逐项一致（含 `LARP_RT=off`、`LARP_RT_MISS=1`、`LARP_PRIVATE_BVH_SSGI/GPU_INPUT/GPU_RESIDENT/GPU_BLAS=1`、`LARP_TITLE_BVH_SSGI=0`、`LARP_TITLE_BVH_BUILD_PROBE=0`、`LARP_D3D12_DRED=0`、`LARP_CARD_TIMES=0`、`LARP_PRIVATE_BVH_GPU_LOCALITY=1`）；逐局完整 env 见 `logs/E-<tag>/env.txt` |
| 实际性能（正式 60 s） | **20.09 fps**（`r1`，1205 帧 / 59.93 s；与 present 计数交叉核对 20.09）；1% low **19.02**；中位 49.77 ms，P95 51.11 ms，**P99 52.01 ms**，max 53.78 ms；≥50 ms 帧 **400/1205（33.2%；严格 >50 ms 389）**，≥100 ms **0**，≥200 ms **0**。VRAM local 中位 6675.1 MB / 峰值 6715.5 MB |
| 与已有基线对比 | 旧基线（`cf322eb` 报告）：A=19.89、B=20.00、C=15.61 fps。本次 E-r1 **20.09 fps** ≈ A/B 水平，比旧 C **+28.7%**（单帧 64.24→49.77 ms，-22.5%）。**归因需谨慎**：任务 C_env 把 `LARP_CARD_TIMES` 从旧 C 的 1 改为 0，并新增 `LARP_PRIVATE_BVH_GPU_LOCALITY=1`，且 `r1` 中 per-frame TLAS snapshot/copy 日志为 0 条（旧 C-r1 为 2,890/3,276 条）——性能恢复与这些变化一致，但不能单独归因于某开关；`q1`（`QUERY_STATS=1`，出现 15 次 snapshot/copy）仍 20.19 fps（短局，不计性能）。并发第三方 GPU 计算负载与旧基线相同（脱敏，未触碰） |
| mesh prepare / packet dispatch | `r1` 窗口（11 条 `mesh_emu/frame` 记录）：`direct` 中位 5373、`indirect` 中位 23651、`fast_direct`/`fast_indirect`/`prep_skipped`/`prep_root_elided` 均 0；`direct_groups` 中位 30789、`flushes` 1273、`direct_Mverts` 11.82、`hwm_seen` 368、`extra_root_elided` 39061；`mixed PREP_FAST actual dispatch reduction` **5058.048 / 帧**（mean 5105.518，max 5282.95），`saved_dispatches_per_frame` **18121.143**（mean 18298.639）；`grouped PREP_FAST` 0 条（沿用既有 NoMesh 配置，未改） |
| GPU wait / CPU 开销（`bench.cpu.csv` 列，ms/s） | `submission_prepare` 中位 2.23、`submission_pre_prepare` 0.27、`present_call` 0.39、`thin_wait` 7.99、`reflex_wait` 38.72、`heapfeed` 0.06、`pacer_wait` 0.00、`submission_wait` 0.00、`framegen_call` 0.00、`pso_wait` 0.00；`LARP_CARD_TIMES=0` → 本局无 `the card's time by what ran` 卡计时行（0 条） |
| 真实 GPU BLAS 是否落地？ | **否**。`private BVH GPU-resident BLAS build landed`：w0 **0**、r1 **0**、q1 **0** |
| GPU-resident TLAS / join / query？ | 部分且未达门槛：`GPU-resident TLAS snapshot landed` w0 0 / r1 0 / **q1 15**（frame 1492 generation 407 起，`no CPU readback total=1..15`）；`TLAS copy recorded` w0 2 / r1 0 / q1 15；`GPU-resident TLAS join and partial BVH query dispatched` **0 / 0 / 0**；`native BVH SSGI query GPU readback` **0 / 0 / 0**；`known_opaque_hits=` **0 / 0 / 0**；`scene_ready` 出现 8 / 17 / 7 条但**恒为 0**；`SSGI native BVH requested but no validated game scene snapshot yet` WARN 每局 1 条（之后走 ordinary screen PSO） |
| 为什么没落地？ | 与旧 C 同源：`GPU input receipt` **20 / 21 / 19** 条，其中 `UnprovedPiece` 11 / 11 / 10、`PlanRefused` 9 / 10 / 9；`private BVH input refused: unsupported or unproved source` **16 / 17 / 13** 条（top=true 10/10/7，top=false 6/7/6；count 梯度 1…4096，`gpu_requested=true`）；`private BVH exact piece source rejected reason="OutsideUsedSpan"` **11 / 11 / 10** 条；`exact capture selection receipt` 总计 **151 / 157 / 149** 条（GeometryRefused 19/20/18、GeometrySelected 24/24/23、DestinationRegistered 31/34/32、AttemptBudget 37/38/36、InspectionBudget 28/29/29、DestinationRefused 12/12/11）—— 即“live input”路径仍在证明/计划/目的校验阶段被拒，喂给 GPU builder 的源几何未被证明为精确输入，BLAS 从未构建落地。`opaque geometry snapshot landed; partial scene only`：w0 1 条（generation=6 triangles=2609 selected=2609）、q1 1 条（generation=284 triangles=454 selected=454）、r1 0 条 |
| 错误 / 崩溃 | w0/r1/q1 均 0 ERROR、0 panicked、0 device removed / TDR、0 DRED、0 GPU_TIMING；w0 有 1 条 `WARN larp_gpu::stall::freeze: freeze: frame 21379 took 2507 ms`（入世界/首次 TLAS copy 附近的一次性长帧，各等待约 101 ms；r1/q1 均为 0 条，局随后正常继续并退出，非挂死/崩溃，见 §2、§6）；w0 在标题的“选择账户 F PLAYER 1”提示处停了约 6.5 分钟直到测试端聚焦窗口并发送按键才继续（**输入/焦点问题，不是候选挂死**，见 §2 偏差）；r1/q1 用 `--focus` 后 +37 s 进入世界；三局均 `rc=0` 正常 WM_CLOSE 退出（close 2.2–2.3 s） |
| 画面取证 | `r1` 世界内两张窗口截图（`screenshots/`）：门廊长椅人物 + 木屋立面/门牌（porch bench 基础场景，与旧基线同场景）；未走移动路线，`visual_targets`（bed glow / 窗台亮斑 / 转弯建筑亮度 / 湿反射 / 黑地面）未覆盖，见 §5 限制 |
| 结论 | **性能回到 A/B 基线（20.09 fps）但仍无任何真实 BVH 证据（BLAS 0、join 0、readback 0、正命中 0、scene_ready=0）→ 按规则判 `unproved`（阴性结果，不是成功）。不建议发布。** |

## 1. 包核验、部署与隔离

| 项 | 值 |
|---|---|
| artifact | run `52004576400`（仓库 `cgz12345/vodka-legacy`），artifact `17935152901`；下载归档 `dl/e4cf4fa/artifact-17935152901.zip`（本地留存，不入包），sha256 `5078f3e8439dea2d0ffc67383a94c49c75e09901228e330a4106efd881cffefb`（=任务 `artifact_sha256`） |
| 内层包 | `vodka-candidate/dist/vodka-win64.zip` sha256 `634348c0e2139be25fb6877929fae952004034afefe4ee46dca038441767155b`（与 `SHA256SUMS.txt` 一致）；解包至 `C:/v100-work-gpubvh/grp-e/play/` |
| 二进制哈希 | `vodka.exe` 40,274,432 B sha256 `2f3e8687f3858a832353e057bc89c452689745f17bdb051fb0f20f5a7a45a2d6`；`vodka-launcher.exe` 21,387,776 B sha256 `49aea6bd2cd4dd3183e684b242a1dab642bc18b01d80052e46bdd0142f8dc694`；`BUILD-ID.txt` = `54300479dd1b-20261226204403`；`shader-replace/` 187 个文件 |
| 候选元数据 | `artifact/candidate092.json`：`source_tree=9f213af65af9e90b7b4e22a9a4bdb2433ffeb2a6`、`source_commit=54300479dd1b24792f87e7b726b0a0b04f1f1c47`、`upstream_commit=330ec3044bb28214297d22537148ecd81efd78fd`、`maintenance_stage=isolated-private-bvh-live-input`、`production_ready=false`、`candidate=true`、`compact_experiment=false`、`shader_cache_identity=source-only` |
| 运行时 | 包内 `scripts/get-runtimes.ps1`（日志 `logs/get-runtimes.log`）：D3D12 Agility SDK 1.620.2、DLSS 310.9.16、Streamline 2.14.16、MFG-Unlocker 1.7.3、FSR 2.4.0、XeSS 3.0.2、SDL3 3.4.20 全部 “Verified runtime files” |
| 隔离 | 安装 `C:/v100-work-gpubvh/grp-e/`；缓存 junction `grp-e/cache → C:/v100-caches/gpubvh-e`（新空目录，未复用 grp-c 缓存）；每局 `runs/<tag>/data/7952987A` 独立存档副本；未触碰 grp-a/grp-b/grp-c、LMB 目录或 Vodka 旧目录；未提交 EXE/DLL/着色器包/缓存/完整存档 |
| 启动方式 | `vodka.exe run --execute --console series-s --card-budget 14848 <GAME_EXE>`（与原基线一致）；env 见 `logs/E-<tag>/env.txt` |
| 文件入包策略 | 仅文本/脱敏日志/截断窗口 csv/截图/元数据；无二进制包/缓存/完整存档 |

## 2. 方法与偏差披露

**BASE_ENV（与原 A/B/C 比较相同的 NoMesh V100 基准，逐局写入 `logs/E-<tag>/env.txt`）**：
`LARP_RT=off; LARP_RT_MISS=1; LARP_ALLOW_NO_RT=1; LARP_AMBIENT_EXACT_DEPTH=0; LARP_AMBIENT_WORLD_VISIBILITY=0; LARP_AMBIENT_WORLD_DIFFUSE=0; LARP_AMBIENT_WORLD_CACHE=0; LARP_AMBIENT_SSGI_BITMASK=1; LARP_AMBIENT_SSGI_BVH_REQUESTS=0; LARP_AMBIENT_HISTORY=0; LARP_AMBIENT_ONCE=0; LARP_AMBIENT_STABLE=0; LARP_AMBIENT_TINTED_FILL=0; LARP_AMBIENT_REFLECTION_CONFIDENCE=1; LARP_EXPOSURE_WAIT=1; LARP_TITLE_BVH_SSGI=0; LARP_TITLE_BVH_QUERY_STATS=0; LARP_TITLE_BVH_BUILD_PROBE=0; LARP_TITLE_BVH_FULL_CAPTURE=0; LARP_TITLE_BVH_HEADER_PROBE=0; LARP_TITLE_BVH_RELAXED_SUBMIT=0; LARP_SOFTWARE_BVH_CAPTURE_STATS=0; LARP_RESOLUTION=1920x1080; LARP_UPSCALER=xess; LARP_UPSCALER_SCALE=balanced; LARP_FRAME_GENERATION=off; LARP_ADAPTER=V100; LARP_SKIP_SHADOW_MESH=0; LARP_PROMPTS=auto; LARP_DSP_REVERB=1; LARP_LANGUAGE=zh-CN; LARP_LAZY_PIPELINES=1; LARP_DISPLAY_MODE=borderless; LARP_LOG=info; LARP_BENCH_CPU=1`（以及路径类 `LARP_HOME/DATA_DIR/GAME_DIR/CACHE_DIR/SHADER_REPLACE/XESS_PATH/FSR_PATH/BENCH_CSV`）。

**任务 `C_env`（覆盖/追加到 BASE）**：`LARP_RT=off; LARP_RT_MISS=1; LARP_PRIVATE_BVH_SSGI=1; LARP_PRIVATE_BVH_GPU_INPUT=1; LARP_PRIVATE_BVH_GPU_RESIDENT=1; LARP_PRIVATE_BVH_GPU_BLAS=1; LARP_TITLE_BVH_SSGI=0; LARP_TITLE_BVH_BUILD_PROBE=0; LARP_D3D12_DRED=0; LARP_CARD_TIMES=0; LARP_PRIVATE_BVH_GPU_LOCALITY=1`（逐项核对 `logs/E-r1/env.txt`）。未启用 DRED、未启用 GPU_TIMING、未强制原版 builder、未改 NoMesh 配置。

**三局**：
- `w0`（`--warmup 30 --measure 20`，无 `--focus`）：冷缓存预热/一致性短局。**偏差**：窗口停在标题“选择账户 [F] PLAYER 1” 约 6.5 min（`enters=93` 的 PostMessage Enter 未被游戏采纳）；测试端在 +~390 s 手动 `focus_game` + 发送按键后进入加载并抵达世界（`world_elapsed_us=388.376 s`），因此 `w0` 入世界时间不可用于启动性能对比。此后再未复现（`r1`/`q1` 加 `--focus` 后 +37 s 入世界）。计测窗口（世界内 30+20 s）数据完整：404 帧，20.17 fps，1% low 18.97，中位 49.59 ms，P99 51.84 ms，max 53.95 ms，≥50 ms 85，>50 ms 79，≥100/200 0，VRAM 6480.1 MB，`rc=0`。
- `r1`（`--warmup 45 --measure 60 --focus`）：**正式计测局**，暖缓存（w0 已暖）。+37.1 s 入世界（`world_elapsed_us=34.88 s`），完整执行 45 s 暖 + 60 s 计测后 WM_CLOSE，`rc=0`，close 2.2 s，总 144.7 s。窗口内 1205 帧 / 60 s。**这是唯一正式计测局（`min_runs=1, preferred_runs=1`）**。
- `q1`（`--warmup 30 --measure 15 --focus --extras LARP_TITLE_BVH_QUERY_STATS=1`）：任务指定的**可选短诊断局**（不计性能），用于尝试拿到 `known_opaque_hits` 正命中证据；窗口 303 帧，20.19 fps（仅供一致性参考）。+37.4 s 入世界，`rc=0`，总 85.2 s。
- **计测窗口口径**（沿用旧基线，`analyze3.py`）：`bench.csv` 每帧一行 `(elapsed_us, window, frame_us, local_used_bytes, …, 各 CPU 列)`；窗口 = 游戏自身 elapsed `[world_elapsed_us + warmup, +measure]`。真实 FPS = `1e6 / mean(frame_us)`（并与 `native_present_ok_total` 计数差/span 交叉核对，r1: 20.09 vs 20.09）；1% low = 最慢 1% 帧（n=12）平均帧间隔倒数；P50/P95/P99/Max 为帧间隔分位；50/100/200 ms 卡顿 = 窗口内 `frame_us ≥ 50/100/200 ms` 帧数（并给出严格 `>50 ms` 计数，规避 50 ms 档位边界）。
- **偏差与限制**：
  1. **第三方用户 GPU 计算进程**全程在场（`gpu-procs.txt` / `gpu-procs-redacted.txt` 已脱敏为 `<third-party-process>`，PID 在各局间变化，显存约 534 MiB，GPU util 采样 99–100%；另有桌面常驻启动器/覆盖层进程，同样非测试进程）。按任务规则**未触碰、未中断**，并已披露；`cf322eb` 基线也在同一并发负载下测得，故对比有效，但绝对帧时间应在空闲 GPU 复核。
  2. **`w0` 标题账户选择提示/焦点问题**：如上述，属测试驱动输入焦点问题（非候选崩溃/挂死）；`w0` 的世界抵达耗时不作启动性能结论；不影响其窗口数据（窗口全程在世界内）与证据计数。
  3. **只有 1 局正式 60 s 计测**（任务 `min_runs=1, preferred_runs=1`）；`q1` 与 `w0` 只作一致性/诊断参考。
  4. **`LARP_CARD_TIMES=0`**：按任务 `C_env`，本局无卡计时 `the card's time by what ran` 行（0 条），无法直接给出 compute queue ms/帧；这与旧 C（`LARP_CARD_TIMES=1`，compute queue 0.00 ms）不同，是本轮性能读数与旧 C 差异的可能来源之一。
  5. **`LARP_TITLE_BVH_QUERY_STATS=1`** 仅用于 `q1` 短诊断，不在计测局 `r1` 中；日志 `query GPU readback` / `known_opaque_hits=` 仍 0。
  6. **画面**：只在 `r1` 世界内抓了 2 张窗口截图（porch bench 场景），未运行移动/环视脚本路线，故任务 `visual_targets` 未逐项覆盖；画面正确性不是本轮判定依据。
  7. **w0 冷缓存 / r1、q1 暖缓存**：`gpubvh-e` 由 w0 首次启动填充；r1 入世界仅 37.1 s。
  8. **w0 一次性长帧 WARN**：`w0` 日志仅 1 条 `WARN larp_gpu::stall::freeze: freeze: frame 21379 took 2507 ms`（当时最长等待 ThinWait/PipelineMake/PipelineWait 各约 101 ms），发生在入世界后、首次 `TLAS copy recorded`（frame 21381）前后；`r1` 与 `q1` 均 0 条 freeze 行。该局随后正常完成 404 帧计测并以 `rc=0` 退出，不计入计测窗口（窗口起点 +30 s），判为一次性长帧而非挂死/崩溃。`larp_gpu::stall::freeze` 仅此 1 条，`analyze3.py` 的 `freeze: frame` 正则命中 1 次，已核实。

## 3. 性能结果

| 局（tag） | 角色 | 入世界（自启动） | 窗口长度 | 帧数 | 真实 FPS | 1% low | P50 / P95 / P99 / Max ms | ≥50 / >50 / ≥100 / ≥200 ms | present fps（核对） | VRAM 中位/峰值 MB | 退出 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| E-w0 | 暖缓存/一致性（冷缓存局） | +394.7 s（含焦点等待，见 §2-2） | 20.00 s | 404 | 20.17 | 18.97 | 49.59 / 51.09 / 51.84 / 53.95 | 85 / 79 / 0 / 0 | 20.17 | 6480.1 / 6480.6 | rc=0 |
| **E-r1** | **正式 60 s 计测（暖缓存）** | **+37.1 s** | **59.93 s** | **1205** | **20.09** | **19.02** | **49.77 / 51.11 / 52.01 / 53.78** | **400 / 389 / 0 / 0** | **20.09** | **6675.1 / 6715.5** | **rc=0** |
| E-q1 | 诊断短局 `QUERY_STATS=1`（不计性能） | +37.4 s | 14.96 s | 303 | 20.19 | 18.32 | 49.45 / 51.31 / 53.03 / 56.64 | 53 / 52 / 0 / 0 | 20.19 | 6472.9 / 6487.3 | rc=0 |

与已有基线对照（`cf322eb` 报告，同机同路线同并发负载）：

| 组 | 构建 | 窗口 FPS | 1% low | P50 ms | P99 ms | Max ms | ≥50ms | ≥100ms | 备注 |
|---|---|---|---|---|---|---|---|---|---|
| A 官方 v0.9.2-a | 65a06186a950 | 19.89 | 18.45 | 50.00 | 53.44 | 55.95 | 736/1193 | 0 | 旧基线 |
| B cf322eb 默认 | e501bde2e8ef | 20.00 | 18.80 | 50.00 | 52.61 | 53.95 | 538/1200 | 0 | 旧基线 |
| C 旧 cf322eb + GPU BVH 开关 | e501bde2e8ef+C | 15.61 | 14.51 | 64.24 | 68.41 | 70.59 | 936/936 | 0 | `CARD_TIMES=1`；BLAS 未落地 |
| **E e4cf4fa + C_env（本次 r1）** | 54300479dd1b | **20.09** | **19.02** | **49.77** | **52.01** | **53.78** | **400/1205** | **0** | `CARD_TIMES=0`、`LOCALITY=1`；仍是 unproved |

读法：
- **性能回到基线**：E-r1 20.09 fps 与 A 19.89 / B 20.00 在 ±1% 内；相对旧 C 的 15.61 fps 提升 28.7%，单帧中位 64.24→49.77 ms。帧间隔分布窄（47.14–53.78 ms，1205 帧全在 33.3 ms 以上、0 帧 ≥100 ms），无偶发大卡顿；≥50 ms 仅因 50 ms 档位与 60 Hz 量化边界，>50 ms 389/1205（32%）。
- **为何恢复**：任务 C_env 相对旧 C 改了 `LARP_CARD_TIMES 1→0` 并加 `LARP_PRIVATE_BVH_GPU_LOCALITY=1`；同时新候选 r1 全程 `TLAS snapshot/copy` 日志为 0 条（旧 C-r1 为 2,890 / 3,276 条，旧报告指出那是 +14 ms/帧卡侧开销的主要来源）。两者都可能贡献性能恢复，**不能单独归因**，但可以确定：性能恢复并非来自 GPU BVH 计算——BLAS 从未落地（见 §4）。
- **`q1` 一致**：带 `QUERY_STATS=1` 且出现 15 次 TLAS snapshot/copy 的短局仍 20.19 fps，进一步支持“不再有旧的每帧 snapshot/copy 开销”而非“BVH 计算生效”。
- **CPU / wait（r1，ms/s 中位）**：`reflex_wait` 38.72、`thin_wait` 7.99、`submission_prepare` 2.23、`present_call` 0.39、`submission_pre_prepare` 0.27、`heapfeed` 0.06，`submission_wait`/`pacer_wait`/`framegen_call`/`pso_wait` 0.00；`LARP_CARD_TIMES=0`，无卡计时行。

## 4. C 组证据门槛逐项核对（必须真实 GPU BLAS、TLAS、query dispatch、正命中）

| 门槛项 | 日志标志 | w0 / r1 / q1 计数 | 结论 |
|---|---|---|---|
| 真实 GPU BLAS 落地 | `private BVH GPU-resident BLAS build landed`（含 generation、selected_triangles） | **0 / 0 / 0** | ❌ 未通过 |
| GPU-resident TLAS 落地 | `private BVH GPU-resident TLAS snapshot landed` / `TLAS copy recorded` | snapshot **0 / 0 / 15**（q1 frame 1492 generation 407 起 `no CPU readback total=1..15`）；copy **2 / 0 / 15**（w0 frame 21381 count 1779/652） | ⚠️ 仅 q1 有局部 TLAS 快照/拷贝；无有效 BLAS 场景（partial scene only：w0 2609 三角形、q1 454 三角形），不足以支撑场景 |
| SSGI query 派发 | `GPU-resident TLAS join and partial BVH query dispatched` | **0 / 0 / 0** | ❌ 未通过 |
| query GPU readback / 正命中 | `native BVH SSGI query GPU readback`、`known_opaque_hits=` | **0 / 0 / 0**（`known_opaque_hits` 从未出现） | ❌ 未通过 |
| exact diffuse trace receipts | `native BVH SSGI exact diffuse trace receipts`（`scene_ready=`） | 8 / 17 / 7 条，`scene_ready=` **全部 0** | ❌ 未通过（0 ready） |
| 输入回执/拒绝（解释原因） | `private BVH GPU input receipt e=…`；`private BVH input refused: unsupported or unproved source`；`exact piece source rejected reason=…`；`exact capture selection receipt event=…` | receipt **20 / 21 / 19**（UnprovedPiece 11/11/10、PlanRefused 9/10/9）；input refused **16 / 17 / 13**（top=true 10/10/7，top=false 6/7/6；count 1…4096，`gpu_requested=true`）；piece rejected **11 / 11 / 10** 全部 `OutsideUsedSpan`；selection receipt 151/157/149（GeometryRefused 19/20/18、GeometrySelected 24/24/23、DestinationRegistered 31/34/32、AttemptBudget 37/38/36、InspectionBudget 28/29/29、DestinationRefused 12/12/11） | 解释了 BLAS 不落地：GPU 输入源未被证明为精确拷贝（`UnprovedPiece`）、计划/内容/目的被拒（`PlanRefused`、`GeometryRefused`、`DestinationRefused`、`InspectionBudget`），源片越过已用跨度（`OutsideUsedSpan`） |
| 场景快照 | `private BVH opaque geometry snapshot landed; partial scene only` | 1（generation=6 triangles=2609 selected=2609）/ 0 / 1（generation=284 triangles=454 selected=454） | ⚠️ 仅部分场景，且 r1 计测局为 0 |
| screen-only fallback | `WARN … SSGI native BVH requested but no valid scene snapshot yet; ordinary screen PSO, BVH requests skipped` | 1 / 1 / 1 | 证实 SSGI 实际停留在屏幕空间路径 |
| 错误/崩溃 | ERROR / panicked / device removed / DRED / GPU_TIMING | 0 / 0 / 0；0 / 0 / 0；0 / 0 / 0；0 / 0 / 0；0 / 0 / 0 | 无崩溃、无挂死、无 TDR |

**综合判定：实际 GPU BLAS 落地 = 0，join/query 派发 = 0，GPU readback = 0，正命中 = 0，`scene_ready` 恒 0 → 证据门槛 `unproved`（阴性结果），按任务规则不得写成成功。**

## 5. 画面取证（`screenshots/`）

- `r1-world-entry.jpg`：`r1` 进入世界约 +10 s，人物坐在木屋门廊长椅、右侧木墙/门与 “CLOSED” 门牌（porch bench 基础场景）。
- `r1-measure-mid.jpg`：`r1` 计测窗口中点（45+30 s 附近），同一机位；画面稳定、无撕裂/缺失图形异常可见（截图尺寸 1707×960，已缩至 1600 宽入包）。
- 与旧基线（`cf322eb` 的 porch bench / ICE PACK 窗台等）相比，本轮只抓了基础机位；**未运行移动/环视脚本路线**，`visual_targets`（bed glow、窗台亮斑、转弯亮度、湿反射、黑地面）未逐项到达，不能据此评价 BVH 相关画面差异。限制已在 §2-6 披露。

## 6. 限制与风险

1. 第三方 GPU 计算进程全程在场（脱敏），三局同条件；未触碰。性能数值对绝对时间敏感，建议空闲 GPU 复核。
2. `w0` 标题阶段因测试驱动未聚焦窗口而在“选择账户”提示停留约 6.5 min（非候选问题、非挂死，已披露）；`r1`/`q1` 用 `--focus` 正常 +37 s 进世界。
3. 正式计测仅 1 局（任务 `min_runs=1, preferred_runs=1`）；`w0`/`q1` 为短一致性与诊断参考。
4. `LARP_CARD_TIMES=0`（任务 `C_env`）→ 无卡侧分项计时；`LARP_PRIVATE_BVH_GPU_LOCALITY=1` 为新开关；这两项与旧 C 不同，性能恢复归因不可拆分。
5. `LARP_TITLE_BVH_QUERY_STATS=1` 仅在 `q1` 短局使用，仍未产生 `known_opaque_hits` 行或 `query GPU readback`。
6. 画面只覆盖基础门廊机位；未覆盖全部 visual targets。
7. 未启用 DRED、GPU_TIMING、未强制原版 builder、未改 NoMesh 配置、未调 Codex、无 release/tag/main 改动。
8. `w0` 有 1 条一次性 `freeze: frame 21379 took 2507 ms` WARN（入世界/首次 TLAS copy 附近，见 §2-8）；`r1`/`q1` 为 0，不构成挂死/崩溃，也不在计测窗口内。

## 7. 文件清单（结果目录）

```
REPORT.md / summary.json / STATUS.json / build-info.json / sha256.txt
artifact/             # BUILD-ID.txt、candidate092.json、SHA256SUMS.txt、DOWNLOAD.txt（仅元数据，无 zip/exe/dll）
evidence/             # run4.py.txt、analyze3.py.txt、key-lines.txt
logs/
  get-runtimes.log
  E-w0/ E-r1/ E-q1/   # env.txt、out.txt（脱敏）、larp.log.gz（去 ANSI 脱敏完整日志）、timeline.json、
                      # analysis.json、bench-window.csv（窗口内逐帧字段）、bench.cpu.csv.gz、gpu.csv、
                      # gpu-procs-redacted.txt、run.log
screenshots/          # r1-world-entry.jpg、r1-measure-mid.jpg
```

## 8. 结论与建议（给 owner）

1. **性能**：`e4cf4fa` + C_env 在 V100 上 `r1` 20.09 fps / 1% low 19.02 / P99 52.01 ms / 无 ≥100 ms 卡顿，已回到 A/B 基线（19.89–20.00），比旧 C（15.61）快 28.7%；但这是因为（与 `CARD_TIMES=0`、`LOCALITY=1`、per-frame TLAS snapshot/copy 归零等变化一致）额外的卡侧路径开销消失，**不是 BVH 计算生效**。
2. **证据门槛 `unproved`**：真实 GPU BLAS 0、TLAS join/query 派发 0、GPU readback 0、正命中 0、`scene_ready=0`；GPU 输入仍以 `UnprovedPiece`（piece `OutsideUsedSpan`）与 `PlanRefused`/`GeometryRefused`/`DestinationRefused`/`InspectionBudget` 被拒。按任务规则不得记为成功，不建议发布。
3. 下一步若继续推进：需要让 live input 的几何/索引源通过“精确 GPU 拷贝”证明（消除 `OutsideUsedSpan`/`UnprovedPiece`/`PlanRefused`），拿到 `BLAS build landed`、join dispatch 与 `known_opaque_hits>0` 的实证；在此之前无需重复计时局。
