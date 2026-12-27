import re,pathlib,subprocess,json,hashlib,sys
root=pathlib.Path(sys.argv[1]).resolve()
pattern=re.compile(r'^<<<<<<< HEAD\n(.*?)^\|\|\|\|\|\|\| [^\n]+\n(.*?)^=======\n(.*?)^>>>>>>> [^\n]+\n',re.M|re.S)
def rep(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a))
 return s.replace(a,b)
paths=['crates/larp-gpu/src/'+n for n in ['fgcar/mask.hlsl','fgcar/mask.rs','fgcar/mod.rs','fgcar/swap.rs','fsr.rs','fsrfg.rs','dlssfg.rs']]+['patches/'+n for n in ['README.md','fsr3-car-disocclusion.patch','fsr3-car-shadow.patch','fsr3-edge-fade.patch']]
result={}
for path in paths:
 p=root/path;old=p.read_text();s=old
 stages=subprocess.check_output(['git','-C',str(root),'ls-files','-u','--',path]).decode().splitlines()
 assert len(stages) in [2,3],path
 if '/fgcar/' in path or path.startswith('patches/'):
  # These four source files and three FSR SDK patches constitute one shader
  # protocol, including mask encoding, pass substitution and required dual
  # swap. Take that complete version rather than splice incompatible sides.
  data=subprocess.check_output(['git','-C',str(root),'show',':2:'+path])
  p.write_bytes(data);s=p.read_text()
  reason='Use the complete Continued FSR3 car/edge mask and pass patch protocol, which requires both compatible passes before marking a mask.'
 elif path.endswith('/fsr.rs'):
  def merge(a,b,c):
   if 'Context::new(None)' in a:return a.replace('Context::new(None)','Context::new(library, None)')
   if 'RUNNING.lock' in a:return c.replace('(Context { library, runtime: Some(Arc::new(Runtime { library, context: Mutex::new(context), history: Mutex::new(History::default()), max_render: title.max_render, max_upscale: title.max_upscale })) }, ffx::OK)','(Context::new(library, Some(Arc::new(Runtime { library, context: Mutex::new(context), history: Mutex::new(History::default()), max_render: title.max_render, max_upscale: title.max_upscale }))), ffx::OK)')
   if 'requested_reset' in a and 'let Some(runtime)' in c:return a+c
   if 'context.record' in a:return c.replace('title.reset != 0 || invalid_time','requested_reset || invalid_time').replace('let result = (status, reset);','if status == ffx::OK { ctx.recorded(); }\n                    let result = (status, reset);')
   raise ValueError(a[:100])
  s=pattern.sub(lambda m:merge(*m.groups()),s)
  s=rep(s,'fn new(runtime: Option<Arc<Runtime>>) -> Context {\n        Context { runtime,','fn new(library: ffx::Library, runtime: Option<Arc<Runtime>>) -> Context {\n        Context { library, runtime,')
  s=rep(s,'let ctx = Context::new(None);','let ctx = Context::new(ffx::Library::Amd, None);')
  reason='Keep exact per-library FSR runtime/history, dispatch validation and DittoSR; carry explicit reset until successful recording.'
 elif path.endswith('/fsrfg.rs'):
  def merge(a,b,c):
   if 'pub distortion:' in a:return c
   if 'let make = ||' in a:return '        let api = ffx::api_for(library).ok_or("no FidelityFX runtime")?;\n        if ffx::device_removed() { return Err("the host device is removed".into()); }\n'+a.replace('format: ffx::surface_format(format),','format: surface,')
   if 'let (made, swapped)' in a:return a.replace('filter(|_| wanted.any())','filter(|_| library == ffx::Library::Amd && wanted.any())').replace('ffx::provider(&mut handle).unwrap_or_else(|| "?".to_owned())','ffx::provider_for(library, &mut handle).unwrap_or_else(|| library.name().to_owned())')
   if 'swap::Outcome' in a:return a.replace('Ok(Context { handle,','Ok(Context { library, handle,')
   raise ValueError(a[:100])
  s=pattern.sub(lambda m:merge(*m.groups()),s)
  reason='Use new AMD-only coherent car pass hook with full Legacy backend selection, validated frame extents and HUD-less input. Never substitute AMD passes in DittoSR.'
 else:
  def merge(a,b,c):
   if 'fn take_old' in a:return a[:a.index('/// Inputs by title list')]+c
   if 'vectors_scale: sanitize_fg_scale' in a:return '        native_output: native.then_some(d.upscale),\n'+a.replace('vectors_size: if d.vectors_at_output { d.upscale } else { d.render },','vectors_size,')
   if 'fn sanitize_fg_jitter' in a:return a+c
   if 'fn car_field' in a:return c[:c.index('fn car_field')]+a
   if 'take_submitted()' in a:return a.replace('take_submitted()','take_current_inputs()')
   if 'let mut car = p.car.take()' in a:return c
   if 'let distortion = if feature.context' in a:return c
   if 'let frame = crate::fsrfg::Frame' in a:
    return c.replace('context.patched.disocclusion {\n                            let shadow = context.patched.interpolation && crate::fgcar::shadow_on();\n                            car_field(&mut car, &mut car_old, &mut car_table, list, &inputs, reset, shadow)','context.patched.car() {\n                            car_field(&mut car, &mut car_old, &mut car_table, list, &inputs, reset)')
   if 'p.retire(Box::new' in a:return c.replace('    p.car = car;\n','')
   raise ValueError(a[:100])
  s=pattern.sub(lambda m:merge(*m.groups()),s)
  s=rep(s,'    car: Option<crate::fgcar::mask::Mask>,\n    kept_failures: u32,\n    /// The player\'s car\'s marks for FSR frame generation ([`crate::fgcar`]).\n    car: Option<crate::fgcar::mask::Mask>,','    car: Option<crate::fgcar::mask::Mask>,\n    kept_failures: u32,')
  s=rep(s,'            car: None,\n            kept_failures: 0,\n            car: None,','            car: None,\n            kept_failures: 0,')
  # Fail closed on explicit reset instead of dropping a precise Legacy
  # history reset or a new epoch. Keep the cut detector to add resets.
  s=rep(s,'    asked && (frame > then.saturating_add(1) || is_camera_cut','    asked || (frame > then.saturating_add(1) || is_camera_cut')
  s=rep(s,'/// Whether frame generation takes the reset the title asked with its\n/// upscaler dispatch. The title asks one with most of its upscales, cut or\n/// not, so it stands only where a cut is not ruled out: no dispatch the\n/// frame before, a camera not known, or a cut since that dispatch. The\n/// upscaler itself still takes every reset the title asks.','/// Preserve an explicit title or Legacy temporal reset. Also reset when\n/// consecutive valid camera receipts prove a discontinuity or frame gap.\n/// Never suppress a reset simply because the camera looks similar.')
  s=rep(s,'fn the_titles_reset_stands_only_where_a_cut_is_not_ruled_out()','fn frame_generation_preserves_explicit_reset_and_adds_camera_cuts()')
  s=rep(s,'// The frame after, the camera a step on: dropped.\n        assert!(!kept_reset(true, Some((10, Some(at(0.0)))), 11, Some(at(0.5))));\n        // None where the title asked none, even across a cut.\n        assert!(!kept_reset(false, Some((10, Some(at(0.0)))), 11, Some(at(50.0))));','// An explicit reset survives even a small camera step.\n        assert!(kept_reset(true, Some((10, Some(at(0.0)))), 11, Some(at(0.5))));\n        assert!(!kept_reset(false, Some((10, Some(at(0.0)))), 11, Some(at(0.5))));\n        // A proven cut adds a reset even if the title omitted it.\n        assert!(kept_reset(false, Some((10, Some(at(0.0)))), 11, Some(at(50.0))));')
  reason='Keep epoch-stamped actual submitted inputs, reset propagation, native TAAU, MVFG and Ditto dispatch/retirement; retain upstream bounded copies, sanitizers and dual-pass car-mask protocol, do not suppress real history resets.'
 assert not re.search(r'^(<<<<<<<|=======|>>>>>>>|\|{7})',s,re.M),path
 if not ('/fgcar/' in path or path.startswith('patches/')):p.write_text(s,newline='\n')
 result[path]={'stage_entries':stages,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reason':reason}
 subprocess.check_call(['git','-C',str(root),'add','--',path])
expected=json.loads((pathlib.Path(__file__).resolve().parent/"resolutions-08.json").read_text())["resolutions"]
assert result==expected,"stage 08 output or path set changed"
print("merged FSR/Ditto/MVFG frame generation, epoch and coherent car shader protocol")
