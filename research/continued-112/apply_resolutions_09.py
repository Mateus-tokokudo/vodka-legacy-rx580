import re,pathlib,subprocess,json,hashlib,sys
root=pathlib.Path(sys.argv[1]).resolve()
pattern=re.compile(r'^<<<<<<< HEAD\n(.*?)^\|\|\|\|\|\|\| [^\n]+\n(.*?)^=======\n(.*?)^>>>>>>> [^\n]+\n',re.M|re.S)
def rep(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a))
 return s.replace(a,b)
def side(path,n):return subprocess.check_output(['git','-C',str(root),'show',f':{n}:{path}']).decode()
result={}
paths=['AGENTS.md','CHANGELOG.md','README.md','crates/larp-gpu/build.rs','scripts/build-release.ps1','scripts/check.ps1','scripts/lib/Proof.psm1','scripts/tests/build-release.ps1']
for path in paths:
 p=root/path;old=p.read_text();s=old
 stages=subprocess.check_output(['git','-C',str(root),'ls-files','-u','--',path]).decode().splitlines();assert len(stages)==3
 if path=='README.md':
  s="""# Vodka Legacy — Continued 1.1.2 development migration

> [!WARNING]
> **Experimental source migration, not a stable release.** Do not install
> this candidate over a verified Legacy installation. No physical old-GPU
> gameplay or FPS improvement is established yet.

Based on [Vodka Continued 1.1.2](https://git.gtahub.st/ClemEsBot1/vodka-continued/src/tag/vodka-continued-1.1.2)
(commit `8d539d402e1c9d980677b20888ce91b287e6720b`) and the verified Legacy
0.9.2 source. Both histories and their contributor attribution are
retained. The project continues to target real Mesh emulation, legacy
resource barriers, software BVH and screen-space indirect lighting on
older cards, not a bypass of hardware capability requirements.

- The experimental native renderer is a separate hardware route; it
  still requires the appropriate hardware. It is not a NoMesh fallback.
- No upstream automatic update or native renderer download is permitted.
- Use the correct complete shader pack and matching launcher/runtime
  BUILD-ID. Test in an independent directory with independent caches.
- Community reports and contributions: [Legacy issues](https://github.com/cgz12345/vodka-legacy/issues).
- [Existing verified Legacy releases](https://github.com/cgz12345/vodka-legacy/releases)
  and [upstream settings guide](https://git.gtahub.st/ClemEsBot1/vodka-continued/src/branch/main/docs/vodka-guide.md).
- See CHANGELOG.md for upstream history and prior Legacy changes.

GPL-3.0-or-later. Original VODKA by skuza and contributors; Continued by
ClemEsBot1 and contributors; Legacy compatibility by its community.
"""
  reason='Clearly label independent unverified candidate; keep provenance, source attribution and the exact Legacy support/release paths.'
 elif path=='CHANGELOG.md':
  s=pattern.sub(lambda m:'## Continued 1.1.2 migration — development only\n\n- Carry Legacy NoMesh, NoDXR, compatibility and lighting work into the Continued base.\n- No release or physical GPU performance assertion.\n\n'+m.group(1)+'\n'+m.group(3),s)
  reason='Retain both upstream and Legacy changelogs, with an explicit non-release marker.'
 elif path=='AGENTS.md':
  s=pattern.sub(lambda m:m.group(1)+'\n'+m.group(3),s);reason='Retain relevant project documentation on both source histories without executing its instructions.'
 elif path=='crates/larp-gpu/build.rs':
  s=side(path,2)
  s=rep(s,'const PIPELINE_CODE: [&str; 25]','const PIPELINE_CODE: [&str; 34]')
  s=rep(s,'    "src/descriptor",','    "src/descriptor",\n    "src/draw.rs",\n    "src/host.rs",\n    "src/mesh_emu.rs",\n    "src/mesh_emu",\n    "src/meshdrain.rs",\n    "src/bvh.rs",\n    "src/bvh",\n    "src/ambient.rs",\n    "src/ambient_native_bvh.hlsl",')
  reason='Use coherent upstream checked SDK/patched passes and cache digest with all Legacy lowering/BVH/ambient sources; no network in build script.'
 elif path=='scripts/build-release.ps1':
  def merge(a,b,c):
   if '[string]$NativeBuild' in a:return a+c
   if '$remap = ' in a:return a.replace('target-cpu=x86-64-v3','target-cpu=$CpuBaseline').replace("'target-cpu=$CpuBaseline'",'"target-cpu=$CpuBaseline"')
   if '# Embed the web UI' in a or 'Assert-ReleaseMark' in a:return c
   if '& $exe shader-key' in a:return c.replace('vodka.exe','vodka-continued.exe')
   if '$rootFiles =' in a or 'Copy-Item -LiteralPath $exe' in a:return c.replace('vodka.exe','vodka-continued.exe').replace('vodka-launcher.exe','vodka-continued-launcher.exe')
   if '$nativePrograms' in a and '$virageCopies' in c:
    if '$entryNames' in a:return c.replace('vodka.exe','vodka-continued.exe').replace('vodka-launcher.exe','vodka-continued-launcher.exe').replace('@($virageCopies.Keys) +','@($virageCopies.Keys) + @($nativePrograms | ForEach-Object { "native/$_" }) +')
    return a.split('    # Updaters')[0]+c
   if 'opus-1.5.2' in a:return a
   if 'foreach ($name in $entryNames)' in a:return c.replace("foreach ($name in @('vodka.exe', 'vodka-launcher.exe')) {",'foreach ($name in $entryNames) {')
   raise ValueError(a[:100])
  s=pattern.sub(lambda m:merge(*m.groups()),s)
  # Legacy verification builds the launcher only after the final shader-pack
  # digest is known. Preserve the new relative debug-path remap and release mark.
  s=rep(s,'        CARGO_ENCODED_RUSTFLAGS = $null\n        CARGO_TARGET_DIR = $launcherTargetDir','        CARGO_ENCODED_RUSTFLAGS = (@(Get-PathRemapFlags) -join [char]31)\n        CARGO_TARGET_DIR = $launcherTargetDir')
  s=rep(s,"Assert-BuildId 'vodka-launcher.exe' $launcherBytes $buildId","Assert-BuildId 'vodka-continued-launcher.exe' $launcherBytes $buildId\nAssert-ReleaseMark $launcherBytes $version")
  # Native is independent and never built or added to the old-GPU package
  # implicitly. Explicitly supplied independent binaries retain notices.
  a=s.index("$nativePrograms = @('vodka-native.exe'");b=s.index("$package = 'vodka-continued-win64'",a)
  s=s[:a]+'''$nativePrograms = @()
$nativeOut = $null
if ($NativeBuild) {
    $nativePrograms = @('vodka-native.exe', 'hustler.exe', 'hustler_game.dll', 'shadermaker.exe', 'packtool.exe')
    $nativeOut = (Resolve-Path -LiteralPath $NativeBuild).ProviderPath
    foreach ($name in $nativePrograms) {
        if (-not (Test-Path -LiteralPath (Join-Path $nativeOut $name) -PathType Leaf)) {
            throw "Missing native program '$name' in '$nativeOut'."
        }
    }
}

'''+s[b:]
  s=rep(s,'# A release folder where someone installed runtimes or copied personal data is in use.','''if (-not $nativePrograms.Count) {
    foreach ($name in @($copies.Keys | Where-Object { $_ -like 'native/*' })) { $copies.Remove($name) }
}
# A release folder where someone installed runtimes or copied personal data is in use.''')
  reason='Keep x86-64 CPU baseline, exact shader pack/BUILD-ID/release marker and safe packaging; build launcher after pack fingerprint, preserve optional benchmark, native only explicitly supplied.'
 elif path=='scripts/check.ps1':
  def merge(a,b,c):
   if '.PARAMETER Hosted' in a:return a+c
   if '[switch]$Hosted' in a:return a.replace('[switch]$Hosted','[switch]$Hosted,\n    [switch]$GpuBatches')
   if '$skip =' in a:return a[:a.index('        Invoke-Check $cargo')]+c
   if '$runtimeFailures' in c:return c
   raise ValueError(a[:100])
  s=pattern.sub(lambda m:merge(*m.groups()),s)
  s=rep(s,'        Invoke-RuntimeCheck $cargo $coreTests','        Invoke-RuntimeCheck $cargo ($coreTests + $skip)')
  s=rep(s,"        Invoke-RuntimeCheck $cargo @('test', '--locked', '-p', 'larp-gpu', '--test', 'v072_cache_compat')","        $compat = @('test', '--locked', '-p', 'larp-gpu', '--test', 'v072_cache_compat')\n        if ($Hosted -or (-not $env:VODKA_SHADER_REPLACE_DIR -and -not (Test-Path -LiteralPath 'target/shader-replace'))) { $compat += @('--', '--skip', 'shipped_replacements') }\n        Invoke-RuntimeCheck $cargo $compat")
  reason='Retain isolated GPU batches, report all runtime failures, hosted WARP limitations and both stable cache and Legacy contract suites.'
 elif path=='scripts/lib/Proof.psm1':
  s=pattern.sub(lambda m:m.group(3).replace('vodka-win64.zip','vodka-continued-win64.zip').replace('VODKA-Setup.exe','Vodka-Continued-Setup.exe').replace('vodka-linux-x86_64.tar.gz','vodka-continued-linux-x86_64.tar.gz'),s)
  s=s.replace('z.read("vodka.exe")','z.read("vodka-continued.exe")')
  reason='Use exact package guard rather than loose archive membership and preserve new filenames.'
 elif path=='scripts/tests/build-release.ps1':
  def merge(a,b,c):
   if '$mark =' in a:return ''
   if '$remap =' in a:return a[:a.index("                    $expected =")]+'''                    $expected = '|' + ((@('-C', 'target-cpu=x86-64') + $remap + @('-C', "profile-use=$path")) -join [char]31)
                    if ($calls.Count -ne 1 -or $calls[0] -cne "+stable build --release --locked -p larp --target x86_64-pc-windows-msvc|$expected") {
                        throw "Unexpected Cargo calls: $calls"
                    }
'''
   raise ValueError(a[:100])
  s=pattern.sub(lambda m:merge(*m.groups()),s)
  s=rep(s,'"${id}VODKA-SHADER-PACK-SHA256:${hash};"','"${id}VODKA-CONTINUED-RELEASE:1.2.3;VODKA-SHADER-PACK-SHA256:${hash};"')
  reason='Keep exact shader digest release fixture and prove bad runtime stops before the launcher is compiled; expected old-CPU remap flags.'
 assert not re.search(r'^(<<<<<<<|=======|>>>>>>>|\|{7})',s,re.M),path
 p.write_text(s,newline='\n')
 result[path]={'stage_entries':stages,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reason':reason}
 subprocess.check_call(['git','-C',str(root),'add','--',path])
# Clean-merged verifier needs the same independent package contract.
for path in ['scripts/evidence/package_guard.py','scripts/evidence/test_package_guard.py']:
 p=root/path;old=p.read_bytes();s=old.decode()
 s=s.replace('vodka.exe','vodka-continued.exe').replace('vodka-launcher.exe','vodka-continued-launcher.exe').replace('Archivo-OFL.txt','Outfit-OFL.txt')
 if path.endswith('/package_guard.py'):
  s=rep(s,'    require({name for name in names if not name.startswith(ROOT)} == STATIC | TOOLS, "package allowlist")','''    payload = {name for name in names if not name.startswith(ROOT)}
    optional = (
        {"virage-v0.7.3.legacy1-win-x64.zip", "virage-v0.7.3.legacy1-source.zip"},
        {"native/" + name for name in ("vodka-native.exe", "hustler.exe", "hustler_game.dll", "shadermaker.exe", "packtool.exe", "README.md", "NOTICE.md", "CREDITS.md", "THIRD-PARTY-LICENSES.txt")},
    )
    expected = STATIC | TOOLS
    for group in optional:
        if payload & group:
            expected |= group
    require(payload == expected, "package allowlist")''')
 p.write_text(s,newline='\n')
 result[path]={'before_sha256':hashlib.sha256(old).hexdigest(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reason':'Keep exact matching runtime/launcher and allow only complete explicit optional Native/VIrage sets.'}
 subprocess.check_call(['git','-C',str(root),'add','--',path])
expected=json.loads((pathlib.Path(__file__).resolve().parent/"resolutions-09.json").read_text())["resolutions"]
assert result==expected,"stage 09 output or path set changed"
print("resolved final source, build, package and documentation conflicts")
