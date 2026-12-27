import re,pathlib,subprocess,json,hashlib,sys
root=pathlib.Path(sys.argv[1]).resolve()
pattern=re.compile(r'^<<<<<<< HEAD\n(.*?)^\|\|\|\|\|\|\| [^\n]+\n(.*?)^=======\n(.*?)^>>>>>>> [^\n]+\n',re.M|re.S)
def rep(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a))
 return s.replace(a,b)
paths=['launcher/src-tauri/src/platform/mod.rs','launcher/src-tauri/src/platform/windows/checks.rs','launcher/src-tauri/src/updater.rs','launcher/src-tauri/src/updater/history.rs','launcher/src-tauri/src/updater/install.rs','launcher/src-tauri/tauri.conf.json','launcher/tests/localization.test.mjs','linux/package.py','linux/tests/test_package.py']
result={}
for path in paths:
 p=root/path;old=p.read_text();s=old
 stages=subprocess.check_output(['git','-C',str(root),'ls-files','-u','--',path]).decode().splitlines();assert len(stages)==3
 def merge(a,b,c):
  if path.endswith('platform/mod.rs'):return c.replace('vodka-win64.zip','vodka-continued-win64.zip')
  if path.endswith('windows/checks.rs'):return c
  if path.endswith('src/updater.rs'):
   if 'BUILD-ID.txt' in c:return c.replace('vodka.exe','vodka-continued.exe').replace('vodka-launcher.exe','vodka-continued-launcher.exe')
   return a
  if path.endswith('updater/history.rs'):return c.replace('eligible(fetch("?limit=100")?)','eligible(fetch("?limit=100")?, CURRENT_VERSION)')
  if path.endswith('updater/install.rs'):return c.replace('vodka.exe','vodka-continued.exe').replace('vodka-launcher.exe','vodka-continued-launcher.exe')
  if path.endswith('tauri.conf.json'):
   if 'productName' in a:return '  "productName": "Vodka Legacy",\n  "version": "1.1.2",\n  "identifier": "app.cgz12345.vodka-nomesh",\n'
   return '      "title": "Vodka Legacy (Continued development)",\n'
  if path.endswith('localization.test.mjs'):return '\n'.join(a.splitlines()[1:])+'\n'
  if path.startswith('linux/'):
   return c.replace('vodka.exe','vodka-continued.exe').replace('licenses/Archivo-OFL.txt','licenses/Outfit-OFL.txt')
  raise ValueError((path,a[:100]))
 s=pattern.sub(lambda m:merge(*m.groups()),s)
 if path.endswith('src/updater.rs'):
  s=rep(s,'    cmp::Ordering,','    cmp::Ordering,\n    collections::BTreeSet,')
  s=rep(s,'                (_, []) => crate::pcsetup::release_shader_name(name),','                (_, []) => crate::pcsetup::release_shader_name(name) || update_shader_name(name),')
  s=rep(s,'pub(crate) fn fetch_native(root: &Path, tell: &dyn Fn(u64, Option<u64>)) -> Result<()> {','pub(crate) fn fetch_native(root: &Path, tell: &dyn Fn(u64, Option<u64>)) -> Result<()> {\n    // This fork may not fetch the upstream native binary implicitly.\n    require_upstream_updates()?;')
 if path.endswith('updater/install.rs'):
  s=s.replace('"vodka.exe"','"vodka-continued.exe"').replace('missing vodka.exe','missing vodka-continued.exe').replace('missing vodka-launcher.exe','missing vodka-continued-launcher.exe')
 if path.endswith('tauri.conf.json'):
  s=rep(s,'"publisher": "Vodka Continued"','"publisher": "Vodka Legacy"')
 assert not re.search(r'^(<<<<<<<|=======|>>>>>>>|\|{7})',s,re.M),path
 p.write_text(s,newline='\n')
 result[path]={'stage_entries':stages,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reason':{
 'launcher/src-tauri/src/platform/mod.rs':'Disable automatic releases for this independent fork; use new upstream executable archive naming consistently.',
 'launcher/src-tauri/src/platform/windows/checks.rs':'Keep honest Legacy profile status without claiming actual heap size verified.',
 'launcher/src-tauri/src/updater.rs':'Combine strict release inventory and exact variant allowlist/pinned benchmark; block upstream native download as well as update or rollback.',
 'launcher/src-tauri/src/updater/history.rs':'Keep foreign update rejection and correct new history signature.',
 'launcher/src-tauri/src/updater/install.rs':'Verify exact build ID and shader fingerprint before moving files; retain continued executable layout.',
 'launcher/src-tauri/tauri.conf.json':'Keep Legacy application identity and Continued 1.1.2 schema/version without claiming a release.',
 'launcher/tests/localization.test.mjs':'Keep the exact new archive diagnostics and honest profile status contract.',
 'linux/package.py':'Include and verify actual build-ID metadata in both staging and archived bytes, with Continued executable and font license.',
 'linux/tests/test_package.py':'Maintain Linux archive build stamp rejection and updated executable layout.'
 }[path]}
 subprocess.check_call(['git','-C',str(root),'add','--',path])
path='launcher/src/locales/vi.ts';p=root/path
old=p.read_bytes();s=old.decode();lines=s.splitlines(keepends=True)
matches=[i for i,line in enumerate(lines) if 'MVFG (2x in this build), DittoSR' in line and 'beside vodka.exe' in line]
assert len(matches)==1
i=matches[0]
lines[i]=lines[i].replace('beside vodka.exe','beside the core executable').replace('cạnh vodka.exe','cạnh tệp thực thi chính')
p.write_text(''.join(lines),newline='\n')
result[path]={'before_sha256':hashlib.sha256(old).hexdigest(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reason':'Align exact Vietnamese lookup with the merged runtime frame generator description.'}
subprocess.check_call(['git','-C',str(root),'add','--',path])

expected=json.loads((pathlib.Path(__file__).resolve().parent/"resolutions-07.json").read_text())["resolutions"]
assert result==expected,"stage 07 output or path set changed"
print("merged manual release, launcher identity and exact archive verification")
