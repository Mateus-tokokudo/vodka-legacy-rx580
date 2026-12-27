# Vodka 候选 `395b1d2`（累计 live fixed-width index/vertex prefix + #337 窄三号句柄守卫）· V100 基准：C 组 1920×1080 + 诊断短局

- 任务：`vodka-v100-20261227-395b1d2`（`workbuddy-queue` 任务 JSON，`kind=vodka_v100_benchmark`，`schema=1`，owner 提交于 commit `593e0d0`；本机于 `2026-12-27T06:09:04Z` 领取，claim commit `f8f50ef`）
- 结果目录：`workbuddy/results/vodka-v100-20261227-395b1d2/`（分支 `workbuddy-queue`；同一份报告/脱敏日志另推 `vodka-dev` 分支 `tests/reports/vodka-092-v100-1225-395b1d2/`）
- 候选包：`vodka-dev`，wrapper `395b1d28319245944be343e776ce873b27b17581`，源码树 `1c68d25c8a00c17a66b68c01b5f1c4fa93cd0e9d`（= 任务要求），源码提交 `e8dfb251cb6ccf02bbfdae739cad57f542b59c7c`，上游 `330ec3044bb28214297d22537148ecd81efd78fd`，`maintenance_stage=isolated-feng-shui-337`，`production_ready=false`，`candidate=true`；GitHub Actions run `52057420220` / artifact `17955299219`，任务 `artifact_sha256=eb4026d8013bf28aa00c80524299c073d32e45d3ddd201161fdb7a94fc2769ce`（部署时校验通过，外层归档未留存）；解包内层 `vodka-win64.zip` 59,993,931 B sha256 `fc1335d6a1b866d897302ca80137dfc2f32d4d9d69c48d9f92e021486bb139f3`（与包内 `SHA256SUMS.txt` 一致）
- 测试机：本机（WorkBuddy local V100 tester，owner 授权），NVIDIA Tesla V100-SXM2-16GB（`LARP_ADAPTER=V100`，无原生 mesh shader），1920×1080 borderless（窗口 1707×960），XeSS Balanced，帧生成 off，zh-CN
- 测试时间：2026-12-27 13:09–13:31 UTC（本机 21:09–21:31）；4 局：`w0`（冷缓存预热/一致性短局 30+20 s）、`r1`（**正式计测 45+60 s，暖缓存**）、`q1`（`LARP_TITLE_BVH_QUERY_STATS=1` 可选诊断短局 30+15 s，不计性能）、`cap`（同路线截图局 5+140 s，`LARP_CAPTURE` 注入，不计性能）
- 判定：**4 局全部进入 3D 世界并正常退出（`rc=0`，0 ERROR / 0 panic / 0 device removed / 0 DRED / 0 GPU_TIMING / 计测窗口 0 stall）。正式 `r1` 60 s：native FPS 18.29（1% low 16.69，P50 54.88 ms，P99 58.88 ms，max 61.23 ms，≥100 ms 帧 0）；较基线 `e4cf4fa` C（20.09 fps / 1% low 19.02 / P99 52.01 ms）低约 9%，但两者都在并发第三方 GPU 计算负载下测得（条件相近但强度不可控，已披露、未触碰），不能单独归因于候选代码。证据门槛仍为 `unproved`：本候选首次出现 `exact input GPU build recorded`（r1 2 次 / q1 3 次 / cap 2 次）、真实 `GPU-resident BLAS build landed`（r1 2 / q1 3 / cap 2，几何仅 66–1115 三角形）和 `GPU-resident TLAS snapshot/copy recorded`（r1 16/16，total 至 2048；q1 15/15，total 至 1024），但 `join and partial BVH query dispatched` **0**、`query GPU readback` **0**、`known_opaque_hits` **0**、`scene_ready` 恒 **0**；GPU 输入仍被 `UnprovedPiece / PlanRefused` 拒绝（r1 21 条 receipt）并伴随 `OutsideUsedSpan`（r1 11 条）；`fixed-width index prefix bounded` / `indexed live vertex prefix bounded` / `oversized indexed metadata eligible` / `prefix admitted` 等新计数器在 INFO 日志中 **0 次出现**。按任务规则记为未证明，不得写成成功；不建议发布。**

## 0. 一句话结论

| 问题 | 结果 |
|---|---|
| 候选包是否与任务要求一致？ | 是。`candidate092.json` 的 `source_tree=1c68d25c8a00c17a66b68c01b5f1c4fa93cd0e9d` 与任务一致、`wrapper_commit=395b1d28319245944be343e776ce873b27b17581`、`maintenance_stage=isolated-feng-shui-337`；`BUILD-ID=e8dfb251cb6c-20261227044655`（与 source_commit 前缀 `e8dfb251cb6c` 一致）；内层 zip sha256 `fc1335d6…` 与 `SHA256SUMS.txt` 一致；`vodka.exe` 40,280,064 B sha256 `03f5d55dd8e30603f4c386a3530024158a1dce5a96302bf6b838bcc4eb28902e`；`vodka-launcher.exe` 21,387,776 B sha256 `bcb30dcb6ef3196a1b9bbae94f831dc3b28a96e71c028d141f05ecd8c7780d30`；`shader-replace/` 342 文件 |
| 独立安装 / 隔离 / 缓存 / 存档？ | 是。独立目录 `<work>/grp-f/play`（未覆盖 Vodka 旧组、LMB 或 grp-e）；独立缓存 junction `grp-f/cache → <cache>/gpubvh-f`（从空开始，`w0` 冷缓存预热，`r1`/`q1`/`cap` 暖缓存）；每局独立存档副本 `runs/<tag>/data`（自 `test-1225/shared/data-master` 复制，未下载/改存档）；运行时用包内 `scripts/get-runtimes.ps1` 校验（D3D12 Agility 1.620.2、DLSS 310.9.16、Streamline 2.14.16、MFG-Unlocker 1.7.3、FSR 2.4.0、XeSS 3.0.2、SDL3 3.4.20） |
| 实际输出分辨率/开关？ | `LARP_RESOLUTION=1920x1080`、`LARP_UPSCALER=xess`+`balanced`、`LARP_FRAME_GENERATION=off`、`LARP_DISPLAY_MODE=borderless`；C 组 env 与任务 `C_env` 逐项一致（`LARP_RT=off`、`LARP_RT_MISS=1`、`LARP_PRIVATE_BVH_SSGI/GPU_INPUT/GPU_RESIDENT/GPU_BLAS=1`、`LARP_TITLE_BVH_SSGI=0`、`LARP_TITLE_BVH_BUILD_PROBE=0`、`LARP_D3D12_DRED=0`、`LARP_CARD_TIMES=0`、`LARP_PRIVATE_BVH_GPU_LOCALITY=1`；在既有 NoMesh BASE_ENV 上沿用，未改 NoMesh 配置）；逐局完整 env 见 `logs/F-<tag>/env.txt` |
| 实际性能（正式 60 s） | **18.29 fps**（`r1`，1097 帧 / 59.936 s；present 计数核对 18.29）；1% low **16.69**；中位 54.88 ms，P95 57.52 ms，**P99 58.88 ms**，max 61.23 ms；≥50 ms 帧 **1084/1097**，≥100 ms **0**，≥200 ms **0**；VRAM local 中位 6401.8 MB / 峰值 6446.7 MB |
| 与已有基线 `e4cf4fa` 对比 | `e4cf4fa` E-r1（同机同路线、同样有并发第三方 GPU 计算负载）：**20.09 fps**、1% low 19.02、P50 49.77、P99 52.01、max 53.78。本次 F-r1 为 **18.29 fps（-1.80 fps / -8.96%）**、1% low **-2.33**、中位 **+5.11 ms（+10.3%）**、P99 **+6.87 ms**。`w0`（18.42）与 `q1`（18.49）一致，说明差值稳定；但并发第三方负载的具体强度在两次任务间不可控（见 §2 偏差 1），不能据此单独判定候选性能回归。与 906 构建在本机空闲 GPU 下测得的 P/Q/R（21.66–22.35 fps）不同条件，不可直接比。 |
| mesh prepare / packet dispatch | `r1` 窗口（12 条 `mesh_emu/frame` 记录）：`direct` 中位 5521.5、`indirect` 中位 23384.0、`fast_direct`/`fast_indirect`/`prep_skipped`/`prep_root_elided` 全 0；`direct_groups` 中位 30953.5、`flushes` 1304、`direct_Mverts` 11.89、`hwm_seen` 389.5、`extra_root_elided` 38792；`mixed PREP_FAST actual dispatch reduction` **5019.605 / 帧**（mean 5036.356，max 5220.316），`saved_dispatches_per_frame` **17894.0**（mean 17963.505）；`grouped PREP_FAST` 0 条（沿用既有 NoMesh 配置） |
| GPU wait / CPU 开销（`bench.cpu.csv`，ms/s 中位） | `submission_prepare` 2.55、`submission_pre_prepare` 0.31、`present_call` 0.45、`thin_wait` 5.98、`reflex_wait` 42.98、`heapfeed` 0.17、`submission_wait`/`pacer_wait`/`framegen_call`/`pso_wait` 0.00；`LARP_CARD_TIMES=0` → 无卡计时 `the card's time by what ran` 行（0 条） |
| `exact input GPU build recorded`（任务要求） | **w0 0 / r1 2 / q1 3 / cap 2**（基线 `e4cf4fa` 为 0/0/0）。r1：`count=1 gpu_spans=0 cpu_spans=2 geometry=1 frame=1491`、`count=2 … frame=1842`；q1：frame 1358/1564/1922；cap：frame 1513/1633。均为 `gpu_spans=0`（GPU 侧 span 为 0，仍是 CPU 侧 span 计数） |
| 真实 GPU BLAS 是否落地？ | **部分落地但极小且未通过门槛**：`private BVH GPU-resident BLAS build landed` w0 **0** / r1 **2**（gen 264 tri 66；gen 980 tri 454）/ q1 **3**（gen 3 tri 335；gen 265 tri 66；gen 992 tri 454）/ cap **2**（gen 18 tri 1115；gen 263 tri 66）；每行均带 `shader header still must prove geometry` —— 仅极小的部分几何，不是完整场景。基线 `e4cf4fa` 为 0/0/0 |
| GPU-resident TLAS / join / query？ | `TLAS snapshot landed` w0 **0** / r1 **16**（total 1…2048）/ q1 **15**（total 1…1024）/ cap **4**（total 1…4）；`TLAS copy recorded` w0 **0** / r1 **16**（count 1768/658…736，total 1…2048）/ q1 **15** / cap **4**；`GPU-resident TLAS join and partial BVH query dispatched` **0 / 0 / 0 / 0**；`native BVH SSGI query GPU readback` **0**；`known_opaque_hits=` **0**；`scene_ready` 出现 5/15/6/23 条但**恒为 0**；`SSGI native BVH requested but no validated game scene snapshot yet` WARN 每局 1 条（之后走 ordinary screen PSO） |
| 为什么未通过？ | GPU 输入仍在证明/计划阶段被拒：`GPU input receipt` r1 **21**（`UnprovedPiece` 11、`PlanRefused` 10；w0 19=10+9；q1 19=10+9；cap 27=13+12+`NoExactCopy`2）；`private BVH input refused: unsupported or unproved source` r1 **13**（top=true 7 / top=false 6；w0 15=8/7；q1 13=8/5；cap 17=10/7；count 梯度 1…256/1024，`gpu_requested=true`）；`exact piece source rejected reason="OutsideUsedSpan"` r1 **11**（w0 10 / q1 10 / cap 13），requested_bytes 恒大于 remaining_bytes（例：6904/6688、20440/20400、2068/1904、1484/1392）；**新负计数器** `private BVH resident BLAS input plan empty or stale` r1 **10**（w0 9 / q1 9 / cap 12），全部 `proved=0`、`selected=1…2`、`remaining_bytes=470980…523792` —— 没有“已证明但 capture 被拒”的输入计划（`proved>0` 计 0 次）。因此 GPU builder 只有零散小几何落地、无完整场景、无 query/readback/正命中 |
| 任务指定的新计数器（prefix 路径） | `fixed-width index prefix bounded to complete live triangles`（declared/proved/format/available_bytes）：INFO 日志 **0 次**；`indexed live vertex prefix bounded; out-of-range corners rejected`：**0**；`oversized indexed metadata eligible by exact live prefix`：**0**；`fixed-width index prefix admitted`：**0**。二进制中含这些字符串，但 4 局 INFO 日志均未出现——说明本次存档/路线下未触发到会输出这些行的条件，或该级日志未启用；**无法据此确认累计 prefix 有任何 admitted/refused 计数**，只能记 0 次观测 |
| 错误 / 崩溃 / 卡顿 | 4 局均 0 ERROR、0 panicked、0 device removed/TDR、0 DRED、0 GPU_TIMING。`r1` 计测窗口 0 条 `hitch: frame interval` WARN、0 freeze、0 stall；帧 max 61.23 ms。**启动/暖机偏差**：`w0`（冷缓存）标题+冷缓存加载耗时 504.8 s 才入世界，期间在标题/加载帧 23973 出现 66.3 s 冻结（`WARN larp_gpu::stall::freeze: frame 23973 took 66307 ms`，最长等待为多线程 `PipelineWait` 约 4.0–4.1 s；前有 20 s / 60 s 两条 stall WARN），入世界后暖机阶段又有 1 条 `freeze: frame 24043 took 7767 ms`；**均在计测窗口前**，窗口内 368 帧正常（max 59.87 ms）。`r1` 入世界前后（窗口前）有 3 条 >200 ms 的 `hitch` WARN（892.3 ms @ 13:20:19 与首条 `opaque geometry snapshot landed` 同刻；658.1 ms @ 13:20:27；327.0 ms @ 13:20:30 与 BLAS 落地同刻），窗口内 0 条（帧 max 61.23 ms）。`r1` 窗口内有 2 个异常短帧（16.665 ms 与 27.084 ms，位于 t≈131.8 s，和前后帧不连续，疑似 bench 计时/窗口重置断点）；剔除它们后均值 54.75 ms→18.27 fps，对结论无影响 |
| 画面取证 | `cap` 局（同 `cap6.py` 脚本路线）18 张桌面窗口截图 + 43 张场景帧（`LARP_CAPTURE`）：门廊长椅人物、仰视屋檐、俯视地板、向右 360° 四段环视（街道/停车场/拖车与船/树木/电线）、两次前行至临水窗前（青绿水面、救生圈、花篮、烤架、栏杆），未见明显黑地面/黑洞/撕裂；`bed glow`、`wet reflection` 未到达（无室内床/雨湿地），`window sill` 与 `turning building brightness` 部分覆盖，见 §5 |
| 任务要求的 Feng Shui 任务检查点 | 本机授权存档副本未验证到 Feng Shui 检查点（测试从门廊起始，未进行任务推进/回放）；按规则记 `mission case untested`，未下载存档、未装 mod、未改原存档、未强制推进任务 |
| 结论 | **有零散 `BLAS landed`/`TLAS snapshot+copy`/`exact input GPU build recorded` 首次观测（相对 `e4cf4fa` 的 0 是进展），但 join/query 派发 0、GPU readback 0、`known_opaque_hits` 0、`scene_ready` 恒 0、输入仍被 `UnprovedPiece/PlanRefused/OutsideUsedSpan` 拒绝，prefix 计数器无输出 → 证据门槛 `unproved`，按任务规则不得写成成功。性能 18.29 fps 低于 `e4cf4fa` 的 20.09（并发第三方 GPU 计算负载下，条件不可控）；不建议发布。** |

## 1. 包核验、部署与隔离

| 项 | 值 |
|---|---|
| artifact | run `52057420220`（`cgz12345/vodka-legacy`），artifact `17955299219`；任务 `artifact_sha256=eb4026d8013bf28aa00c80524299c073d32e45d3ddd201161fdb7a94fc2769ce`（`deploy5.py` 部署时断言一致；外层归档未留存，不计入结果包） |
| 内层包 | `vodka-candidate/dist/vodka-win64.zip` 59,993,931 B sha256 `fc1335d6a1b866d897302ca80137dfc2f32d4d9d69c48d9f92e021486bb139f3`（= `SHA256SUMS.txt`）；解包至 `<work>/grp-f/play/` |
| 二进制哈希 | `vodka.exe` 40,280,064 B sha256 `03f5d55dd8e30603f4c386a3530024158a1dce5a96302bf6b838bcc4eb28902e`；`vodka-launcher.exe` 21,387,776 B sha256 `bcb30dcb6ef3196a1b9bbae94f831dc3b28a96e71c028d141f05ecd8c7780d30`；`BUILD-ID.txt` = `e8dfb251cb6c-20261227044655`；`shader-replace/` 342 文件 |
| 候选元数据 | `artifact/candidate092.json`：`source_tree=1c68d25c8a00c17a66b68c01b5f1c4fa93cd0e9d`、`source_commit=e8dfb251cb6ccf02bbfdae739cad57f542b59c7c`、`upstream_commit=330ec3044bb28214297d22537148ecd81efd78fd`、`base_source_tree=af3624ddb9559623e741c2d1e8fb37b852901709`、`composite_tree=c2771b415c2caa37f93eb91fd61f1e9cae3211e6`、`maintenance_stage=isolated-feng-shui-337`、`production_ready=false`、`candidate=true`、`compact_experiment=false`、`shader_cache_identity=source-only`、`hardware_test_base=137ec8b4817d889f55e8ad861678bf54e6a563c1`、`hardware_test_wrapper=d31dcb84ce1cc5e8213d9c4d16a714a9694e1faf`、`post_patches=159` |
| 运行时 | 包内 `scripts/get-runtimes.ps1`（日志 `logs/get-runtimes.log`）：D3D12 Agility SDK 1.620.2、DLSS 310.9.16、Streamline 2.14.16、MFG-Unlocker 1.7.3、FSR 2.4.0、XeSS 3.0.2、SDL3 3.4.20 全部 “already verified” |
| 隔离 | 安装 `<work>/grp-f/`；缓存 junction `grp-f/cache → <cache>/gpubvh-f`（新空目录，未复用 grp-e/c）；每局 `runs/<tag>/data/7952987A` 独立存档副本；未触碰 grp-a/b/c/e、LMB 目录或 Vodka 旧目录；未提交 EXE/DLL/着色器包/缓存/完整存档/PNG 大帧 |
| 启动方式 | `vodka.exe run --execute --console series-s --card-budget 14848 <GAME_EXE>`（与原基线一致）；逐局 env 见 `logs/F-<tag>/env.txt` |
| 文件入包策略 | 仅文本/脱敏日志/窗口 bench csv/截图（缩至 1600 宽 JPG）/元数据；无二进制包/缓存/完整存档 |

## 2. 方法与偏差披露

**BASE_ENV（与既有 A/B/C/E 比较相同的 NoMesh V100 基准，逐局写入 `logs/F-<tag>/env.txt`）**：
`LARP_RT=off; LARP_RT_MISS=1; LARP_ALLOW_NO_RT=1; LARP_AMBIENT_EXACT_DEPTH=0; LARP_AMBIENT_WORLD_VISIBILITY=0; LARP_AMBIENT_WORLD_DIFFUSE=0; LARP_AMBIENT_WORLD_CACHE=0; LARP_AMBIENT_SSGI_BITMASK=1; LARP_AMBIENT_SSGI_BVH_REQUESTS=0; LARP_AMBIENT_HISTORY=0; LARP_AMBIENT_ONCE=0; LARP_AMBIENT_STABLE=0; LARP_AMBIENT_TINTED_FILL=0; LARP_AMBIENT_REFLECTION_CONFIDENCE=1; LARP_EXPOSURE_WAIT=1; LARP_TITLE_BVH_SSGI=0; LARP_TITLE_BVH_QUERY_STATS=0; LARP_TITLE_BVH_BUILD_PROBE=0; LARP_TITLE_BVH_FULL_CAPTURE=0; LARP_TITLE_BVH_HEADER_PROBE=0; LARP_TITLE_BVH_RELAXED_SUBMIT=0; LARP_SOFTWARE_BVH_CAPTURE_STATS=0; LARP_RESOLUTION=1920x1080; LARP_UPSCALER=xess; LARP_UPSCALER_SCALE=balanced; LARP_FRAME_GENERATION=off; LARP_ADAPTER=V100; LARP_SKIP_SHADOW_MESH=0; LARP_PROMPTS=auto; LARP_DSP_REVERB=1; LARP_LANGUAGE=zh-CN; LARP_LAZY_PIPELINES=1; LARP_DISPLAY_MODE=borderless; LARP_LOG=info; LARP_BENCH_CPU=1`（以及路径类 `LARP_HOME/DATA_DIR/GAME_DIR/CACHE_DIR/SHADER_REPLACE/XESS_PATH/FSR_PATH/BENCH_CSV`）。

**任务 `C_env`（覆盖/追加到 BASE）**：`LARP_RT=off; LARP_RT_MISS=1; LARP_PRIVATE_BVH_SSGI=1; LARP_PRIVATE_BVH_GPU_INPUT=1; LARP_PRIVATE_BVH_GPU_RESIDENT=1; LARP_PRIVATE_BVH_GPU_BLAS=1; LARP_TITLE_BVH_SSGI=0; LARP_TITLE_BVH_BUILD_PROBE=0; LARP_D3D12_DRED=0; LARP_CARD_TIMES=0; LARP_PRIVATE_BVH_GPU_LOCALITY=1`（逐项核对 `logs/F-r1/env.txt`）。未启用 DRED、未启用 GPU_TIMING、未强制原版 title BVH builder、未改 NoMesh 配置。

**四局**：
- `w0`（`--warmup 30 --measure 20 --focus`）：冷缓存预热/一致性短局。标题 +4.0 s，但冷缓存与加载耗时，**+504.8 s** 才入世界（`world_elapsed_us=501.62 s`）；期间 13:16:56 起标题/加载帧 23973 冻结 20 s→60 s→**66.3 s**（`freeze: frame 23973 took 66307 ms`，最长等待为大量 `PipelineWait` ~4.0–4.1 s，符合首次冷缓存管线/着色器构建），13:17:42.6 解冻，+504.8 s 入世界；入世界后暖机阶段（13:17:56）再有一条 `freeze: frame 24043 took 7767 ms`。计测窗口（世界内 30+20 s）数据完整：368 帧 / 19.925 s，max 59.87 ms，无 ≥100 ms；`rc=0`，close 4.1 s，总 559.1 s。此局冷启动耗时不作启动性能结论；冻结均在计测窗口前。
- `r1`（`--warmup 45 --measure 60 --focus`）：**正式计测局**，暖缓存。+43.0 s 入世界（`world_elapsed_us=39.32 s`）；完整执行 45 s 暖 + 60 s 计测后 WM_CLOSE，`rc=0`，close 2.1 s，总 150.5 s；窗口 1097 帧 / 59.936 s。**这是唯一正式计测局（`min_runs=1, preferred_runs=1`）**。
- `q1`（`--warmup 30 --measure 15 --focus --extras LARP_TITLE_BVH_QUERY_STATS=1`）：任务指定的**可选短诊断局**（不计性能），用于尝试拿 `known_opaque_hits` 正命中证据；+42.5 s 入世界，窗口 278 帧 / 14.983 s（18.49 fps 仅供一致性参考），`rc=0`，总 90.8 s。
- `cap`（`capF.py` 调 `run7.py --warmup 5 --measure 140 --focus --extras "LARP_CAPTURE=<rund>/frames;LARP_CAPTURE_SCENE=1;LARP_CAPTURE_FRAMES=4"`）：同 `cap6.py` 路线截图局，用于 `visual_targets` 取证；`LARP_CAPTURE` 每触发暂停取 4 帧 PNG，帧率不具性能意义（窗口 19.61 fps，1% low 9.28，15 帧 ≥100 ms 属截图注入开销）；+45.0 s 入世界，`rc=0`，总 192.2 s。
- **计测窗口口径**（沿用旧基线，`analyze3.py`）：`bench.csv` 每帧一行 `(elapsed_us, window, frame_us, local_used_bytes, …, 各 CPU 列)`；窗口 = 游戏自身 elapsed `[world_elapsed_us + warmup, +measure]`。真实 FPS = `1e6 / mean(frame_us)`（与 `native_present_ok_total` 计数差/span 交叉核对，r1: 18.29 vs 18.29）；1% low = 最慢 1% 帧（n=10）平均帧间隔倒数；P50/P95/P99/Max 为帧间隔分位；50/100/200 ms 卡顿 = 窗口内 `frame_us ≥ 50/100/200 ms` 帧数。

**偏差与限制**：
1. **并发第三方 GPU 计算进程全程在场**（`gpu-procs.txt` → `gpu-procs-redacted.txt`，脱敏为 `<third-party-process>`，PID 不在本报告点名；`F-w0` 启动时与结束时为同一用户其他计算程序的不同实例，`F-r1/q1/cap` 期间为其中一个实例，均属用户其他程序）。按任务规则**未触碰、未中断**。GPU 遥测：`r1` 游戏加载前 util 100%、功耗 235–250 W、显存 ~2.0 GB 被第三方占用；入世界后总 util 98–99%、总显存 7044–7268 MiB（其中游戏本地 6401 MiB，第三方约 860 MiB）、功耗 99–125 W；退出后回落到第三方 100%/~860 MiB/246 W。基线 `e4cf4fa` 的 E-r1 也有第三方计算进程在场，遥测形态相同（加载前 99–100%/179–244 W，世界内 98%/7089 MiB/105–115 W），但**两次任务的具体第三方负载强度/进程不可控**，因此 F-r1 相对 E-r1 的 -9% 不能单独归因于候选代码；绝对帧时间也应在空闲 GPU 复核。
2. **`w0` 冷缓存 504.8 s 入世界 + 66.3 s 冻结**（标题/加载期，见上）：属本候选首次冷缓存管线构建（`PipelineWait` 等待）与测试端冷启动；非崩溃/挂死（解冻后入世界并 `rc=0`）；不计入计测窗口，但不能代表正常启动耗时。`r1/q1/cap` 暖缓存 +42.5–45.0 s 入世界。
3. **`r1` 窗口前长帧**：3 条 >200 ms 的 `hitch`（892.3、658.1、327.0 ms，均在 +43 s 入世界后的前 14 s 内，与首条 `opaque geometry snapshot landed`、BLAS 落地同刻），位于 45 s 暖机期内，不在 60 s 计测窗口；窗口内 0 条 `hitch` WARN、max 61.23 ms。
4. **`r1` 窗口内 2 个异常短帧**：t≈131.8 s 处 `frame_us=16665` 与 `27084`（相邻两行，时间戳连续无空洞，疑似 bench 窗口/计时重置断点）；`min_ms=16.66` 由此而来。剔除后均帧 54.75 ms（18.27 fps），对 FPS/1% low/P99 结论无实质影响；已在 `analysis.json` 保留原始行。
5. **仅 1 局正式 60 s 计测**（任务 `min_runs=1, preferred_runs=1`）；`w0` 与 `q1` 作一致性/诊断参考，`cap` 仅画面取证。
6. **`LARP_CARD_TIMES=0`**（任务 `C_env`）：无卡侧分项计时（`the card's time by what ran` 0 条），无法直接拆分 compute/graphics queue 毫秒。
7. **`LARP_TITLE_BVH_QUERY_STATS=1` 仅用于 `q1`**（不在计测局 `r1`）；`q1` 仍无 `query GPU readback` / `known_opaque_hits` 行。
8. **画面**：`cap` 局覆盖门廊/街道/临水窗一线，但未到室内床、雨湿地；`visual_targets` 仅部分覆盖。
9. **`fixed-width index prefix bounded` 等新日志行**：二进制含字符串但 4 局 INFO 日志均 0 次；无法判断是条件未触发还是日志级别过滤；本报告只按“0 次观测”记录，不推断实现是否执行。

## 3. 性能结果

| 局（tag） | 角色 | 入世界（自启动） | 窗口长度 | 帧数 | 真实 FPS | 1% low | P50 / P95 / P99 / Max ms | ≥50 / ≥100 / ≥200 ms | present fps（核对） | VRAM 中位/峰值 MB | 退出 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F-w0 | 冷缓存/一致性短局 | +504.8 s（冷启动含 66.3 s 冻结，见 §2） | 19.93 s | 368 | 18.42 | 16.84 | 54.31 / 56.79 / 58.61 / 59.87 | 368 / 0 / 0 | 18.42 | 6390.1 / 6398.1 | rc=0 |
| **F-r1** | **正式 60 s 计测（暖缓存）** | **+43.0 s** | **59.94 s** | **1097** | **18.29** | **16.69** | **54.88 / 57.52 / 58.88 / 61.23** | **1084 / 0 / 0** | **18.29** | **6401.8 / 6446.7** | **rc=0** |
| F-q1 | 诊断短局 `QUERY_STATS=1`（不计性能） | +42.5 s | 14.98 s | 278 | 18.49 | 17.01 | 54.64 / 56.76 / 57.97 / 59.08 | 267 / 0 / 0 | 18.49 | 6319.6 / 6329.4 | rc=0 |
| F-cap | 截图取证局（`LARP_CAPTURE`，不计性能） | +45.0 s | 139.93 s | 2745 | 19.61 | 9.28 | 52.01 / 66.55 / 76.27 / 185.25 | 1620 / 15 / 0 | 19.61 | 6445.6 / 6677.6 | rc=0 |

与 `e4cf4fa`（E 组，同机同路线同并发第三方负载条件）及更早基线对照：

| 组 | 构建 | 窗口 FPS | 1% low | P50 ms | P95 ms | P99 ms | Max ms | ≥100ms | 备注 |
|---|---|---|---|---|---|---|---|---|---|
| 旧 A 官方 v0.9.2-a | 65a06186a950 | 19.89 | 18.45 | 50.00 | — | 53.44 | 55.95 | 0 | 旧基线（无/少第三方负载时测得） |
| 旧 B cf322eb 默认 | e501bde2e8ef | 20.00 | 18.80 | 50.00 | — | 52.61 | 53.95 | 0 | 旧基线 |
| 旧 C cf322eb + GPU BVH | e501bde2e8ef+C | 15.61 | 14.51 | 64.24 | — | 68.41 | 70.59 | 0 | `CARD_TIMES=1`；BLAS 未落地 |
| E `e4cf4fa` + C_env（前次任务 r1） | 54300479dd1b | **20.09** | **19.02** | **49.77** | **51.11** | **52.01** | **53.78** | 0 | 并发第三方负载在场；BLAS 0、join 0 |
| **F `395b1d2` + C_env（本次 r1）** | **e8dfb251cb6c** | **18.29** | **16.69** | **54.88** | **57.52** | **58.88** | **61.23** | **0** | 并发第三方负载在场；BLAS 2（66/454 tri）、TLAS 16/16，join 0、readback 0 |

读法：
- F-r1 18.29 fps / 帧间隔 54.88 ms；相对 E-r1（20.09 fps / 49.77 ms）帧时间 +5.11 ms（+10.3%），相对 `w0`（18.42）与 `q1`（18.49）一致，说明该读数在本条件下稳定。F 的 mesh prepare 与 E 接近（direct 5521.5 vs 5373；indirect 23384 vs 23651；groups 30953.5 vs 30789；mixed dispatches 5019.6 vs 5058.0），CPU 等待项也接近（`thin_wait` 5.98 vs 7.99；`reflex_wait` 42.98 vs 38.72）——因此差异更可能来自 GPU 侧（第三方负载强度差异或本候选 GPU 侧开销），现有数据不足以拆分。**按任务“compare to existing baseline, note differing compute load”：记为在并发第三方 GPU 计算负载下实测低于 `e4cf4fa` 约 9%，但并发负载强度不可控，不判定为候选回归。**
- 帧间隔分布：r1 除 2 个异常短帧外，正常帧 50.4–61.23 ms；无 ≥100 ms 帧、无 ≥200 ms 帧，无窗口内 stall/hitch WARN。
- **`q1` 一致**：带 `QUERY_STATS=1` 的短局 18.49 fps，与 r1 18.29 相近，说明加该开关未改变读数。
- **CPU / wait（r1，ms/s 中位）**：`reflex_wait` 42.98、`thin_wait` 5.98、`submission_prepare` 2.55、`present_call` 0.45、`submission_pre_prepare` 0.31、`heapfeed` 0.17，`submission_wait`/`pacer_wait`/`framegen_call`/`pso_wait` 0.00；`LARP_CARD_TIMES=0`，无卡计时行。

## 4. C 组证据门槛与任务指标逐项核对

### 4.1 证据门槛（必须真实 GPU BLAS、TLAS、query dispatch、正命中）

| 门槛项 | 日志标志 | w0 / r1 / q1 / cap 计数 | 结论 |
|---|---|---|---|
| 真实 GPU BLAS 落地 | `private BVH GPU-resident BLAS build landed`（含 generation、selected_triangles） | **0 / 2 / 3 / 2**：r1 gen 264 tri 66、gen 980 tri 454；q1 gen 3 tri 335、gen 265 tri 66、gen 992 tri 454；cap gen 18 tri 1115、gen 263 tri 66 | ⚠️ 有落地但仅极小部分几何（均带 `shader header still must prove geometry`），不足以构成完整场景；相对 e4cf4fa 的 0 是首次出现 |
| `exact input GPU build recorded` | `private BVH exact input GPU build recorded count=… gpu_spans=… cpu_spans=… geometry=… frame=…` | **0 / 2 / 3 / 2**；全部 `gpu_spans=0 cpu_spans=2 geometry=1`（r1 frame 1491/1842；q1 1358/1564/1922；cap 1513/1633） | ⚠️ 首次观测到（e4cf4fa 0），但 GPU 侧 span 为 0，仅 CPU span 计数 |
| GPU-resident TLAS 落地 | `private BVH GPU-resident TLAS snapshot landed` / `TLAS copy recorded` | snapshot：**0 / 16 / 15 / 4**；copy：**0 / 16 / 15 / 4**；r1 snapshot frame 1555–2606 generation 398→2518 total 1→2048；copy frame 1269–2515 count 1768/658…736 total 1→2048；q1 total 1→1024；cap total 1→4 | ⚠️ 已有较大 total（至 2048）的 TLAS 快照/拷贝记录，但仍无完整 BLAS 场景、无 join/query |
| SSGI query 派发 | `SSGI GPU-resident TLAS join and partial BVH query dispatched` | **0 / 0 / 0 / 0** | ❌ 未通过 |
| query GPU readback / 正命中 | `native BVH SSGI query GPU readback`、`known_opaque_hits=` | **0 / 0 / 0 / 0**（两者均从未出现） | ❌ 未通过 |
| exact diffuse trace receipts | `native BVH SSGI exact diffuse trace receipts`（`scene_ready=`） | 5 / 15 / 6 / 23 条，**`scene_ready=` 全部 0**（`missing_or_conflicting_trace` 15–110，`bound_without_proved_scene` 10–105） | ❌ 未通过（0 ready） |
| 场景快照 | `private BVH opaque geometry snapshot landed; partial scene only` | 0 / **1**（gen 6 triangles 2609 selected 2609）/ 0 / 0 | ⚠️ 仅 r1 一次部分场景 |
| screen-only fallback | `WARN … SSGI native BVH requested but no valid game scene snapshot yet; ordinary screen PSO, BVH requests skipped` | 1 / 1 / 1 / 1 | 证实 SSGI 实际停留在屏幕空间路径 |
| 错误/崩溃 | ERROR / panic / device removed / DRED / GPU_TIMING | 全 0 | 无崩溃、无挂死、无 TDR |

**综合判定：实际 GPU BLAS 仅 66–1115 三角形的零散落地；TLAS snapshot/copy 虽至 total 2048，但 join/query 派发 = 0、GPU readback = 0、`known_opaque_hits` = 0、`scene_ready` 恒 0 → 证据门槛 `unproved`，按任务规则不得写成成功。**

### 4.2 任务指标：GPU 输入拒绝、prefix 新计数器、与 `e4cf4fa` 对比

| 指标（任务列出） | `e4cf4fa`（E，基线） | 本次 `395b1d2`（F） | 说明 |
|---|---|---|---|
| `GPU input receipt` 总数 | w0/r1/q1 = 20/21/19 | w0/r1/q1/cap = 19/**21**/19/**27** | cap 额外出现 2 条 `NoExactCopy`（r1/w0/q1 为 0） |
| `UnprovedPiece` | 11/11/10 | 10/11/10/13 | 逐级 count 1,2,3,…,32 等；与前次同量级 |
| `PlanRefused` | 9/10/9 | 9/**10**/9/12 | 同上 |
| `private BVH input refused: unsupported or unproved source` | 16/17/13 | 15/**13**/13/17（top=true 8/7/8/10，top=false 7/6/5/7；count 1…256/1024，`gpu_requested=true`） | 仍未证明的源被拒 |
| `exact piece source rejected reason=` | 11/11/10，全部 `OutsideUsedSpan` | 10/**11**/10/13，全部 `OutsideUsedSpan`（`InvalidRange/MissingPiece/UnreadyPiece` 0） | 源片跨越已用跨度 |
| `OutsideUsedSpan` requested/remaining bytes | 同前（具体字节见 E 报告） | r1 11 条：6904/6688、6904/6688、400/208、20440/20400、384/240、1616/1552、400/224、1614/1552、608/480、2068/1904、1484/1392；w0 10 条（6904/6688…4772/4624）；q1 10 条（8552/8304…544/528）；cap 13 条（2904/2784…29664/29584） | requested 恒 > remaining，差值 16–248 B |
| `resident BLAS input plan empty or stale`（selected/proved/remaining_bytes） | 0（该候选无此日志点） | w0 9 / r1 **10** / q1 9 / cap 12 条；全部 `proved=0`，`selected=1–2`，`remaining_bytes` 470980–523792 | **新负计数器**：输入计划为空/过期，已证明数为 0 |
| “proved input plan but capture refused”（proved>0 的 capture 拒绝） | — | **0 次**（所有 stale plan 行 `proved=0`；无 proved>0 记录） | 未观测到“已证明但 capture 被拒” |
| `fixed-width index prefix bounded`（declared/proved/format/available_bytes） | 0（无此日志点） | **0 次**（INFO） | 二进制含字符串；4 局未输出；无法给出 declared/proved/format/available_bytes 计数 |
| `indexed live vertex prefix bounded; out-of-range corners rejected` | 0 | **0 次** | 同上 |
| `oversized indexed metadata eligible by exact live prefix` | 0 | **0 次** | 同上 |
| `fixed-width index prefix admitted` | 0 | **0 次** | 同上 |
| `exact capture selection receipt` 合计 | 151/157/149 | 149/155/150/167 | — |
| 　GeometryRefused / GeometrySelected | 19/20/18；24/24/23 | 20/21/19/22；23/24/24/26 | — |
| 　DestinationRegistered / DestinationRefused | 31/34/32；12/12/11 | 30/32/30/37；11/12/12/13 | — |
| 　AttemptBudget / InspectionBudget | 37/38/36；28/29/29 | 36/37/36/40；29/29/29/29 | — |
| 　`PreferredDiffuseCapture` | 无（0） | 无（0；该字符串不在 395b1d2 二进制中，属 906 新增） | — |
| `opaque geometry snapshot landed` | w0 1（2609 tri）/ r1 0 / q1 1（454 tri） | w0 0 / r1 1（2609 tri）/ q1 0 / cap 0 | — |
| diffuse receipts 行数 / `scene_ready` | 8/17/7，全 0 | 5/15/6/23，全 0 | — |
| BLAS landed / TLAS snapshot / copy | 0/0/0；0/0/15；2/0/15 | 0/2/3/2；0/16/15/4；0/16/15/4 | 本次首次出现 BLAS 与 r1 TLAS |
| join / readback / `known_opaque_hits` | 0/0/0 | 0/0/0 | 仍未通过 |
| `exact input GPU build recorded` | 0/0/0 | 0/2/3/2 | 本次首次出现 |

**任务要求的“Count … all positive builder/trace/readback evidence”**：正证据仅 `BLAS build landed`（2/3/2）、`exact input GPU build recorded`（2/3/2）、`TLAS snapshot/copy`（16/15/4、16/15/4）与 `opaque snapshot`（1）；**trace/readback/query/hit 正证据全部为 0**；按任务规则必须记 `unproved`，并且“不得仅凭 CPU receipt 或 GPU prefix 判为 ready”，本报告未这样做（既无 GPU prefix 输出，也无 ready 判定）。

## 5. 画面取证（`screenshots/`）

`cap` 局沿 `cap6.py` 相同脚本路线（`LARP_CAPTURE` 每触发 4 帧 + 每触发一张桌面窗口抓图 1707×960 → 缩至 1600 宽 JPG 入包），共 18 张桌面抓图：

- `base-1.jpg`, `base-2.jpg`：门廊长椅人物 + 木屋立面/门牌（porch bench 基础机位）。
- `up-1.jpg`, `up-2.jpg`：仰视屋檐/立柱/天空。
- `down-1.jpg`：俯视（人物与地板）。
- `turn1-1/2`, `turn2-1/2`, `turn3-1/2`, `turn4-1/2`：向右 360° 四段环视——街道与车辆、停车场/拖车上的船、树木、电线与棕榈、建筑侧立面；不同视角亮度变化可见（`building brightness while turning` 部分覆盖）。
- `w1-1/2`, `w2-1/2`：两次前行至临水窗前——青绿水面、救生圈、花篮、烤架、栏杆、窗框；`window sill` 附近亮部可见。
- `back-1.jpg`：回望门廊/遮阳棚/立柱。

另外 `cap` 局场景帧（`LARP_CAPTURE` 原始 960×540 PNG，仅选 5 张转 JPG 入包，其余不入包）：`scene-base.jpg`、`scene-turn2.jpg`、`scene-w1.jpg`、`scene-w2.jpg`、`scene-back.jpg`。

**观察**：本组截图中未见明显黑地面、黑洞、几何撕裂或水面/天空异常色块；与旧基线（cf322eb/e4cf4fa）同机位观感一致（车辆/NPC/时间等随机因素不同）。**未到达**：室内床（`bed glow`）、雨/湿地面（`wet reflection`）、专门的黑地面检查位；`visual_targets` 仅部分覆盖，不能据此评价 BVH 画面质量。画面正确性不构成本轮判定依据。

## 6. 限制与风险

1. **并发第三方 GPU 计算负载全程在场**（脱敏，未触碰）：加载前 100% util/~240 W、世界内总显存 ~7.1–7.27 GB（游戏本地 ~6.4 GB + 第三方 ~860 MiB）。`e4cf4fa` 同样有第三方负载在场，但具体强度跨任务不可控——F-r1 18.29 vs E-r1 20.09 的差异**不能单独归因于候选代码**；绝对帧时间需在空闲 GPU 复核。
2. **冷启动异常**：`w0` +504.8 s 入世界，含 66.3 s 标题/加载帧冻结（`PipelineWait`，冷缓存管线构建）和世界内暖机 7.8 s 冻结；不影响计测窗口，但说明本候选在空缓存下冷启动很慢。
3. **r1 窗口前长帧**：3 条 327–892 ms hitch 位于入世界后的 45 s 暖机期（与 opaque snapshot/BLAS 落地同刻），窗口内无 hitch、max 61.23 ms。
4. **r1 窗口内 2 个异常短帧**（16.665/27.084 ms，t≈131.8 s），疑似 bench 计时断点，已保留并在分析中说明。
5. 正式计测仅 1 局；`w0`/`q1`/`cap` 仅作一致性、诊断与截图。
6. `LARP_CARD_TIMES=0` → 无卡侧分项；`LARP_PRIVATE_BVH_GPU_LOCALITY=1` 等与旧 C 的差异沿用任务 `C_env`，未改动。
7. 新 prefix 日志行 0 次输出：无法区分“条件未触发”还是“日志级别过滤”，故 prefix admitted/refused 计数只能记 0 观测。
8. 画面仅覆盖门廊—街道—临水窗路线；`bed glow`、`wet reflection` 未覆盖；无 Feng Shui check-point 回放（`mission case untested`）。
9. 未启用 DRED/GPU_TIMING、未强制原版 builder、未改 NoMesh 配置、未调 Codex、无 main/release/tag 改动、未下载存档/装 mod/改原存档。
10. 任务规则“若没有正 landed BLAS 就不要反复重跑 C”：本次 r1 虽出现 2 次零散 BLAS 落地，但无完整场景；未反复重跑 C（仅 1 局正式 r1 + 1 局短诊断 q1 + 1 局截图 cap + 1 局冷缓存 w0），并保留全部原因计数器与日志。

## 7. 文件清单（结果目录）

- `REPORT.md`（本文件）、`summary.json`、`STATUS.json`、`build-info.json`、`sha256.txt`
- `artifact/candidate-395b1d2/`：`candidate092.json`、`SHA256SUMS.txt`、`BUILD-ID.txt`、`DOWNLOAD.txt`
- `logs/get-runtimes.log`；`logs/F-{w0,r1,q1,cap}/`：`env.txt`、`out.txt`、`timeline.json`、`analysis.json`、`run.log`、`gpu-procs-redacted.txt`、`gpu.csv`、`bench-window.csv`、`bench.cpu.csv.gz`、`larp.log`、`larp.log.gz`
- `evidence/`：`key-lines.txt`、`analyze3.py.txt`、`deploy5.py.txt`、`run7.py.txt`、`capF.py.txt`、`fcount.py.txt`、`mkresults_f.py.txt`
- `screenshots/`：18 张桌面窗口图（1600 宽 JPG）+ 5 张场景帧（1600 宽 JPG）+ `README.md`
- 不入包：EXE/DLL/运行时/着色器包/缓存/完整存档/原始 1920×1080 PNG 大帧
