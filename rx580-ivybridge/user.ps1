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
# Diagnostico ate renderizar; tirar o DEBUG depois que o mundo abrir.
$env:LARP_CLOSE_TRACE = '1'
$env:LARP_D3D12_DEBUG = '1'
$env:LARP_D3D12_DRED = '1'
# Performance (31/12/2026): FG so depois de fps nativo estavel; ele e
# criado no primeiro present, entao ligar desde o inicio quando for usar.
$env:LARP_FRAME_GENERATION = 'off'
$env:LARP_TEXTURE_DETAIL = '2'
$env:LARP_FRAME_RATE = '30'
# Opt-in, recompila shaders: LARP_LEGACY_MUL_ADD_ZERO=1 (lucabae #169).
