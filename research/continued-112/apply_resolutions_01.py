import re, pathlib, subprocess, json, hashlib, sys
root=pathlib.Path(sys.argv[1]).resolve()
expected=json.loads((pathlib.Path(__file__).resolve().parent/"resolutions-01.json").read_text())["resolutions"]
pattern=re.compile(r'^<<<<<<< HEAD\n(.*?)^\|\|\|\|\|\|\| [^\n]+\n(.*?)^=======\n(.*?)^>>>>>>> [^\n]+\n',re.M|re.S)
resolved={}
def resolve(path, chooser, why):
 p=root/path
 old=p.read_text()
 stages=subprocess.check_output(["git","-C",str(root),"ls-files","-u","--",path]).decode().splitlines()
 assert stages and len(stages)==3,(path,stages)
 assert stages==expected[path]["stage_entries"], (path,"stage fingerprint mismatch")
 matches=list(pattern.finditer(old))
 assert len(matches)>0,path
 new=pattern.sub(lambda m:chooser(*m.groups()),old)
 assert not re.search(r'^(<<<<<<<|=======|>>>>>>>|\|{7})',new,re.M),path
 p.write_text(new,newline="\n")
 resolved[path]={"stage_entries":stages,"reason":why,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
resolve("crates/larp-core/src/policy.rs",lambda a,b,c:a,
 "Equivalent marker-only source safety policy on both sides; keep Continued documentation; code remains unchanged.")
resolve("crates/larp-gpu/src/lib.rs",lambda a,b,c:a+c,
 "Both Continued fgcar and Legacy MVFG modules must remain declared; underlying conflicting fgcar source is still pending.")
resolve("crates/larp-game/src/settings.rs",lambda a,b,c:c.replace("beside vodka.exe","beside the core executable"),
 "Preserve Legacy MVFG and DittoSR choices and restart notice, avoid an inconsistent executable name before packaging identity is settled.")
resolve("crates/larp-gpu/src/cardzones.rs",lambda a,b,c:a+c.split("\n",1)[1],
 "Keep Continued all-kinds CARD_TIMES switch and Legacy precise compute-dispatch diagnostics.")
resolve("crates/larp-gpu/src/vendor.rs",lambda a,b,c:c,
 "Keep proven Legacy NVIDIA/Wine compute run cap default and explicit override; auto-merged Continued hold-freed policy and new residency fields retained.")
resolve("crates/larp-gpu/src/list/thin.rs",lambda a,b,c:c.replace("self.has_work |= !is_pure_state_op(command[0]);","self.note(command[0]);"),
 "Keep exact ambient camera/native TAAU pipeline selection and new Continued title-memory placement/record notification.")
resolve("crates/larp-gpu/src/xess.rs",lambda a,b,c:a.replace("beside `vodka-continued.exe`,","beside the core executable,").replace("`vodka-continued.exe`'s own folder","the executable's own folder"),
 "Both conflicts are module documentation. Keep complete upstream SDK convention, avoid hardcoded executable identity; code merged unchanged.")
def blob(a,b,c):
 if "let (found, replace)" in a:
  return """    let cached = if super::make::compiler_guard::active() && forgotten(name) { Found::Absent } else { read(name) };
    let (found, replace) = match cached {
        Found::Blob(source) if matches!(&source, Blob::Disk(_)) && amd_stub_guard().is_some_and(|g| g.should_bypass(name, source.payload())) => {
            ("opt-in AMD small disk stub refresh".to_owned(), true)
        }
        Found::Blob(source) => {
            let blob = source.payload();
"""
 return """                super::make::compiler_guard::driver_load(name, || create(Attempt { name, cached: Some(blob) }))
"""
resolve("crates/larp-gpu/src/pipeline/blobs.rs",blob,
 "Adapt Legacy compiler-faulted cache bypass and AMD small-disk-stub guard to Continued's validated borrowed Blob payload, preserve new zero-copy disk path and first-load guard.")
p=root/"crates/larp-gpu/src/pipeline/blobs.rs";t=p.read_text();assert t.count("matches!(source, BlobSource::Disk)")==1;t=t.replace("matches!(source, BlobSource::Disk)","matches!(&source, Blob::Disk(_))");p.write_text(t,newline="\n");resolved["crates/larp-gpu/src/pipeline/blobs.rs"]["sha256"]=hashlib.sha256(p.read_bytes()).hexdigest()
# Locale conflicts are individual one-line string properties. Keep
# Continued values and append only Legacy keys/updates absent in base.
keypat=re.compile(r'^\s*("(?:[^"\\]|\\.)+")\s*:\s*("(?:[^"\\]|\\.)*"),\s*$')
def entries(part):
 result=[]
 for line in part.splitlines(keepends=True):
  if not line.strip():continue
  m=keypat.match(line.rstrip("\n"))
  assert m is not None,line
  result.append((json.loads(m[1]),json.loads(m[2]),line))
 return result
def locale(a,b,c):
 ours,base,theirs=map(entries,(a,b,c));oursmap={k:v for k,v,_ in ours};basemap={k:v for k,v,_ in base}
 extra=[]
 for k,v,line in theirs:
  if k in oursmap:
   if oursmap[k]!=v and basemap.get(k)!=v:
    raise ValueError(f"both changed locale key {k}")
   continue
  if basemap.get(k)==v:continue
  extra.append(line)
 return a+"".join(extra)
for p in sorted((root/"launcher/src/locales").glob("*.ts")):
 if "<<<<<<< HEAD" in p.read_text():
  resolve(str(p.relative_to(root)),locale,"Retain Continued locale keys and Legacy-only or changed strings; don't restore base-only deleted keys.")
  keys=[]
  for line in p.read_text().splitlines():
   m=keypat.match(line)
   if m:keys.append(json.loads(m[1]))
  assert len(keys)==len(set(keys)),p
# A resolver is accepted only if every staged input and the resulting
# source bytes equal the audited fingerprints. No fuzzy application.
assert resolved==expected, "resolution output or path set changed"
for p in resolved:
 subprocess.check_call(["git","-C",str(root),"add","--",p])
print("verified",len(resolved),"explicit conflict resolutions")
