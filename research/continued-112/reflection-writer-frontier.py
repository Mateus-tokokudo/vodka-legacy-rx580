#!/usr/bin/env python3
"""Local-only bind/colour frontier report. No network, no raw pixel output."""
import argparse
import collections
import json
import pathlib
import re
import runpy
import struct

audit=runpy.run_path(str(pathlib.Path(__file__).with_name('reflection-audit.py')))
BOUND=re.compile(r' ; writer-bound \[(.*?)\] resource (0x[0-9a-f]+) host (0x[0-9a-f]+)',re.I)
SPATIAL={'compute:63381c3250b287fa','compute:ff6fdf23ce0b9048'}
TEMPORAL='compute:71883e40620a567a'
SHAPE=('resource','host','format','footprint','size','box','pitch','rows')

def inspect(root):
    root=root.resolve(); packs=audit['pack_index'](root); execs=[]; current=None
    for n,line in enumerate((root/'index.txt').read_text(encoding='utf-8',errors='strict').splitlines(),1):
        m=audit['EXEC'].match(line)
        if m:
            ids=list(map(int,m.groups()[:7])); program,command=m.groups()[7:]
            current=dict(id=ids[0],order=(ids[1],ids[2],ids[3],ids[5]),line=n,program=program,
                         command=command,bindings=BOUND.findall(command),copies=[])
            execs.append(current);continue
        m=audit['COPY'].match(line)
        if m and current is not None:
            g=m.groups()
            current['copies'].append(dict(outcome=g[0],role=g[1],place=g[2],resource=g[3],host=g[4],
                format=int(g[5]),footprint=int(g[6]),size=tuple(map(int,g[7:10])),
                box=tuple(map(int,g[10:14])),pitch=int(g[14]),rows=int(g[15]),state=g[16]))
    execs.sort(key=lambda e:e['order'])
    targets=set()
    for e in execs:
        for c in e['copies']:
            if (e['program'] in SPATIAL and c['place']=='compute t1+9 uav' or
                e['program']==TEMPORAL and c['place']=='compute t1+13 srv') and c['format']==26:
                targets.add((c['resource'],c['host']))
    results=[]
    for e in execs:
        bindings=[(place,r,h) for place,r,h in e['bindings'] if (r,h) in targets]
        copies=[c for c in e['copies'] if (c['resource'],c['host']) in targets]
        if not bindings and not copies and not any(e['program']==f'clear:{r}' for r,_ in targets):
            continue
        row={k:e[k] for k in ('id','order','line','program','command')}
        row['bound_targets']=bindings
        row['copies']=[{k:c[k] for k in ('role','place','resource','host','outcome','size','box')} for c in copies]
        row['fresh_before_after']=[]
        for b in (c for c in copies if c['role']=='out'):
            matches=[a for a in copies if a['role']=='in' and all(a[k]==b[k] for k in SHAPE)]
            pair=dict(resource=b['resource'],host=b['host'],place=b['place'],status='unverified')
            if len(matches)==1:
                try:
                    pair.update(audit['compare'](root,packs,matches[0],b));pair['status']='fresh_pixel_comparison'
                except (ValueError,OSError,struct.error) as err:pair['reason']=str(err)
            else:pair['reason']='no unique before copy'
            row['fresh_before_after'].append(pair)
        results.append(row)
    return dict(targets=sorted(targets),matched_receipts=results,counts=dict(collections.Counter(e['program'] for e in results)),
                boundary='bindings and title-copy receipts are candidates only; order is submission/list/position, not GPU completion across queues; only fresh paired bytes prove local pixel changes; no exhaustive heap or layer writes')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=pathlib.Path);args=p.parse_args()
    print(json.dumps(inspect(args.folder),indent=2))
