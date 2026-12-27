import pathlib,sys,subprocess,hashlib,json
root=pathlib.Path(sys.argv[1]).resolve()
wrapper=pathlib.Path(sys.argv[2]).resolve() if len(sys.argv)>2 else pathlib.Path(__file__).resolve().parents[2]
result={}
def rep(s,a,b,n=1):
 assert s.count(a)==n,(a[:100],s.count(a))
 return s.replace(a,b)
files=['launcher/index.html','launcher/src/shell.ts','launcher/src/updates.ts','launcher/src-tauri/src/reports.rs','apps/larp/build.rs','crates/larp-game/Cargo.toml','crates/larp-hle/src/settings.rs','crates/larp-gpu/src/hdr.rs']
for path in files:
 p=root/path;old=p.read_bytes();s=old.decode()
 if path=='launcher/index.html':
  s=rep(s,'Vodka Continued','Vodka Legacy',2);reason='Label new fork accurately on title and boot splash.'
 elif path=='launcher/src/shell.ts':
  s=rep(s,'>Vodka Continued</b>','>Vodka Legacy</b>');reason='Use Legacy brand in visible launcher shell.'
 elif path=='launcher/src/updates.ts':
  s=rep(s,'rail.title = `Vodka Continued v${version} · ${label}`','rail.title = `Vodka Legacy v${version} · ${label}`');reason='Use Legacy name for manual version rail; preserve disabled updater behavior.'
 elif path.endswith('reports.rs'):
  s=rep(s,'/// Where the relay is. A build without it offers no reports at all.\nconst RELAY: Option<&str> = option_env!("VODKA_REPORT_URL");','/// Legacy has no authorized report relay. A foreign build environment\n/// must not silently route player diagnostics to the upstream service.\nconst RELAY: Option<&str> = None;')
  s=rep(s,'    #[test]\n    fn only_an_https_relay_without_a_sign_in_turns_reports_on()','    #[test]\n    fn independent_legacy_never_uses_a_foreign_report_relay() {\n        assert!(!available());\n        assert!(relay(RELAY).is_none());\n    }\n\n    #[test]\n    fn only_an_https_relay_without_a_sign_in_turns_reports_on()')
  reason='Disable foreign telemetry unconditionally; preserve local diagnostic and issue workflow.'
 elif path=='apps/larp/build.rs':
  s=rep(s,'("CompanyName", "Vodka Continued")','("CompanyName", "Vodka Legacy")')
  s=rep(s,'("FileDescription", "Vodka Continued")','("FileDescription", "Vodka Legacy (Continued development)")')
  s=rep(s,'("ProductName", "Vodka Continued")','("ProductName", "Vodka Legacy")')
  reason='Mark independent Windows executable without changing internal filename/provenance.'
 elif path=='crates/larp-game/Cargo.toml':
  s=rep(s,'[dependencies]\nmemchr.workspace = true','[dependencies]\ntracing.workspace = true\nmemchr.workspace = true')
  s=rep(s,'thiserror.workspace = true\ntracing.workspace = true\nlarp-loader.workspace = true','thiserror.workspace = true\nlarp-loader.workspace = true')
  reason='Fix actual portable larp-game compile: unconditional prompt diagnostics need tracing on all targets.'
 elif path=='crates/larp-hle/src/settings.rs':
  s=rep(s,'Target::HdrPaperWhite => nits_value(&text, 80.0, 500.0),','Target::HdrPaperWhite => larp_gpu::hdr::parse_paper_white(&text).map(f64::from),')
  anchor='        Target::HdrPaperWhite => larp_gpu::hdr::parse_paper_white(&text).map(f64::from),\n        Target::ColorFilter'
  s=rep(s,anchor,'        Target::ColorFilter')
  reason='Use one actual finite paper-white parser and retain the independent peak-nits setting, avoiding unreachable duplicate branch.'
 else:
  s=rep(s,'nits.is_finite().then(|| nits.clamp(80.0, 500.0))','nits.is_finite().then(|| nits.clamp(PAPER_WHITE_RANGE.0, PAPER_WHITE_RANGE.1))');reason='Use the single exact declared paper-white range.'
 p.write_text(s,newline='\n');subprocess.check_call(['git','-C',str(root),'add','--',path])
 result[path]={'before_sha256':hashlib.sha256(old).hexdigest(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reason':reason}
# Reuse the reviewed existing DXBC/PSV comparison functions. The script
# verifies every compiled pair plus the actual disassembly of all no-RT variants.
source=(wrapper/'tools/build-compact-views.py').read_text()
a=source.index('def dxbc_chunks(');b=source.index('def inventory(',a)
helpers=source[a:b]
path='tools/verify-continued-shaders.py';p=root/path;assert not p.exists()
s='''"""Verify actual Continued Legacy compiled shader variants, not source labels."""
import argparse
import pathlib
import re
import shutil
import struct
import subprocess
import os
import concurrent.futures

'''+helpers+'''
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=pathlib.Path, default=pathlib.Path("target/shader-replace"))
    parser.add_argument("--dxc")
    args=parser.parse_args()
    root=args.root.resolve()
    dxc=args.dxc or os.environ.get("DXC") or shutil.which("dxc")
    if not dxc and os.name=="nt":
        kits=pathlib.Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)"))/"Windows Kits/10/bin"
        found=sorted(kits.glob("*/x64/dxc.exe"))
        dxc=str(found[-1]) if found else None
    if not dxc:raise ValueError("DXC not found")
    pairs=[]
    for narrow,wide in (("", "heap-2097152"),("no-ray","no-ray/heap-2097152"),("no-ray64","no-ray64/heap-2097152"),("wave64","wave64/heap-2097152"),("nvidia-od","nvidia-od/heap-2097152")):
        left={p.name:p for p in (root/narrow).glob("*.dxil")}
        right={p.name:p for p in (root/wide).glob("*.dxil")}
        if not left or left.keys()!=right.keys():raise ValueError(f"mismatched layout members: {narrow}, {wide}")
        for name,p in sorted(left.items()):
            q=right[name]
            verify_pair(p.read_bytes(),q.read_bytes())
            pairs.append((p,q))
    all_dxil=set(root.rglob("*.dxil"))
    if all_dxil!={p for pair in pairs for p in pair}:raise ValueError("unmatched compiled shader")
    no_rt=[p for sub in ("no-ray","no-ray64") for p in (root/sub).rglob("*.dxil")]
    def validate(p):
        reply=subprocess.run([dxc,"-dumpbin",str(p)],capture_output=True,text=True,check=True)
        code=reply.stdout.lower()
        if any(marker in code for marker in ("dx.op.rayquery_","raytracingaccelerationstructure","dx.op.traceray")):
            raise ValueError(f"hardware RT in NoRT DXIL: {p}")
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(validate,no_rt))
    print(f"Verified {len(all_dxil)} DXIL containers, {len(pairs)} descriptor-layout pairs, {len(no_rt)} NoRT shader disassemblies.")

if __name__=="__main__":
    main()
'''
p.write_text(s,newline='\n');subprocess.check_call(['git','-C',str(root),'add','--',path])
result[path]={'before_sha256':None,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reason':'Add independently repeatable actual DXIL/PSV parity and no-hardware-RT disassembly validation for all compiled variants.'}
expected=json.loads((pathlib.Path(__file__).resolve().parent/"resolutions-12.json").read_text())["resolutions"]
assert result==expected,"stage 12 source changed"
print("verified Legacy identity, disabled foreign reports, fixed portable build, and shader binary gate")
