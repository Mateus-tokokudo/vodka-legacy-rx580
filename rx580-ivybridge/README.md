# RX 580 + Ivy Bridge (sem AVX2) no vodka-legacy

Alvo: Xeon E5-2650 v2 (Ivy Bridge, sem AVX2) + RX 580 2048SP 8 GB + 20 GB RAM.

- GPU: o vodka-legacy ja resolve (barriers legadas, mesh por compute, sem
  SV_Barycentrics, sem RT). Do Victory/Old Wolf entraram so as skip
  lists cosmeticas e a convencao de taxa (ver secao no fim); mod menu
  e framegen dele duplicariam o legacy.
- CPU: tradutor estatico em load-time AVX2/FMA/BMI/LZCNT/MOVBE -> AVX1
  (`ivy_bridge.rs` + `ivy_bridge_rewriter.rs` + `ud2_traps.rs`), credito
  unlarp-ivybridge/allydevs0, GPL-3.0. Build com `-C target-cpu=ivybridge`
  para o proprio binario nao conter AVX2.
- `profiles/rx580-2048sp-ivybridge.json`: referencia de settings/env.
- `tools/preflight.py`: checa perfil, RAM, AVX2, env do launcher e
  D3D12Core.dll sem executar o jogo. Falta de D3D12Core.dll = FALHA clara.

Workflow: `.github/workflows/build-windows-ivybridge.yml` builda o checkout
com target-cpu=ivybridge e publica o artefato `vodka-legacy-ivybridge-win64`.

## Tela preta no teste de 31/12/2026 (build a1fae49) — diagnostico

Menu carregou, entrou no jogo, tela preta, device removed 0x887A0006 apos
~14 min. O log mostra que NAO foi pipeline travada compilando:

- As 88491 pipelines da fila terminaram em ~2,5 min (`every queued one is
  made ... loaded_with_blob=2676 skipped_with_blob=85783`): o cache em disco
  + warm manifest ja funcionam, a maioria e pulada sem traduzir.
- Depois disso: 60 fps de present, mas so 1 draw/frame (depois 8-9),
  0,0 ms de GPU e `no second of it in the world` o tempo todo. O mundo
  nunca emitiu os draws dele.
- Causa provavel: `--stream-budget 1500`, abaixo do automatico (~2500 MB
  numa placa de 8 GB). O proprio log avisa: 227256 streamed loads recusados
  em 60 s, modelos/texturas faltando. A doc do upstream manda nao baixar
  abaixo do automatico (streaming faminto, menus travados, crash).
- Agravantes: `LARP_PRELOAD_THREADS=2` (sobrescreve o automatico de 6
  workers), `LARP_KEEP_DRAWN_PIPELINES=0` (default e 1) e FSR FG 2x ligado
  sem nada renderizando. `LARP_ON_DEMAND_PIPELINES` e
  `LARP_PIPELINE_ASYNC_GRAPHICS` nao existem neste build (no-op).

### Proximo teste (uma variavel de cada vez, nesta ordem)

1. `stream_budget = default` (ou 2500) no launcher/options.ini. Nada de 1500.
2. Tirar `LARP_PRELOAD_THREADS=2` (automatico) e `LARP_KEEP_DRAWN_PIPELINES=0`.
3. Frame generation desligado ate ver o mundo renderizar.
4. Nao apagar a pasta de cache entre rodadas: a 2a rodada reaproveita os
   blobs e o menu abre bem mais rapido.
5. Observar no log: draws/frame subindo de 1/8-9 para centenas, GPU ms
   acima de 0, e `session watch` saindo do `no second in the world`.
   Se ainda ficar preto com stream default, mandar o log: ai o proximo
   suspeito e o caminho legado/mesh, nao o perfil.

## Segundo teste 31/12/2026 (stream_budget=default) — nao era (so) o stream

Com `stream_budget=default` continuou 8-9 draws/frame, 0,0 ms GPU e
`no second of it in the world` ate o minuto 8, com texturas streaming
subindo (212 -> 460 MB). Ou seja, o stream budget nao era a causa unica.
O que o log novo mostra:

- 19x `host pipeline: refused error=0x80070057` — exatamente o sintoma
  que o PR upstream cgz12345/vodka-legacy#144 do lucabae corrige
  (sanitizar PSO hostil a Polaris: conservative raster, forced sample
  count, blend em formato nao-blendable, sampler aniso point-mip).
  Esse PR esta aberto e nao mergeado no upstream; aqui ele foi aplicado
  com credito ao lucabae (GPL-3.0, mesma licenca). No teste dele em
  RX 580 real: refused 49 -> 0, dropped draws do mundo 6575 -> 0.
- So no minuto ~8 o mundo comecou a emitir mesh
  (`mesh emulation runtime buffers ready ... batch=true`), e ai crashou:
  `a host command list did not close (0x80004005) ... mesh_used=true,
  mesh_flushes=6, mesh_batch=true, mesh_compact=false`, logo apos um
  `indirect execution: dropped stride=12 args=[[10, 0, 29998, 0]]`.
  Correcao aqui: no caminho de barriers legadas o batch de mesh agora
  vem desligado por padrao (caminho imediato, um draw por vez);
  `LARP_MESH_EMU_BATCH=1` forca de volta so para teste A/B.

Proximo teste: mergear, baixar artefato novo, manter stream default e
cache, FG desligado. Observar: `host pipeline: refused` perto de zero,
draws/frame saindo de 8-9, GPU ms acima de 0, session watch saindo do
`no second in the world`, e nenhum `did not close` quando o mesh acordar.
Se ainda ficar preto, mandar o log com DRED (ja ligado no perfil).

## Terceiro teste 31/12/2026 (build 6053240, PR #4) — 101 min de fila

O fix PSO funcionou (`host pipeline: refused` = 0) e o mesh batch ficou
desligado no legado sem precisar de env. Mas a sessao durou 101 min sem
entrar no mundo, e o log inteiro explica:

- Nao foi loading do mundo: foi a fila de 93.491 pipelines segurando o
  titulo no menu sem input (`holding_input`), compilando com so 2 workers.
  `LARP_PRELOAD_THREADS=2` vinha do `bin\launch.ps1` ANTIGO: o artefato
  so traz exe + shader-replace + esta pasta, e o perfil JSON nao e lido
  por ninguem. Sem a variavel, o automatico e 6 workers.
- O manifest quente nao pulou nada (`manifest_skipped=0`,
  `created_without_blob=64347`): a identidade dele inclui o hash do exe,
  entao cada build novo recompila a fila. Com 2 workers: 93 min.
- Fila vazia as 06:02 UTC, mundo comecou a carregar (streaming
  116 -> 422 MB, geometria 4 -> 292), mesh emu acordou 06:10:47 com
  `batch=false` e gravou mesh por ~43 s. Crash 06:11:30:
  `did not close 0x80004005, mesh_used=true, mesh_flushes=0,
  mesh_batch=false`. Ou seja, o imediato funciona na Polaris; um comando
  especifico novo na entrada do mundo foi rejeitado no Close().
- Descriptor heap capado: `missing_wide_variants=8` (pasta
  `bin\shader-replace` velha) forca o heap portatil de 606.782 slots;
  638.402 slots do titulo leem null.

Correcoes neste PR: guarda contra `DispatchMesh` nativo direto no
legado (o PR #4 so guardava o ExecuteIndirect; pipeline mesh sem
emulacao caia no nativo, que a Polaris rejeita no Close), close trace
ligado por padrao no caminho legado, `user.ps1` na raiz do artefato
com o bloco de ambiente e as linhas para apagar do launch.ps1 antigo.

Proximo teste, tudo de uma vez (qualquer mudanca recompila a fila):
aplicar o user.ps1 no launch.ps1 depois da limpeza de LARP_*,
substituir `bin\shader-replace` pela pasta do artefato, FG desligado.
Observar: `workers=6`, `missing_wide_variants=0`, fila em dezenas de
minutos (nao 93), e se crashar no mesh, as ultimas linhas do close
trace nomeando o comando.

## Teste 31/12/2026 (build 5c13f1b): renderizou, depois TDR

O mundo renderizou pela primeira vez no Xeon + RX 580 2048SP:
draws 8-9 -> 66 -> 5883/frame, GPU 221,9 ms/frame, 2,2 fps,
placa 64% ocupada, som presente. Cerca de 15-25 s de mundo e
device removed 0x887A0006 (TDR/comando invalido), 9 submissoes
a frente, 134 listas. Sem breadcrumbs: DRED estava desligado
(user.ps1 ainda nao aplicado; workers=2 e
missing_wide_variants=8 no log).

Correcoes neste PR: DRED forcado antes da criacao do device
(desligavel com LARP_D3D12_DRED=0) e ligado por padrao no
legado, para o proximo TDR nomear comando e endereco;
aliasing barriers legadas puladas por padrao
(LARP_LEGACY_ALIASING=1 volta); copias pequenas committed no
legado em vez de placed em heap compartilhado
(LARP_PACK_COPIES=1 volta); artefato com bin\larp.exe e
bin\shader-replace novos, para extrair por cima da pasta do
jogo e substituir os velhos nos caminhos do launch.ps1.

Proximo teste: extrair o artefato por cima da pasta do jogo,
aplicar o user.ps1, FG desligado, stream default. Observar:
workers=6, missing_wide_variants=0, tempo de mundo antes do
crash, e se cair, as linhas de DRED (breadcrumb + endereco).

## Performance (31/12/2026, cutscene 4-9 fps nativos, FG 11-12)

Gargalo medido nos logs: nao e resolucao (FSR ultra performance =
render ~432x240, tudo low). Na janela de mundo: 452 ms/frame com
221,9 ms de GPU (mesh emulation sem batching: ~16,7 mil dispatches
mesh/frame), 178 ms de residuo CPU/espera nao instrumentado,
copyback 27 ms para 0,3 MB (latencia de sincronizacao). VRAM
max ~4,8 GB de 7,4 GB de budget: nao e o teto.

Neste PR:
- Workers de pipeline: no caminho legado, pedido abaixo do
  automatico (launch.ps1 antigo forca 2) e elevado ao automatico
  (6 com 20 GB); KEEP_DRAWN_PIPELINES=0 idem ignorado no legado.
  LARP_RX580_CONFIG=0 desliga esses defaults para A/B.
- Fence do frame generation por evento em vez de polling de
  200 us (porte de lucabae, cgz12345/vodka-legacy#169, GPL-3.0;
  medido +7,4% com FG ligado em Ryzen 5 5500, nao e promessa aqui).
- LARP_LEGACY_MUL_ADD_ZERO=1 opt-in (lucabae #169, +4% medido
  empilhado; recompila shaders, 0*inf/NaN vira NaN).
- Piso de VRAM do shadow-slab do #169 NAO portado: nesta base o
  slab ja e incondicional, o ganho ja esta embutido.
- user.ps1: FG off ate fps estavel, texture_detail 2 niveis,
  frame_rate 30.

Proximo ganho grande, ainda nao feito: reativar mesh batching no
legado com seguranca (foi desligado apos crash na entrada do
mundo) e copyback assincrono.

## Transplante Victory/Old Wolf (skip groups + caminho quente)

Credito: listas de skip e convencao de taxa `%2`/`%4` do Victory/Old
Wolf (`bymsec/victory-rx580`, fork RX 580 do fork do Simo sobre o
VIctory do Marvisak), GPL-3.0, mesma licenca desta arvore. Os hashes
sao os mesmos 16 hex de BLAKE3 que o LARP loga, entao as listas
`rx580/skip/skip_*.txt` entraram 1:1, embutidas em
`larp/crates/larp-gpu/src/pipeline.rs`.

- `LARP_SKIP_GROUPS`: padrao DESLIGADO no codigo; ligado so no
  `user.ps1` (`safe`). Grupos embutidos (so cosmeticos): `ao`,
  `fogvol`, `cloudbake`, `farshadow`, `cableshadow`, `killfx`,
  `sptrace`, `sprays`, `probegather` (148 hashes unicos). FORA de
  proposito: `water` (quebrou missao no Victory), `shadow`,
  `bvhskin`, `probes`, `spfilter`, `spinject` — alimentam luz/logica,
  nao so visual. Sintaxe: `safe`, lista `ao,farshadow`, taxa
  `ao%2`/`cloudbake%4` (roda 1 frame em 2/4), `off` volta tudo.
- Skip permanente nao compila: nao entra na fila dos workers nem na
  lista do proximo start (unifica `LARP_LEAVE_OUT`, que virou o mesmo
  skip permanente; `LARP_SKIP_PIPELINES` idem, com `%n` opcional).
  Cada build novo recompila ~93 mil pipelines: grupo pulado e fila
  menor. Taxa `%2`/`%4` compila normal (roda alguns frames).
- Veredito cacheado na pipeline + HashMap: por comando e um load
  atomico, nao busca linear em `Vec<String>` por shader.
- Diagnostico fora do caminho quente: `dred_on()`/`close_trace`
  leem env uma vez (antes: por comando). `LARP_DRED_MARKERS` separa
  marker por comando das settings do DRED: no legado, breadcrumb e
  page-fault continuam forcados por padrao, marker vem DESLIGADO
  (`=1` liga na rodada de diagnostico). Close trace virou opt-in
  (`LARP_CLOSE_TRACE=1`), nao e mais implicado por legado/DRED.
  `user.ps1` de performance nao seta DEBUG/CLOSE_TRACE/DRED; bloco
  de diagnostico comentado no fim dele.
- `LARP_LEGACY_COPY_BATCH=1` (opt-in): lote de copy do caminho
  legado num unico `ExecuteCommandLists` (uma lista por run, na
  ordem), sem a enhanced barrier que o batch moderno usa.
- `LARP_TEXTURE_AT_CACHE`: padrao ligado no caminho legado
  (`=0` desliga p/ A/B); fora do legado continua opt-in.
- `LARP_MESH_FAST=1` (mesh-as-vertex) ja existia opt-in: nao foi
  duplicado, so entrou no roteiro A/B.
- NAO transplantado: heapfeed/async, mesh_packed, framegen do
  Victory, SIMD AVX2, byte-patch. Gargalo medido e mesh
  dispatch/CPU a 4-9 fps; nada aqui promete fps, so tira trabalho
  cosmetico e custo por comando — medir um por vez.

### Roteiro A/B (uma variavel por vez, mesma cena, anotar fps/log)

0. Baseline: `LARP_SKIP_GROUPS=off`, resto do `user.ps1` como esta.
1. `LARP_SKIP_GROUPS=safe` (conferir no log: linha "draws and
   dispatches left out", fila de pipelines menor, visual ok).
   Se algo sumir errado, bissecar grupo a grupo (`ao`, `fogvol`...).
2. `LARP_SKIP_SHADOW_MESH=far`.
3. LOD/cull nos settings do jogo (distancia/densidade), um por vez.
4. Mesh batch em degraus: `LARP_MESH_EMU_BATCH=1` com
   `LARP_MESH_EMU_BATCH_LIMIT=1`, depois 2, 4, 8. Batch ja crashou
   no legado (Close 0x80004005): se cair num degrau, voltar um.
5. `LARP_MESH_FAST=1`.
6. `LARP_LEGACY_COPY_BATCH=1`.
7. `LARP_TEXTURE_AT_CACHE=0` so para medir o cache (padrao ligado).
8. MVFG/FG so depois de fps nativo estavel.
Crash em qualquer passo: repetir so ele com o bloco de diagnostico
do `user.ps1` (DEBUG + CLOSE_TRACE + DRED_MARKERS) e mandar o log.

## Acontese AMD Legacy (analise 31/12/2026)

baianoleek2/acontese-amd-legacy (git.gtahub.st), GPL-3.0-or-later:
lancador Windows/Linux + motor da linhagem LarpCity/VIctory
adaptado a RX 580 2048SP, v1.20.0. Numeros deles (Ryzen 5 5500):
Linux/RADV 28,5-30 fps Balanceado 1080p; Windows driver AMD
~15 fps; Windows RADV 18,4 fps. Eles mesmos avisam: Xeon E5
antigo fica bem abaixo (GPU esperando CPU) e ReBAR desligado
custa ~2 fps. O motor completo so sai no ZIP de fontes de cada
release; no repo ficam lancador, patches graficos parciais
(render/FSR, mip bias, mesh pull, wave32) e patches RADV/vkd3d.

O que NAO transfere para ca: RADV ajustado (Linux/Vulkan; no
Windows e experimental e preso a um driver), F16/GCN float e
LEGACY_FORM=4 (tradutor de shader da linhagem deles, nao do
vodka-legacy), MESH_VS/MESH_IB/MESH_SOFT (mesh-as-vertex ja
existe aqui como LARP_MESH_FAST=1), SUBRENDER_ASYNC/EARLY
(aqui subrender ja vai ao maximo por padrao).

O que entrou neste PR, com credito ao Acontese AMD Legacy
(Equipe Acontese/baianoleek2, GPL-3.0):
- LARP_MIP_BIAS opt-in: offset somado ao LOD bias dos samplers
  com mip filter (positivo = mip mais grosso, menos banda e
  streaming, mais borrado). Na chave de cache de shader, entao
  mudar recompila. A/B '0.5' depois '1', uma variavel por vez.
- user.ps1: settings [untested] do modo Balanceado deles
  (grass_lod/object_detail_distance 0.5, small_cull_threshold 1)
  como A/B documentado, nao ligados por padrao.

Hipotese, nao promessa: mip bias ataca banda de textura, nao
o gargalo principal medido (mesh emulation sem batching +
espera de CPU). Se nao ganhar fps, fica desligado.
