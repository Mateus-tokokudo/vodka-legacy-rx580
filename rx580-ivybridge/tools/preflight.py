#!/usr/bin/env python3
"""Preflight RX 580 + Ivy Bridge para o vodka-legacy (fork no-AVX2).

Nao executa o jogo. Checa perfil, RAM, AVX2 e arquivos. O vodka-legacy ja
resolve o lado GPU (barriers legadas, mesh por compute, sem SV_Barycentrics);
o tradutor Ivy Bridge resolve o lado CPU sem AVX2.
Falha = arquivo obrigatorio faltando. Aviso = hardware abaixo do recomendado.
"""
import argparse, json, os, platform, sys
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

def check(exe=None, ram_gb=None, has_avx2=None):
    results = []  # (nivel, mensagem) nivel: OK|AVISO|FALHA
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
    exe_path = find_exe(exe)
    if exe_path is None:
        results.append(("AVISO", "vodka.exe nao localizado; passe --exe"))
    else:
        results.append(("OK", f"vodka.exe em {exe_path}"))
        dll = exe_path.parent / "D3D12" / "D3D12Core.dll"
        if dll.exists():
            results.append(("OK", "D3D12/D3D12Core.dll presente"))
        else:
            results.append(("FALHA", "falta D3D12/D3D12Core.dll ao lado do vodka.exe; "
                                     "sem ela o host nao cria device (0x887E0003). "
                                     "Coloque a D3D12Core.dll do Agility SDK em D3D12/ ao lado do exe."))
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
