import pathlib,sys,subprocess,hashlib,json,gzip
root=pathlib.Path(sys.argv[1]).resolve()
wrapper=pathlib.Path(sys.argv[2]).resolve() if len(sys.argv)>2 else pathlib.Path(__file__).resolve().parents[2]
archive=wrapper/'research/private-bvh-aligned-admission/aligned-admission.patch.gz'
data=archive.read_bytes()
assert hashlib.sha256(data).hexdigest()=="224ffbee328dad7707de7df94205ab8b952852c67ee04f9cd54d1cd6c961f2bb"
patch=gzip.decompress(data);assert hashlib.sha256(patch).hexdigest()=="ebe10f938046ee0d97f5ab2d7170f46137961b33f4733f3cb50b29eda10babf7"
paths=['crates/larp-gpu/src/rt.rs','crates/larp-gpu/src/rt/private_gpu_inputs.rs']
before={path:hashlib.sha256((root/path).read_bytes()).hexdigest() for path in paths}
subprocess.run(['git','-C',str(root),'apply','--index','--check','-'],input=patch,check=True)
subprocess.run(['git','-C',str(root),'apply','--index','-'],input=patch,check=True)
result={path:{'before_sha256':before[path],'sha256':hashlib.sha256((root/path).read_bytes()).hexdigest(),'reason':'Carry exact latest vodka-dev 71b95e0 aligned index admission and real CPU/GPU input debit; no boundary bypass.'} for path in paths}
path='crates/larp-gpu/src/shadow.rs';p=root/path;old=p.read_bytes();s=old.decode()
a=s.index('    pub(crate) fn relay_merge(');b=s.index('    /// After [`Shadow::copy_back_with`]',a)
section=s[a:b]
assert section.count('        let mut runs = Vec::new();\n        merge_piece(now, held, title, 0, &mut runs);')==1
section=section.replace('        let mut runs = Vec::new();\n        merge_piece(now, held, title, 0, &mut runs);','        runs.clear();\n        merge_piece(now, held, title, 0, runs);').replace('store_runs(start + at, title, &runs, &mut failed)','store_runs(start + at, title, runs, &mut failed)')
s=s[:a]+section+s[b:];p.write_text(s,newline='\n')
subprocess.check_call(['git','-C',str(root),'add','--',path])
result[path]={'before_sha256':hashlib.sha256(old).hexdigest(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reason':'Use upstream caller-owned relay scan scratch buffer, keeping failed-write snapshot and range semantics unchanged.'}
for path in ['launcher/src-tauri/src/config.rs','launcher/src-tauri/src/main.rs']:
 p=root/path;old=p.read_bytes();s=old.decode()
 if path.endswith('/config.rs'):
  a=s.index('    fn saved_config_core_discovery_is_explicit_and_idempotent()');b=s.index('    #[test]',a+1)
  t=s[a:b]
  assert t.count('let bundled = beside.join("vodka.exe");')==1
  t=t.replace('let bundled = beside.join("vodka.exe");','let legacy = beside.join("vodka.exe");')
  t=t.replace('fs::write(&bundled,','fs::write(&legacy,')
  t=t.replace('        config.paths.larp_exe = bundled;','''        // Even a matching old-name file must not be auto-selected for the new layout.
        assert_eq!(Config::load_with_core_location(&base, Some(&beside)).unwrap(), config);
        assert_eq!(fs::read(&file).unwrap(), original);
        let bundled = beside.join("vodka-continued.exe");
        fs::write(&bundled, format!("MZ\\0VODKA-BUILD-ID:{};", env!("VODKA_BUILD_ID"))).unwrap();
        config.paths.larp_exe = bundled;''')
  s=s[:a]+t+s[b:]
  reason='Fix actual MSVC launcher failure: fixture uses Continued executable name; explicitly reject auto-discovery of old-name runtime even with a matching stamp.'
 else:
  a='    std::hint::black_box(BUILD_ID);\n    tauri::Builder::default()'
  assert s.count(a)==1
  s=s.replace(a,'''    std::hint::black_box(BUILD_ID);
    // Package provenance must survive dead-code elimination even when the
    // upstream updater and its release verification are deliberately disabled.
    std::hint::black_box(concat!("VODKA-CONTINUED-RELEASE:", env!("CARGO_PKG_VERSION"), ";"));
    std::hint::black_box(env!("VODKA_SHADER_PACK_ID"));
    tauri::Builder::default()''')
  reason='Retain exact package provenance markers in release builds even with foreign updater disabled.'
 p.write_text(s,newline='\n')
 subprocess.check_call(['git','-C',str(root),'add','--',path])
 result[path]={'before_sha256':hashlib.sha256(old).hexdigest(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reason':reason}

expected=json.loads((pathlib.Path(__file__).resolve().parent/"resolutions-11.json").read_text())["resolutions"]
assert result==expected,"stage 11 source changed"
print("integrated exact latest aligned BVH input, relay scratch, and native launcher regression fix")
