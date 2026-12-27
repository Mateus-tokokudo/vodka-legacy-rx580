import re,pathlib,subprocess,json,hashlib,sys
root=pathlib.Path(sys.argv[1]).resolve()
expected=json.loads((pathlib.Path(__file__).resolve().parent/"resolutions-04.json").read_text())["resolutions"]
pattern=re.compile(r'^<<<<<<< HEAD\n(.*?)^\|\|\|\|\|\|\| [^\n]+\n(.*?)^=======\n(.*?)^>>>>>>> [^\n]+\n',re.M|re.S)
def rep(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a))
 return s.replace(a,b)
path="crates/larp-gpu/src/host.rs";p=root/path;old=p.read_text()
stages=subprocess.check_output(["git","-C",str(root),"ls-files","-u","--",path]).decode().splitlines()
assert len(stages)==3
def merge(a,b,c):
 if "fgcar::prepare" in a:return c+a
 if "take_landed<T>" in a:
  extra=c[c.index("fn first_unconfirmed("):]
  extra=extra.replace("line: &[Option<(usize, u64)>]","line: impl IntoIterator<Item = Option<(usize, u64)>>").replace("line.iter().position","line.into_iter().position").replace("first_unconfirmed(&line,","first_unconfirmed(line,").replace("landable(&line,","landable(line,")
  return a+"}\n\n"+extra
 if "fn has_other_writer" in a:return a
 if "has_other_writer(by_copy" in a:return c
 if "if copies.has_run" in a:return a
 if "let Some(n) = landable" in a:
  return c.replace("landable(&fences, completed)","landable(fences.clone(), completed)").replace("first_unconfirmed(&fences, samples)","first_unconfirmed(fences.clone(), samples)")
 if "break Err(fences" in a:return c
 if "host.relay_land(&mut ready" in a:return a.replace("Err((queue, target))","Err(wait)")
 if "relay_declarations(flights.iter()" in a:return a
 if "drop(self.execute_late_group" in a:
  return c.replace("let sent = self.execute_late_group(lists, order, queue, after, begun);\n        if let Some(mut guard) = sent {\n            if let Some(started) = started {\n                self.settle(&mut guard, WHY_FENCE);\n                crate::bvh::note_native_submission_completed(started.elapsed().as_millis());\n            }\n        }","""let sent = self.execute_late_group(lists, order, queue, after, begun, strict);
        if let Some(started) = started {
            // The new line-limit path can release its submission lock
            // before a back-pressure wait. Reacquire only after that wait
            // so strict native geometry still reaches completion before
            // the title can recycle its original source allocations.
            let mut guard = sent.unwrap_or_else(|| SubmissionGuard::lock(&self.submitted));
            self.settle(&mut guard, WHY_FENCE);
            crate::bvh::note_native_submission_completed(started.elapsed().as_millis());
        }""")
 if "mod line_wait_lock_tests" in a:return a+c
 if "relay_wait(WHY_LIST_LIMIT" in a:return c.replace("WHY_MOST","WHY_LIST_LIMIT")
 raise ValueError("unknown host conflict "+a[:200])
s=pattern.sub(lambda m:merge(*m.groups()),old)
assert not re.search(r'^(<<<<<<<|=======|>>>>>>>|\|{7})',s,re.M)
dup="""fn touches_other(
    written: &[(usize, usize)],
    by_copy: &[(usize, usize, usize)],
    copy: usize,
    from: usize,
    to: usize,
) -> bool {
    touches(written, from, to)
        && by_copy
            .iter()
            .any(|&(owner, a, b)| owner != copy && a < to && b > from)
}

"""
s=rep(s,dup,"")
# The current code never mutates the iterator; clone only where the same
# independently tracked line must be inspected for removal diagnostics.
s=rep(s,"let mut fences = line.line.iter().map(|l|","let fences = line.line.iter().map(|l|")
p.write_text(s,newline="\n")
result={path:{"stage_entries":stages,"reason":"Preserve device capability selection, legacy barriers, exact invalidation and retirement receipts with Continued flight buffer reuse, early read scans, release-before-LineWait, and hold-freed tests. Strict native submit reacquires after back-pressure before settling. No ordinary hardware capability bypass.","sha256":hashlib.sha256(p.read_bytes()).hexdigest()}}
assert result==expected,"stage 04 output or path set changed"
subprocess.check_call(["git","-C",str(root),"add","--",path])
print("merged host capability, strict lifetime and new relay optimizations")
