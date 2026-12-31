# RX 580 + Ivy Bridge (sem AVX2) no vodka-legacy

Alvo: Xeon E5-2650 v2 (Ivy Bridge, sem AVX2) + RX 580 2048SP 8 GB + 20 GB RAM.

- GPU: o vodka-legacy ja resolve (barriers legadas, mesh por compute, sem
  SV_Barycentrics, sem RT). Nada do Victory foi transplantado aqui alem de
  perfil/preflight: mesh-as-vertex, skip lists e mod menu duplicariam o legacy.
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
