#!/usr/bin/env python3
"""Preflight RX 580 + Ivy Bridge para o vodka-legacy (fork no-AVX2).

Nao executa o jogo. Checa perfil, RAM, AVX2, env do launcher e arquivos.
Falha = arquivo obrigatorio faltando. Aviso = config abaixo do recomendado
(ex.: stream budget faminto, que deu tela preta no teste de 31/12/2026).
"""
import argparse, json, os, re, sys
from pathlib import Path

def find_exe(explicit=None):
    if explicit:
        return Path(explicit)
    here = Path(__file__).resolve()
    for cand in [here.parents[2] / "vodka.exe", here.parents[2] / "larp.exe",
                 here.parents[1] / "vodka.exe", Path.cwd() / "vodka.exe",
                 Path.cwd() / "larp.exe"]:
        if cand.exists():
            return cand
    return None

def check_env(env=None):
    env = os.environ if env is None else env
    out = []
    threads = env.get("LARP_PRELOAD_THREADS", "").strip()
    if threads.isdigit() and int(threads) <= 2:
        out.append(("AVISO", f"LARP_PRELOAD_THREADS={threads} sobrescreve o automatico "
                             "(6 workers com 20 GB); remova ou use 6"))
    if env.get("LARP_KEEP_DRAWN_PIPELINES", "").strip() in ("0", "off", "false", "no"):
        out.append(("AVISO", "LARP_KEEP_DRAWN_PIPELINES=0 desliga a residencia das "
                             "pipelines desenhadas; o default (1) e o recomendado"))
    for noop in ("LARP_ON_DEMAND_PIPELINES", "LARP_PIPELINE_ASYNC_GRAPHICS"):
        if noop in env:
            out.append(("AVISO", f"{noop} nao existe neste build (no-op); pode remover"))
    return out

def check_stream_budget(exe_path):
    """options.ini ao lado do exe / em Larp/: stream_budget < 2500 = faminto."""
    if exe_path is None:
        return []
    for cand in [exe_path.parent / "options.ini",
                 exe_path.parent / "Larp" / "options.ini"]:
        try:
            text = cand.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        m = re.search(r"stream_budget\s*=\s*(\d+)", text)
        if m and int(m.group(1)) < 2500:
            return [("AVISO", f"stream_budget={m.group(1)} em {cand.name} abaixo do "
                              "automatico (~2500 numa placa de 8 GB): streaming faminto, "
                              "tela preta. Use default ou 2500")]
    return []

def check(exe=None, ram_gb=None, has_avx2=None, env=None):
    results = []
    profile = Path(__file__).resolve().parents[1] / "profiles" / "rx580-2048sp-ivybridge.json"
    try:
        data = json.loads(profile.read_text(encoding="utf-8"))
        results.append(("OK", f"perfil {data['name']} valido"))
    except Exception as e:
        results.append(("FALHA", f"perfil invalido: {e}"))
    if ram_gb is None:
        try:
            ram_gb = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2**30
        except Exception:
            ram_gb = 0
    if ram_gb and ram_gb < 32:
        results.append(("AVISO", f"RAM {ram_gb:.0f} GB abaixo dos 32 GB praticos; pagefile em SSD mitiga"))
    elif ram_gb:
        results.append(("OK", f"RAM {ram_gb:.0f} GB"))
    if has_avx2 is False:
        results.append(("OK", "CPU sem AVX2: este fork tem tradutor AVX2->AVX1"))
    results += check_env(env)
    exe_path = find_exe(exe)
    if exe_path is None:
        results.append(("AVISO", "vodka.exe/larp.exe nao localizado; passe --exe"))
    else:
        results.append(("OK", f"exe em {exe_path}"))
        results += check_stream_budget(exe_path)
        dll = exe_path.parent / "D3D12" / "D3D12Core.dll"
        alt = exe_path.parent / "bin" / "D3D12" / "D3D12Core.dll"
        if dll.exists() or alt.exists():
            results.append(("OK", "D3D12Core.dll presente"))
        else:
            results.append(("FALHA", "falta D3D12/D3D12Core.dll ao lado do exe; "
                                     "sem ela o host nao cria device (0x887E0003)"))
    return results

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe")
    args = ap.parse_args(argv)
    results = check(exe=args.exe)
    for nivel, msg in results:
        print(f"[{nivel}] {msg}")
    falhas = sum(1 for n, _ in results if n == "FALHA")
    print(f"RESULTADO: {falhas} falha(s)")
    return 1 if falhas else 0

if __name__ == "__main__":
    sys.exit(main())
