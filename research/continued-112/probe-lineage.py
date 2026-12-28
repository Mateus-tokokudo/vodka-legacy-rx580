#!/usr/bin/env python3
"""Local-only exact final-gather -> 34fb lineage audit; no raw uploads."""
import argparse, collections, json, pathlib, runpy, struct, hashlib, tempfile
audit = runpy.run_path(str(pathlib.Path(__file__).with_name('reflection-audit.py')))
audit['BPP'].update({42:4,62:1})
GATHER={'compute:2dc364df5d3278b8','compute:940c2635dc1312f4'}
TEMP='compute:34fb51b8a0312e82'
SHAPE=('resource','host','format','footprint','size','box','pitch','rows')
def plain_pixels(root,packs,c):
    raw=audit['image'](root,packs,c)
    w,h=c['box'][2:]; stride=c['pitch']; bpp=audit['BPP'][c['footprint']]
    return b''.join(raw[i*stride:i*stride+w*bpp] for i in range(h))
def read(root):
    root=root.resolve(); packs=audit['pack_index'](root); execs=[]; current=None
    for line in (root/'index.txt').read_text(encoding='utf-8',errors='strict').splitlines():
        m=audit['EXEC'].match(line)
        if m:
            ids=list(map(int,m.groups()[:7])); prog,cmd=m.groups()[7:]
            current=dict(id=ids[0],frame=ids[1],order=(ids[1],ids[2],ids[3],ids[5]),record_frame=ids[6],program=prog,copies=[])
            execs.append(current);continue
        m=audit['COPY'].match(line)
        if m and current is not None:
            g=m.groups()
            current['copies'].append(dict(outcome=g[0],role=g[1],place=g[2],resource=g[3],host=g[4],format=int(g[5]),footprint=int(g[6]),size=tuple(map(int,g[7:10])),box=tuple(map(int,g[10:14])),pitch=int(g[14]),rows=int(g[15])))
    return packs,sorted(execs,key=lambda e:e['order'])
def inspect(root):
    root=root.resolve();packs,execs=read(root); results=[];counts=collections.Counter()
    for e in execs:
        counts[e['program']]+=1
        if e['program']!=TEMP:continue
        for dst in (c for c in e['copies'] if c['role']=='in' and c['place'] in ('compute t1+11 srv','compute t1+15 srv')):
            candidates=[(p,c) for p in execs if p['frame']==e['frame'] and p['order']<e['order'] and p['program'] in GATHER for c in p['copies'] if c['role']=='out' and c['place'] in ('compute t1+12 uav','compute t1+13 uav','compute t1+14 uav','compute t1+15 uav') and all(c[k]==dst[k] for k in SHAPE)]
            row=dict(frame=e['frame'],reader=e['id'],reader_place=dst['place'],resource=dst['resource'],host=dst['host'],box=dst['box'],candidates=len(candidates),status='unverified')
            if len(candidates)!=1: results.append(row);continue
            p,c=candidates[0];row.update(writer=p['id'],writer_program=p['program'],writer_place=c['place'])
            try:
                a,b=plain_pixels(root,packs,c),plain_pixels(root,packs,dst)
                row['status']='identical_fresh_bytes' if a==b else 'different_fresh_bytes'
                row['writer_sha256']=hashlib.sha256(a).hexdigest();row['reader_sha256']=hashlib.sha256(b).hexdigest()
                before=[x for x in p['copies'] if x['role']=='in' and x['place']==c['place'] and all(x[k]==c[k] for k in SHAPE)]
                if len(before)==1:
                    try:
                        old=plain_pixels(root,packs,before[0]);step=audit['BPP'][c['footprint']]
                        row['writer_changed_pixels']=sum(old[i:i+step]!=a[i:i+step] for i in range(0,len(a),step))
                    except (ValueError,OSError,struct.error) as err:row['writer_before_reason']=str(err)

            except (ValueError,OSError,struct.error) as err:row['reason']=str(err)
            # Interpret the exact metadata layout only when format is verified R8_UINT.
            meta=[m for m in p['copies'] if m['role']=='out' and m['place']=='compute t1+11 uav' and m['footprint']==62 and m['format']==62 and m['size']==c['size'] and m['box']==c['box']]
            if len(meta)==1:
                try:
                    data=plain_pixels(root,packs,meta[0]);row['metadata_pixels']=len(data);row['no_probe_found_pixels']=sum(bool(v&128) for v in data);row['mean_bent_dot_code']=sum((v>>4)&7 for v in data)/len(data)
                except (ValueError,OSError,struct.error) as err:row['metadata_reason']=str(err)
            results.append(row)
    return dict(counts=dict(counts),links=results,boundary='unique same-frame recorded writer before reader; same resource/host/format/crop and fresh bytes required; not exhaustive alias or GPU completion proof; metadata only if verified R8_UINT')
def self_test():
    with tempfile.TemporaryDirectory() as d:
        root=pathlib.Path(d)
        def copy(name,role,place,fmt,resource,host,raw):
            hdr=(2,1,fmt,256,1)
            (root/name).write_bytes(b'PRB1'+struct.pack('<5I',*hdr)+raw+b'\0'*(256-len(raw)))
            return f'  copy file {name} role {role} place {place} resource {resource} host {host} format {fmt} footprint {fmt} size 2x1x1 box 0,0,2,1 pitch 256 rows 1 state 0x3\n'
        exec_line=lambda i,prog:f'exec {i} frame 1 submission 8 list-in-submission 0 list 9 pos {i} recorded-at-frame 1 program {prog} what dispatch 1x1x1\n'
        a=struct.pack('<2I',123,456);old=struct.pack('<2I',0,456)
        text=exec_line(1,'compute:2dc364df5d3278b8')+copy('pre.prb','in','compute t1+12 uav',26,'0x1','0x2',old)+copy('out.prb','out','compute t1+12 uav',26,'0x1','0x2',a)+copy('meta.prb','out','compute t1+11 uav',62,'0x3','0x4',bytes((128,112)))+exec_line(2,TEMP)+copy('in.prb','in','compute t1+11 srv',26,'0x1','0x2',a)
        (root/'index.txt').write_text(text)
        link=inspect(root)['links'][0]
        assert link['status']=='identical_fresh_bytes' and link['writer_changed_pixels']==1 and link['no_probe_found_pixels']==1
        (root/'index.txt').write_text(text.replace('file in.prb','same-as 1'))
        assert inspect(root)['links'][0]['status']=='unverified'
        (root/'index.txt').write_text(text.replace('host 0x2 format 26','host 0x9 format 26',1))
        assert 'writer_changed_pixels' not in inspect(root)['links'][0]
    print('PASS: exact write/read bytes, changed pixels, metadata fallback bit, reused and mismatched evidence rejected')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',nargs='?',type=pathlib.Path);p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test:self_test()
    elif a.folder:print(json.dumps(inspect(a.folder),indent=2))
    else:p.error('folder required')
