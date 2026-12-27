import re,pathlib,subprocess,json,hashlib,sys
root=pathlib.Path(sys.argv[1]).resolve()
expected=json.loads((pathlib.Path(__file__).resolve().parent/"resolutions-03.json").read_text())["resolutions"]
pattern=re.compile(r'^<<<<<<< HEAD\n(.*?)^\|\|\|\|\|\|\| [^\n]+\n(.*?)^=======\n(.*?)^>>>>>>> [^\n]+\n',re.M|re.S)
resolved={}
def rep(s,a,b):
 assert s.count(a)==1,(a[:140],s.count(a))
 return s.replace(a,b)
def save(path,chooser,post,why):
 p=root/path;old=p.read_text();stages=subprocess.check_output(["git","-C",str(root),"ls-files","-u","--",path]).decode().splitlines()
 assert len(stages)==3 and pattern.search(old),path
 new=post(pattern.sub(lambda m:chooser(*m.groups()),old))
 assert not re.search(r'^(<<<<<<<|=======|>>>>>>>|\|{7})',new,re.M),path
 p.write_text(new,newline="\n")
 resolved[path]={"stage_entries":stages,"reason":why,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
def draw_merge(a,b,c):
 if "heap_tables:" in a and "mesh_emu_flush_gen" in c:
  return c.split("    /// The host list",1)[0]+a
 if "let (pso, first_bind)" in a:return c
 if "Only the need for these checks" in a:
  return """        // Only use the precomputed binding plan for the exact stock
        // stages/root. Lowered Mesh compute and unpack have distinct
        // descriptor consumers; derive their shape from the actual stages.
        let alternate_plan = (!std::ptr::eq(stages, &p.stages[..]) || root != p.root.as_raw() as usize)
            .then(|| crate::pipeline::host::BindingPlan::new(stages));
        let binding_plan = alternate_plan.as_ref().unwrap_or(&p.bindings);
        let list_ctx = self.list_context(list, binding_plan.view_heap);
        let mut hoisted_epochs = if binding_plan.epochs {
"""
 if "let bindings = p.bindings.stage" in a:
  return a.replace("p.bindings.stage","binding_plan.stage").replace("promoted_cache_on\n","promoted_cache_on && compute_title == compute_host\n")
 if "self.heap_tables[0] = (list_id" in a:
  return """        // Preserve the inexpensive heap lookup cache, but key the
        // readiness sweep by the actual table resource, not by the list
        // alone: changing from heap A to B must refresh B independently.
        let buffer = host.strides_buffer()?;
        self.heap_tables[0] = (list_id, self.heaps, gpu);
        if !list.first_use(buffer.as_raw() as usize) {
"""
 if "pub(crate) fn dispatch_mesh(" in a:
  return c.split("    /// Runs a mesh dispatch",1)[0]+a
 if "More than 65,535 groups" in a:
  return c.replace("            let Some(p)","""            if requested.1 != 1 || requested.2 != 1 {
                static SAID: std::sync::Once = std::sync::Once::new();
                SAID.call_once(|| tracing::warn!(?requested, "NoMesh direct 3D dispatch refused: original Y/Z coordinates are not implemented"));
                self.queried(list, false);
                DROPPED.fetch_add(1, Ordering::Relaxed);
                return;
            }
            let Some(p)""",1).replace("self.dispatch_mesh_emulated(list, p, x)","self.dispatch_mesh_emulated(list, p, requested.0)") + a
 if "copy_holding(address" in a:
  return """                // Descriptor metadata can exceed the live upload block.
                // Use the proved span for both snapshots and padded cache identity.
                let copy_len = u64::from(size).min(self.upload_block_left(address).unwrap_or(u64::MAX));
                if copy_len == 0 {
                    return zeros(PromotedNull::Described);
                }
                if crate::heapfeed::copy_holding(address, copy_len).is_some() {
                    let Some((gpu, steady)) = self.fed_srv_padded(list, (address, copy_len as u32, max_bytes), copy_len, need) else {
                        return Ok(zeros(PromotedNull::Missed));
                    };
                    *steady_out &= steady;
                    return Ok((gpu, 0));
                }
                if let Some(shadow) = self.promoted_constant_shadow(list, address, copy_len)? {
                    let gpu = list.card_srv_padded(shadow, address, copy_len, need).ok_or(UploadUnavailable)?;
"""
 if "self.fed_srv_padded(list, (at, len, max_bytes)" in a:return a
 if "fn back_return_keeps" in a:return a+c
 raise ValueError("unknown draw conflict "+a[:100])
def draw_post(s):
 s=rep(s,"self.bind_inner(list, p, p.bound_pso(token), &p.root, &p.stages, compute, compute)","let (pso, guard) = p.bound_pso(token);\n        self.bind_inner_guarded(list, p, pso, Some(guard), &p.root, &p.stages, compute, compute)")
 sig="""    #[allow(clippy::too_many_arguments)]
    fn bind_inner(
        &mut self,
        list: &HostList,
        p: &HostPipeline,
        pso: &ID3D12PipelineState,
        root_sig: &ID3D12RootSignature,
        stages: &[crate::pipeline::host::Stage],
        compute_title: bool,
        compute_host: bool,
    ) -> bool {"""
 guarded=sig.replace("fn bind_inner(","fn bind_inner_guarded(").replace("        root_sig:","        first_bind: Option<&crate::pipeline::host::FirstBind>,\n        root_sig:")
 s=rep(s,sig,sig+"""
        self.bind_inner_guarded(list, p, pso, None, root_sig, stages, compute_title, compute_host)
    }

"""+guarded)
 s=rep(s,"first_bind.run(pso.as_raw() as usize, &p.name, || unsafe { l.SetPipelineState(pso) })","""if let Some(guard) = first_bind {
                    guard.run(pso.as_raw() as usize, &p.name, || unsafe { l.SetPipelineState(pso) })
                } else {
                    p.first_bind.run(pso.as_raw() as usize, || unsafe { l.SetPipelineState(pso) })
                }""")
 s=rep(s,"if p.bindings.root_srvs {","if binding_plan.root_srvs {")
 s=rep(s,"if any_promoted_srvs {\n                        self.prepare_srv_cache(now.0, now.1, crate::descriptor::stage::buffer_seq());\n                    }\n                    if any_promoted_cbvs || any_promoted_srvs {\n                        self.prepare_cbv_cache(now.0, now.1, crate::descriptor::stage::buffer_seq());\n                    }","""if binding_plan.root_srvs {
                        self.prepare_srv_cache(now.0, now.1, crate::descriptor::stage::buffer_seq());
                    }
                    self.prepare_cbv_cache(now.0, now.1, crate::descriptor::stage::buffer_seq());
                    if let Some((_, _, heap_key, Some(_), list_id, live_serial)) = list_ctx {
                        self.staged_memo.sync(StagedScope {
                            heap_key, list_id, live_serial,
                            moved: crate::descriptor::stage::moved(),
                            seq: now.2,
                            published: crate::descriptor::stage::published(),
                        }, self.flags.carry_stream_isolate);
                    }""")
 return s
save("crates/larp-gpu/src/draw.rs",draw_merge,draw_post,"Retain stock and alternate exact binding plans, first-bind guard and root replays; per-heap readiness sweep, bounded real fed source, upstream native 3D plus explicit unsupported emulated Y/Z rather than claiming complete geometry.")
def list_merge(a,b,c):
 if "A title list written down" in a:return a
 if "Called on direct lists" in a:return a+"/// CPU-only bookkeeping may retain a deferred mesh batch.\n"
 if "fn recording_host<'a>" in a:return a.replace("fn recording_host<'a>","fn recording_host_no_flush<'a>")
 if "let mut remaining" in a:return c
 if "remaining.any" in a:return c
 if "s.dispatch_mesh(list, x, y, z)" in a:return a.replace("with_state(this,","super::with_state_mesh_emu(this,")
 if "s.dispatch_mesh(list, x, 1, 1)" in a:return a.replace("with_state(this,","super::with_state_mesh_emu(this,")
 raise ValueError("unknown list conflict "+a[:100])
def list_post(s):
 s=rep(s,"fn with_state_mesh_emu(this: This, f: impl FnOnce(&crate::host::HostList, &mut crate::draw::State)) {\n    let this = thin::for_external(this);","fn with_state_mesh_emu(this: This, f: impl FnOnce(&crate::host::HostList, &mut crate::draw::State)) {\n    let (this, _call) = thin::for_external(this);")
 s=rep(s,'assert!(no_flush.contains("thin::for_external(this)"));','assert!(no_flush.contains("thin::is_front(this)"));\n        assert!(!no_flush.contains("thin::for_external(this)"));')
 return s
save("crates/larp-gpu/src/list.rs",list_merge,list_post,"Maintain Continued external thin-list scoped guard and direct-only borrowed access, while retaining Legacy deferred Mesh batches, native 3D dimensions and linear recycle membership.")
path="crates/larp-gpu/src/pipeline/host.rs";p=root/path;old=p.read_bytes()
s=rep(old.decode(),"impl BindingPlan {\n    fn new(stages: &[Stage])","impl BindingPlan {\n    pub(crate) fn new(stages: &[Stage])")
p.write_text(s,newline="\n")
resolved[path]={"before_sha256":hashlib.sha256(old).hexdigest(),"reason":"Alternate emulated draw plans derive exact binding shape at the actual stage list.","sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
assert resolved==expected,"stage 03 output or path set changed"
for p in resolved:subprocess.check_call(["git","-C",str(root),"add","--",p])
print("resolved draw/list and semantic BindingPlan")
