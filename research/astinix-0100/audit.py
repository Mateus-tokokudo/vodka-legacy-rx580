import re,json,statistics,sys,hashlib,pathlib
for file in sys.argv[1:]:
 p=pathlib.Path(file); raw=p.read_bytes(); s=raw.decode('utf-8',errors='replace'); lines=s.splitlines();
 def quant(v):
  if not v:return None
  return dict(n=len(v),min=min(v),median=round(statistics.median(v),3),max=max(v),mean=round(statistics.mean(v),3))
 world=[]; memory=[]; fg=[]; hist=[]
 for line in lines:
  m=re.search(r'larp_gpu::host: ([\d.]+) fps, .*?([\d]+) draws/frame; dropped per frame: (\d+) without a host pipeline \((\d+) being made\), (\d+) indirect executions',line)
  if m:
   fps,draws,drop,comp,ind=m.groups()
   if int(draws)>=1000 and int(ind)>0:world.append((float(fps),int(draws),int(drop),int(comp)))
  if 'card memory summary' in line:
   fields={k:int(v) for k,v in re.findall(r'\b(card_mb|budget_mb|target_mb|budget_samples|over_target_samples|at_budget_samples|pc_ram_free_mb|level|waiting|compiling)=([0-9]+)',line)}
   if len(fields)>=7:memory.append(fields)
  if 'larp_gpu::xefg: XeSS frame generation:' in line and 'input_receipts=' in line:
   rates=re.search(r'([\d.]+) presents a second, ([\d.]+) pictures shown; between presents longest ([\d.]+) ms, (\d+) over 50 ms, (\d+) over 100 ms;',line)
   fields={k:int(v) for k,v in re.findall(r'\b(no_submission|explicit_missing|stale_epoch|output_mismatch|flags_mismatch|camera_unavailable|invalid_guides|enable_failed|tag_failed|accepted|history_reset|sdk_present_failed): (\d+)',line)}
   if rates and fields:fg.append((list(map(float,rates.groups())),fields))
  if 'upscaler temporal history resets' in line:
   fields={k:int(v) for k,v in re.findall(r'\b(dispatches|requested_or_invalid_time|initial_or_invalidated|frame_gap|output_changed|render_changed)=(\d+)',line)}
   if 'dispatches' in fields:hist.append(fields)
 validfg=[(r,f) for r,f in fg if f.get('accepted',0)>0 and f.get('no_submission',0)==0]
 counts=lambda seq,keys:{k:sum(f.get(k,0) for f in seq) for k in keys}
 out={'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'lines':len(lines),'world_windows':quant([x[0] for x in world]),'world_ready_windows':quant([x[0] for x in world if x[3]==0]),'world_compiling_windows':sum(x[3]>0 for x in world),'world_dropped_draw_windows':sum(x[2]>0 for x in world),'memory_windows':len(memory),'memory_mb':{k:quant([f[k] for f in memory if k in f]) for k in ['card_mb','budget_mb','target_mb','pc_ram_free_mb']},'memory_pressure_counts':counts(memory,['budget_samples','over_target_samples','at_budget_samples']),'FG_windows':len(fg),'FG_fully_accepted_windows':len(validfg),'FG_accepted_rates':{'real':quant([r[0] for r,f in validfg]),'shown':quant([r[1] for r,f in validfg]),'ratio':quant([r[1]/r[0] for r,f in validfg if r[0]>0]),'longest_ms':quant([r[2] for r,f in validfg]),'over50':sum(int(r[3]) for r,f in validfg),'over100':sum(int(r[4]) for r,f in validfg)},'FG_receipts':counts([f for r,f in fg],['no_submission','explicit_missing','stale_epoch','output_mismatch','flags_mismatch','camera_unavailable','invalid_guides','enable_failed','tag_failed','accepted','history_reset','sdk_present_failed']),'history_nonzero_windows':len(hist),'history_counts':counts(hist,['dispatches','requested_or_invalid_time','initial_or_invalidated','frame_gap','output_changed','render_changed']),'freezes':len([l for l in lines if 'freeze: frame' in l]),'stalls':len([l for l in lines if 'stall: no frame' in l])}
 print(json.dumps(out,indent=2))
