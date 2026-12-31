# RX 580 2048SP (Polaris) + Xeon Ivy Bridge sem AVX2 — ambiente do teste.
#
# COMO USAR (o perfil JSON sozinho nao e lido por ninguem):
# O pacote que o Mateus executa e series-s.cmd -> bin\launch.ps1, e esse
# script LIMPA as variaveis LARP_* herdadas antes de definir as dele.
# Entao este bloco precisa entrar no bin\launch.ps1 DEPOIS do bloco de
# limpeza (Get-ChildItem env:LARP_* | Remove-Item) e das definicoes
# padrao, substituindo as linhas antigas. Nao adianta setar no cmd.
#
# Linhas antigas para APAGAR do launch.ps1:
#   $env:LARP_PRELOAD_THREADS = '2'          # 2 workers = 93 min de fila de pipelines (31/12/2026)
#   $env:LARP_KEEP_DRAWN_PIPELINES = '0'     # o padrao e 1
#   $env:LARP_ON_DEMAND_PIPELINES = '1'      # nao existe neste build (no-op)
#   $env:LARP_PIPELINE_ASYNC_GRAPHICS = '1'  # nao existe neste build (no-op)
#   $env:LARP_CLOSE_TRACE = '1'              # diagnostico: fora do perfil de performance
#   $env:LARP_D3D12_DEBUG = '1'              # idem (debug layer custa fps)
#   $env:LARP_D3D12_DRED = '1'               # breadcrumb ja e padrao no legado; marker e opt-in
#
# Extraia o artefato POR CIMA da pasta do jogo: ele traz bin\larp.exe e
# bin\shader-replace novos, substituindo os velhos nos caminhos que o
# launch.ps1 ja usa. Com a shader-replace velha, missing_wide_variants=8
# e o heap de descriptors fica capado em 606782 slots (638402 leem null).
# Objetivo no log: missing_wide_variants=0 e workers=6.
#
# options.ini: stream_budget = default (nunca 1500).
# settings.ini: frame_generation desligado ate ver o mundo renderizar.

# Sem LARP_PRELOAD_THREADS: o automatico e 6 workers com 20 GB de RAM.
$env:LARP_KEEP_DRAWN_PIPELINES = '1'
$env:LARP_KEEP_WORLD_LOAD = '1'
$env:LARP_PIPELINE_WAIT_MS = '8'
$env:LARP_MESH_EMU_BATCH = '0'
# Skip groups do Victory/Old Wolf (bymsec/Simo/Marvisak, GPL-3.0): so os
# cosmeticos (ao,fogvol,cloudbake,farshadow,cableshadow,killfx,sptrace,
# sprays,probegather). Fora de proposito: water/shadow/bvhskin/probes/
# spfilter/spinject. Pipeline pulada permanente nem compila.
# A/B: baseline com 'off', depois 'safe'; grupo com taxa: 'ao%2' etc.
$env:LARP_SKIP_GROUPS = 'safe'
# Performance (31/12/2026): FG so depois de fps nativo estavel; ele e
# criado no primeiro present, entao ligar desde o inicio quando for usar.
$env:LARP_FRAME_GENERATION = 'off'
$env:LARP_TEXTURE_DETAIL = '2'
$env:LARP_FRAME_RATE = '30'
# Ja e padrao no caminho legado (nao precisa setar; =0 desliga p/ A/B):
#   LARP_TEXTURE_AT_CACHE (cache por thread do texture_at)
#   breadcrumb/page-fault do DRED (marker por comando NAO: ver abaixo)

# ---- A/B, UMA variavel por vez (descomentar uma, testar, anotar) ----
# 1) $env:LARP_SKIP_GROUPS = 'off'        # baseline sem skip
# 2) $env:LARP_SKIP_GROUPS = 'safe'       # skip cosmetico (acima)
# 3) $env:LARP_SKIP_SHADOW_MESH = 'far'   # corta cascata longe de sombra mesh
# 4) LOD/cull nos settings do jogo (distancia/densidade), um por vez
# 5) mesh batch em degraus (batch ja crashou no legado: subir devagar):
#    $env:LARP_MESH_EMU_BATCH = '1'; $env:LARP_MESH_EMU_BATCH_LIMIT = '1'
#    depois LIMIT '2', '4', '8' (um degrau por teste)
# 6) $env:LARP_MESH_FAST = '1'            # mesh-as-vertex ja existe, opt-in
# 7) $env:LARP_LEGACY_COPY_BATCH = '1'    # um ExecuteCommandLists por lote de copy
# 8) $env:LARP_TEXTURE_AT_CACHE = '0'     # so p/ medir o cache (padrao ligado)
# 9) MVFG/FG so depois de fps nativo estavel (settings.ini)
# 10) $env:LARP_MIP_BIAS = '0.5'         # mip mais grosso: menos banda/streaming,
#                                        # imagem mais borrada (Acontese AMD Legacy,
#                                        # GPL-3.0). Testar '0.5' e depois '1'.
#                                        # Recompila shaders (chave de cache).
# Opt-in, recompila shaders: LARP_LEGACY_MUL_ADD_ZERO=1 (lucabae #169).
#
# Settings do jogo (settings.ini, secao [untested]; valores do modo
# Balanceado/Seco do Acontese AMD Legacy p/ RX 580 2048SP, um por vez):
#   grass_lod = 0.5
#   object_detail_distance = 0.5
#   small_cull_threshold = 1
#   texture_streaming_quality = low
#   hair_gpu_memory_budget = low

# ---- Diagnostico (so na rodada de crash, NUNCA na de performance) ----
# $env:LARP_D3D12_DEBUG = '1'
# $env:LARP_CLOSE_TRACE = '1'   # nomeia o comando rejeitado no Close()
# $env:LARP_DRED_MARKERS = '1'  # marker por comando (breadcrumb ja vem)
# $env:LARP_D3D12_DRED = '1'    # forca DRED fora do caminho legado
