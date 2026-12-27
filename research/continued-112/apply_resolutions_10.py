import pathlib,sys,subprocess,hashlib,json,re
root=pathlib.Path(sys.argv[1]).resolve()
result={}
def rep(s,a,b,n=1):
 assert s.count(a)==n,(a[:120],s.count(a),n)
 return s.replace(a,b)
for path in ['crates/larp-gpu/src/lib.rs','crates/larp-gpu/src/pipeline/make.rs','crates/larp-gpu/src/mips/maintenance/tests.rs','crates/larp-gpu/src/draw.rs','crates/larp-gpu/src/host.rs']:
 p=root/path;old=p.read_bytes();s=old.decode()
 if path.endswith('/lib.rs'):
  s=rep(s,'pub mod xefg;\nmod fgcar;\nmod mvfg;','pub mod xefg;\nmod mvfg;')
  reason='Remove duplicated module declaration introduced by nonconflicting insertion.'
 elif path.endswith('pipeline/make.rs'):
  start='    /// The large-queue 30 s warning must carry the driver snapshot (#2774).\n    #[test]\n    fn large_queue_stall_warning_names_the_driver_calls() {'
  matches=[m.start() for m in re.finditer(re.escape(start),s)];assert len(matches)==2
  blocks=[]
  for a in matches:
   end=s.index('\n    #[test]\n',a+len(start));blocks.append(s[a:end])
  assert blocks[0]==blocks[1]
  a=matches[1];s=s[:a]+s[a+len(blocks[1])+1:]
  reason='Keep single identical driver-stall warning regression test.'
 elif path.endswith('maintenance/tests.rs'):
  s=rep(s,'let ranks = sparse_ranks(&heaps);','let rank = sparse_rank(&heaps);')
  s=rep(s,'ranks.get(&heap).copied()','rank(heap)')
  reason='Exercise the new collision-resolving sparse rank closure, preserving duplicate-first-rank oracle.'
 elif path.endswith('draw.rs'):
  s=rep(s,'return Ok(zeros(PromotedNull::Missed));','return zeros(PromotedNull::Missed);',2)
  reason='Propagate upload unavailability from bounded promoted constants rather than nesting Result.'
 else:
  s=rep(s,'deferred.gpu_writes[first..].iter()','deferred.gpu_writes.range(first..)')
  reason='Iterate actual VecDeque declared ranges without contiguous-slice assumptions; preserve clipping and receipt provenance.'
 p.write_text(s,newline='\n');subprocess.check_call(['git','-C',str(root),'add','--',path])
 result[path]={'before_sha256':hashlib.sha256(old).hexdigest(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reason':reason}
import difflib
legacy="13fa75c4ce758dba89eb3ddd9414afef2eae895e"
names=[x+".compute.hlsl" for x in ("002e93a6cc2aa355","07c93bfb77fecebb","0e64f14fae060d04","96ccb14ef981fd85","b1eb5db361c10621","c07823591d4c66c0","dbdbf36298727135")]
shaderroot=root/'shaders'
def record_path(p,old,reason):
 path=p.relative_to(root).as_posix()
 result[path]={'before_sha256':None if old is None else hashlib.sha256(old).hexdigest(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reason':reason}
 subprocess.check_call(['git','-C',str(root),'add','--',path])
for name in names:
 basepath='shaders/replace/'+name
 oldtext=subprocess.check_output(['git','-C',str(root),'show',legacy+':'+basepath]).decode()
 newtext=(root/basepath).read_text()
 a=oldtext.splitlines(keepends=True);b=newtext.splitlines(keepends=True)
 changes=[(tag,i,j,k,l) for tag,i,j,k,l in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if tag!='equal']
 assert changes and all(tag in ('insert','replace') for tag,_,_,_,_ in changes)
 for label in ('heap-2097152','no-ray','no-ray/heap-2097152'):
  p=shaderroot/'nomesh-variants'/label/name
  if not p.exists():continue
  original=p.read_bytes();text=original.decode()
  # Leave NoRT declarations and ray-body substitutes intact. Every narrow
  # packing hunk must match the existing variant exactly after remapping
  # only the fixed descriptor limit; no fuzzy application or broad copy.
  def adapt(value):
   return re.sub(r'\b999999([uU]?)\b',lambda m:'2097151'+m[1],value) if 'heap-2097152' in label else value
  for tag,i,j,k,l in changes:
   if tag=='insert':
    assert i>0
    # Use preceding and following unchanged line pair as unique anchor.
    before=adapt(a[i-1]);after=adapt(a[i]);anchor=before+after
    assert text.count(anchor)==1,(label,name,'insert',anchor[:80],text.count(anchor))
    text=text.replace(anchor,before+adapt(''.join(b[k:l]))+after,1)
   else:
    old=adapt(''.join(a[i:j]));new=adapt(''.join(b[k:l]))
    assert text.count(old)==1,(label,name,'replace',old[:100],text.count(old))
    text=text.replace(old,new,1)
  p.write_text(text,newline='\n')
  record_path(p,original,'Apply exact coherent local-shadow history encoding to existing NoMesh/NoRT shader variant, without changing its heap layout or ray admission.')
# Existing Wave64 wrappers include the updated ordinary no-ray shader.
for label in ('heap-2097152','no-ray','no-ray/heap-2097152'):
 p=shaderroot/'nomesh-variants'/label/'shadow_atlas_byte.hlsli'
 assert not p.exists()
 p.write_bytes((shaderroot/'replace'/'shadow_atlas_byte.hlsli').read_bytes())
 record_path(p,None,'Carry the identical upstream shadow-atlas encode/decode helper into every actual consumer variant.')
path='crates/larp-gpu/src/shader_replace.rs';p=root/path;old=p.read_bytes()
s=old.decode()
s=rep(s,'if key == LAMP_SHADOWS && smooth_shadows()','if key == LAMP_SHADOWS && larp_shader::emit::view_heap_limit() != 2_097_151 && smooth_shadows()')
p.write_text(s,newline='\n')
record_path(p,old,'Embedded smooth shader only has the standard descriptor layout; preserve validated wide base instead of allowing a wrong-layout selection.')

expected=json.loads((pathlib.Path(__file__).resolve().parent/"resolutions-10.json").read_text())["resolutions"]
assert result==expected,"stage 10 output or path set changed"
print("fixed actual Windows typecheck failures and propagated coherent shadow atlas encoding into NoRT variants")
