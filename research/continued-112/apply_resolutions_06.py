import re,pathlib,subprocess,json,hashlib,sys
root=pathlib.Path(sys.argv[1]).resolve()
pattern=re.compile(r'^<<<<<<< HEAD\n(.*?)^\|\|\|\|\|\|\| [^\n]+\n(.*?)^=======\n(.*?)^>>>>>>> [^\n]+\n',re.M|re.S)
def rep(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a))
 return s.replace(a,b)
paths=['src-tauri/src/benchmark.rs','src-tauri/src/config.rs','src-tauri/src/diagnostics.rs','src-tauri/src/diagnostics/tests.rs','src-tauri/src/main.rs','src-tauri/src/pcsetup.rs','src-tauri/src/platform/linux/mod.rs','src-tauri/src/process/tests_contract.rs','src-tauri/src/profiles.rs','src-tauri/src/tests_contract.rs','src/pages/benchmark.ts','src/pages/benchmark/report.ts','src/pages/settings/sections.ts','tests/settings-sections.test.mjs']
result={}
for name in paths:
 path='launcher/'+name;p=root/path;old=p.read_text();s=old
 stages=subprocess.check_output(['git','-C',str(root),'ls-files','-u','--',path]).decode().splitlines();assert len(stages)==3
 def merge(a,b,c):
  if name in ['src-tauri/src/benchmark.rs','src-tauri/src/diagnostics/tests.rs','src-tauri/src/pcsetup.rs','src/pages/benchmark.ts']:return c
  if name=='src-tauri/src/config.rs':return a+c
  if name=='src-tauri/src/diagnostics.rs':
   if 'https://' in a:return c
   return a+c
  if name=='src-tauri/src/main.rs':
   if '"project"' in a:return '    ("project", "https://github.com/cgz12345/vodka-legacy"),\n'+c
   return c
  if name=='src-tauri/src/platform/linux/mod.rs':
   return a.replace('pub(crate) fn run_nvprofile_elevated(_: &Path, _: &Path) -> bool {',c.rstrip())
  if name=='src-tauri/src/process/tests_contract.rs':
   return a.replace('DSTORAGE_CACHE_GB DISPLAY','DSTORAGE_CACHE_GB DSTORAGE_MIN_FREE_MB DISPLAY').replace('HDR_PAPER_WHITE FRAME_RATE','HDR_PAPER_WHITE HDR_MAX_NITS FRAME_RATE')
  if name=='src-tauri/src/profiles.rs':
   if 'for key in' in a:return c.replace('"nvShaderHeapMib",','"nvShaderHeapMib", "customEnv", "renderer", "resizableBar",')
   return a+c
  if name=='src-tauri/src/tests_contract.rs':
   return c.replace('"gameDisplayName": ""','"gameDisplayName": "", "customEnv": ""')
  if name=='src/pages/benchmark/report.ts':
   return a.replace('    text(`P95','    const msLabel = (value: number | null) => fpsAt(value) == null ? "—" : `${locale.number(value!)} ms`\n    text(`P95',1).replace('${locale.number(p95)} ms','${msLabel(p95)}').replace('${locale.number(p99)} ms','${msLabel(p99)}').replace('Vodka Continued ${run.vodka}','Vodka Legacy ${run.vodka}')
  if name=='src/pages/settings/sections.ts':
   if 'Brightness and HDR' in a:return a.replace("'hdr_peak_brightness',","'hdr_peak_brightness', 'hdr_peak_nits',")
   if "'Memory'" in a:return a.replace("'dstorageCacheGb'","'dstorageCacheGb', 'dstorageMinFreeMb'")
   if "'Overrides'" in a:return a.replace("'customEnv',","'customEnv', 'nvShaderHeapMib',")
  if name=='tests/settings-sections.test.mjs':return a+c
  raise ValueError((name,a[:100]))
 s=pattern.sub(lambda m:merge(*m.groups()),s)
 assert not re.search(r'^(<<<<<<<|=======|>>>>>>>|\|{7})',s,re.M),name
 p.write_text(s,newline='\n')
 result[path]={'stage_entries':stages,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reason':{
 'src-tauri/src/benchmark.rs':'Keep verified bundled offline VIrage, no automatic runtime download.',
 'src-tauri/src/config.rs':'Preserve local machine renderer, BAR, custom environment and DirectStorage reserve, validate both.',
 'src-tauri/src/diagnostics.rs':'Route crash form to Legacy; combine runtime identity and Continued frame evidence without transmitting logs.',
 'src-tauri/src/diagnostics/tests.rs':'Verify Legacy issue form URL and field contract.',
 'src-tauri/src/main.rs':'Route project and release page to Legacy; retain disabled upstream update commands.',
 'src-tauri/src/pcsetup.rs':'Bind packaged launcher to exact resulting shader pack hash rather than stale upstream manifest.',
 'src-tauri/src/platform/linux/mod.rs':'Preserve Windows-only diagnostics stubs and actual Legacy profile-call signature.',
 'src-tauri/src/process/tests_contract.rs':'Check combined managed environment contract for stale flags.',
 'src-tauri/src/profiles.rs':'Do not exchange machine-specific launch options or custom environment through shared profiles.',
 'src-tauri/src/tests_contract.rs':'Check merged launcher defaults including no automatic MFG unlocker.',
 'src/pages/benchmark.ts':'Explain bundled benchmark extraction.',
 'src/pages/benchmark/report.ts':'Preserve new VRAM presentation, invalid percentile handling and Legacy attribution.',
 'src/pages/settings/sections.ts':'Expose all current HDR, reserve, BAR, and shader settings.',
 'tests/settings-sections.test.mjs':'Retain tests for both firmware BAR and DirectStorage reserve.'
 }[name]}
 subprocess.check_call(['git','-C',str(root),'add','--',path])
expected=json.loads((pathlib.Path(__file__).resolve().parent/"resolutions-06.json").read_text())["resolutions"]
assert result==expected,"stage 06 output or path set changed"
print("merged launcher diagnostics, settings, profile identity and bundled benchmark")
