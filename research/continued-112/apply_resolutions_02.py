import re,pathlib,subprocess,json,hashlib,sys
root=pathlib.Path(sys.argv[1]).resolve()
expected=json.loads((pathlib.Path(__file__).resolve().parent/"resolutions-02.json").read_text())["resolutions"]
pattern=re.compile(r'^<<<<<<< HEAD\n(.*?)^\|\|\|\|\|\|\| [^\n]+\n(.*?)^=======\n(.*?)^>>>>>>> [^\n]+\n',re.M|re.S)
resolved={}
def save(path,chooser,post,why):
 p=root/path
 old=p.read_text()
 stages=subprocess.check_output(["git","-C",str(root),"ls-files","-u","--",path]).decode().splitlines()
 assert len(stages)==3,(path,stages)
 assert stages==expected[path]["stage_entries"], (path,"stage fingerprint mismatch")
 assert pattern.search(old),path
 new=post(pattern.sub(lambda m:chooser(*m.groups()),old))
 assert not re.search(r'^(<<<<<<<|=======|>>>>>>>|\|{7})',new,re.M),path
 p.write_text(new,newline="\n")
 resolved[path]={"stage_entries":stages,"reason":why,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
def ident(x):return x
def rep1(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b)
save("apps/larp/build.rs",lambda a,b,c:a+c,ident,"Both Continued executable icon/PGO and Legacy shared DXC selection must remain; package naming reviewed separately.")
def make(a,b,c):
 if "worker_makes(" in a:
  return c.replace("worker_makes(&job.p, asked, |p|","worker_makes(&job.p, asked, job.requested, |p|")
 if "in_world_requested_cap" in a:
  return c.replace("std::thread::available_parallelism()","larp_core::processors()")
 if "in_world_worker_cap" in a:return c
 return a
save("crates/larp-gpu/src/pipeline/make.rs",make,lambda s:rep1(s,"plan.in_world_limits(started, in_world_worker_cap(), in_world_requested_cap());","{ let (cap, requested) = in_world_caps_current(); plan.in_world_limits(started, cap, requested) };"),
 "Retain process-affinity-aware Continued CPU count, Legacy reserved requested worker and fault guard, and requested flag for cache publication.")
def manifest(a,b,c):
 if "LARP_NO_TEARING" in a:return a.replace('"LARP_NO_TEARING"','"LARP_DESC_STATS", "LARP_NO_TEARING"')
 return a.replace('"LARP_DRIVER_CORES"','"LARP_MESH_ARENA_BALANCED", "LARP_MESH_ARENA_PROBE", "LARP_DRIVER_CORES"')
save("crates/larp-gpu/src/pipeline/manifest.rs",manifest,ident,"Preserve both runtime-only setting test sets and upstream digest-based manifest identity.")
save("crates/larp-gpu/tests/v072_cache_compat.rs",lambda a,b,c:c,ident,
 "Keep exact old disk-format guards without asserting obsolete v0.7.2 translator hashes; new runtime manifest digest and package proof remain separate.")
save("crates/larp-gpu/src/mips/maintenance.rs",lambda a,b,c:a,ident,
 "Use upstream exact bitset sparse rank and fallback; same lookup semantics with no HashMap allocation per page.")
save("crates/larp-gpu/src/mips.rs",lambda a,b,c:c.replace("        self.trim_to_limit(frame);\n","")+a,ident,
 "Keep Legacy release burst cap and streaming receipt while retaining Continued outside-lock retire callback and heap hole credit.")
save("crates/larp-gpu/src/residency.rs",lambda a,b,c:c+"""
#[test]
fn either_switch_leaves_the_title_heap_at_the_default() {
    assert!(title_heap_wanted(true, true));
    assert!(!title_heap_wanted(true, false));
    assert!(!title_heap_wanted(false, true));
}
""",ident,
 "Legacy moved paging into residency/async_paging.rs; retain one implementation and add Continued priority policy and exact override test.")
def person(a,b,c):
 if "use std::sync" in a:
  return "use std::sync::Mutex;\nuse std::sync::atomic::{AtomicBool, AtomicU8, Ordering};\n\nuse crate::vehicle::Seat;\n"
 return c.replace("now, on())","now, on)")
save("crates/larp-hle/src/firstperson.rs",person,ident,"Use Continued vehicle-specific view decision and Legacy live-address-bound restore receipt.")
def first(a,b,c):
 if "pub(crate) first_bind" in a:return c
 return c.replace("built, indirect, raw,","built, indirect, bindings, raw,")
def first_post(s):
 s=rep1(s,"    primary_key:usize,\n    primary:FirstBind,","    primary_key:usize,\n    shaders:Arc<str>,\n    primary:FirstBind,")
 s=rep1(s,"    pub(crate) fn new(primary_key:usize,keys:impl IntoIterator<Item=usize>)->Self {\n        let mut others=Vec::new();","    pub(crate) fn new(primary_key:usize,keys:impl IntoIterator<Item=usize>)->Self {\n        Self::new_named(primary_key,keys,Arc::from(\"\"))\n    }\n    fn new_named(primary_key:usize,keys:impl IntoIterator<Item=usize>,shaders:Arc<str>)->Self {\n        let mut others=Vec::new();")
 s=rep1(s,"Self{primary_key,primary:FirstBind::default(),others:others.into_boxed_slice()}","Self{primary_key,shaders,primary:FirstBind::default(),others:others.into_boxed_slice()}")
 s=rep1(s,"token.run(key,bind)","token.run(key,&self.shaders,bind)")
 s=rep1(s,"FirstBind::default().run(key,bind)","FirstBind::default().run(key,&self.shaders,bind)")
 s=rep1(s,"first.run_if(||true,0x1000,||());","first.run_with(||FirstBindLock::PerPso,0x1000,\"\",||());")
 s=rep1(s,"queued.exact(0x2000).unwrap().run_if(||true,0x2000,||())","queued.exact(0x2000).unwrap().run_with(||FirstBindLock::PerPso,0x2000,\"\",||())")
 s=rep1(s,"FirstBindSet::new(primary,alternates[..count].iter().copied())","FirstBindSet::new_named(primary,alternates[..count].iter().copied(),built.name.clone())")
 s=rep1(s,"unwrap_or((&self.pso, &self.first_bind))","unwrap_or((&self.pso, &self.first_bind.primary))")
 return s
save("crates/larp-gpu/src/pipeline/host.rs",first,first_post,
 "Integrate Continued immutable binding plans and shared-shader first bind locking with Legacy per-native-PSO Arc set and alternate PSO lifetime; raw sibling keeps own guard.")
# Prebind was text-merged automatically, but its call must follow the
# retained immutable per-PSO set. This extra nonconflict edit is pinned too.
path="crates/larp-gpu/src/pipeline/make/prebind.rs"
p=root/path;old=p.read_bytes()
s=rep1(old.decode(),"p.first_bind.run(p.pso.as_raw() as usize, &p.name, ||","p.first_bind.run(p.pso.as_raw() as usize, ||")
p.write_text(s,newline="\n")
resolved[path]={"before_sha256":hashlib.sha256(old).hexdigest(),"reason":"Prebind uses the shared named FirstBindSet, which now owns the pipeline shader identity.","sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
# Persist the reviewed fingerprints before staging.
assert resolved==expected,"stage 02 output or path set changed"
for p in resolved:subprocess.check_call(["git","-C",str(root),"add","--",p])
print("resolved",len(resolved),"files including one semantic prebind adjustment")
