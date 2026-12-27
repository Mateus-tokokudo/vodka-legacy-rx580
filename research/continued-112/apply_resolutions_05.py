import re,pathlib,subprocess,json,hashlib,sys
root=pathlib.Path(sys.argv[1]).resolve()
pattern=re.compile(r'^<<<<<<< HEAD\n(.*?)^\|\|\|\|\|\|\| [^\n]+\n(.*?)^=======\n(.*?)^>>>>>>> [^\n]+\n',re.M|re.S)
def rep(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a))
 return s.replace(a,b)
def segment(s,start,end):
 a=s.index(start);b=s.index(end,a);return s[a:b]
def side(path,n):return subprocess.check_output(['git','-C',str(root),'show',f':{n}:{path}']).decode()
result={}
for name in ['poolheap.rs','shader_replace.rs','shadow.rs','staging.rs']:
 path='crates/larp-gpu/src/'+name;p=root/path;old=p.read_text();s=old
 stages=subprocess.check_output(['git','-C',str(root),'ls-files','-u','--',path]).decode().splitlines();assert len(stages)==3
 if name=='poolheap.rs':
  def merge(a,b,c):
   if 'split_at_mut' in a:return a.replace('let conflict =','let incompatible =')
   if 'is_shoreline_float_pair' in a:return a
   if 'fn greedy_offset' in a or 'fn common_spans_count' in a:return a+c
   raise ValueError(a[:100])
  s=pattern.sub(lambda m:merge(*m.groups()),s)
  reason='Keep upstream sorted span scan and aligned-end allocator, exact Legacy overlap and shoreline isolation, diagnostic candidate and both test suites.'
 elif name=='shader_replace.rs':
  def merge(a,b,c):
   assert 'Replacements {' in a and 'smooth: OnceLock::new()' in a and 'bundled' in c
   return a.replace('Replacements {','Replacements { '+('bundled,' if a.lstrip().startswith('Ok(Replacements') else 'bundled: false,'),1)
  s=pattern.sub(lambda m:merge(*m.groups()),s)
  s=s.replace('shadow_od: OnceLock::new() };','shadow_od: OnceLock::new(), smooth: OnceLock::new() };')
  reason='Preserve upstream smoothing selection plus Legacy bundled shader hash and no-RT variant policy.'
 elif name=='shadow.rs':
  # Replace the entire mutually modified run-scanner/test region coherently,
  # not isolated conflict hunks whose surrounding clean merges interleave two algorithms.
  anchor='// Visit the maximal runs of differing bytes in order.'
  end='/// Host copies alive (also those only a list, a descriptor pass or a'
  a=s.index('<<<<<<< HEAD\n'+anchor);b=s.index(end,a)
  scanner=segment(side(path,2),anchor,end)
  s=s[:a]+scanner+s[b:]
  # Use upstream early-stop visitor, explicitly unlock the pool before clear/allocation,
  # and retire only actual Arc values (the merged collection has no Option elements).
  def merge(a,b,c):
   if 'visit_changed_runs(now, was' in a or 'true\n    });' in a:return a
   if 'let Some(i) = fit' in a:return c
   if 'retire_copy(shadow)' in a:return '    for shadow in gone {\n        retire_copy(shadow);\n'
   raise ValueError(a[:100])
  s=pattern.sub(lambda m:merge(*m.groups()),s)
  reason='Use complete Continued budget-limited AVX2/portable snapshot scanner and tests, preserve bounded Legacy snapshot memory and actual retired resources.'
 else:
  def merge(a,b,c):
   if 'fn expired' in a:return '    fn expired(&mut self, finished: u64, now: u64, idle_ms: u64) -> bool {\n        if !self.reusable(finished) {\n            self.idle_since = None;\n            return false;\n        }\n        now.saturating_sub(*self.idle_since.get_or_insert(now)) >= idle_ms\n'
   if 'fn trim_idle' in a:return a+'' # add explicit pressure alias below
   return a
  # trim algorithm and tests from upstream, preserve explicit Legacy caller and
  # resets of idle timestamps; retain pressure-specific spare release only.
  s=pattern.sub(lambda m:merge(*m.groups()),s)
  s=rep(s,'    fn trim_idle(&mut self, finished: u64, now: u64, low_ram: bool) -> Vec<B> {','    pub(crate) fn trim_with_pressure(&mut self, finished: u64, now: u64, pressure: bool) -> Vec<B> {\n        self.trim_inner(finished, now, pressure || crate::heaps::low_ram(), pressure)\n    }\n\n    fn trim_idle(&mut self, finished: u64, now: u64, low_ram: bool) -> Vec<B> {')
  s=rep(s,'    fn trim_idle(&mut self, finished: u64, now: u64, low_ram: bool) -> Vec<B> {\n        let mut idle', '    fn trim_idle(&mut self, finished: u64, now: u64, low_ram: bool) -> Vec<B> {\n        self.trim_inner(finished, now, low_ram, false)\n    }\n\n    fn trim_inner(&mut self, finished: u64, now: u64, low_ram: bool, release_spares: bool) -> Vec<B> {\n        let mut idle')
  s=rep(s,'            } else if idle < MAX_IDLE_ARENAS && !arena.usage.expired(finished, now, IDLE_MS) {','            } else if !release_spares && idle < MAX_IDLE_ARENAS && !arena.usage.expired(finished, now, IDLE_MS) {')
  s=s.replace('usage.expired(2, IDLE_MS)','usage.expired(2, IDLE_MS, IDLE_MS)').replace('usage.expired(3, IDLE_MS)','usage.expired(3, IDLE_MS, IDLE_MS)').replace('usage.expired(3, 2 * IDLE_MS)','usage.expired(3, 2 * IDLE_MS, IDLE_MS)')
  # Adapt Legacy pressure test to explicit new continuous current-idle grace.
  a=s.index('    fn pressure_trim_releases_current_only_after_all_work_and_idle_grace()');b=s.index('    #[test]',a)
  t=s[a:b].replace('staging.trim_with_pressure','staging.trim_idle').replace('2 * IDLE_MS - 1','IDLE_MS + CURRENT_IDLE_MS - 1').replace('2 * IDLE_MS, false','IDLE_MS + CURRENT_IDLE_MS, false').replace('assert_eq!(staging.trim_idle(10, 2 * IDLE_MS, true), vec![7]);','assert!(staging.trim_idle(10, IDLE_MS + CURRENT_IDLE_MS, true).is_empty());\n        assert_eq!(staging.trim_idle(10, IDLE_MS + 2 * CURRENT_IDLE_MS, true), vec![7]);')
  t=t.replace('            name: "test upload",','            small_dedicated: 0,\n            name: "test upload",')
  s=s[:a]+t+s[b:]
  reason='Keep upstream separate current and spare idle grace, reset on unfinished use or lack of pressure; preserve explicit Legacy GPU pressure and early spare reclamation, never recycle in-flight arenas.'
 assert not re.search(r'^(<<<<<<<|=======|>>>>>>>|\|{7})',s,re.M),name
 p.write_text(s,newline='\n')
 result[path]={'stage_entries':stages,'reason':reason,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
 subprocess.check_call(['git','-C',str(root),'add','--',path])
expected=json.loads((pathlib.Path(__file__).resolve().parent/"resolutions-05.json").read_text())["resolutions"]
assert result==expected,"stage 05 output or path set changed"
print("merged pool allocator, shader selection, card snapshot and upload pressure")
