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
- `tools/preflight.py`: checa perfil, RAM, AVX2 e D3D12Core.dll sem executar
  o jogo. Falta de D3D12Core.dll = FALHA clara.

Workflow: `ci/build-windows-ivybridge.yml` precisa ser movido para
`.github/workflows/` para rodar (o GitHub App nao escreve la). Ele builda o
checkout com target-cpu=ivybridge e publica o artefato
`vodka-legacy-ivybridge-win64`.
