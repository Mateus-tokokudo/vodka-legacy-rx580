#!/usr/bin/env python3
"""Local-only analysis of exact passrec reflection captures, never uploads pixels.

Only pair copies with the same execution, title/host identity, format and crop.
A refusal, reused copy, missing packed bytes or unknown format is not evidence.
"""
import argparse, collections, hashlib, json, math, pathlib, re, struct, tempfile
EXEC=re.compile(r'^exec (\d+) frame (\d+) submission (\d+) list-in-submission (\d+) list (\d+) pos (\d+) recorded-at-frame (\d+) program (\S+) what (.*)$')
COPY=re.compile(r'^  copy (.*?) role (in|out|ambient) place (.*?) resource (0x[\da-f]+) host (0x[\da-f]+) format (\d+) footprint (\d+) size (\d+)x(\d+)x(\d+) box (\d+),(\d+),(\d+),(\d+) pitch (\d+) rows (\d+) state (0x[\da-f]+)$',re.I)
BPP={2:16,10:8,26:4,28:4}
MAX_BYTES=64<<20

def uf(v,m):
    exp,frac=v>>m,v&((1<<m)-1)
    if exp==31:return math.inf if frac==0 else math.nan
    return math.ldexp(frac/(1<<m),-14) if exp==0 else math.ldexp(1+frac/(1<<m),exp-15)

def rgb(row,i,fmt):
    if fmt==2:return struct.unpack_from('<3f',row,i)
    if fmt==10:return struct.unpack_from('<3e',row,i)
    if fmt==26:
        v,=struct.unpack_from('<I',row,i);return uf(v&2047,6),uf((v>>11)&2047,6),uf((v>>22)&1023,5)
    if fmt==28:return tuple(v/255 for v in row[i:i+3])
    raise ValueError('unsupported color format')

def inside(root,name):
    if pathlib.Path(name).name!=name:raise ValueError('unsafe file name')
    p=(root/name).resolve()
    if p.parent!=root:raise ValueError('file outside capture')
    return p

def pack_index(root):
    result={};p=root/'packs.txt'
    if p.exists():
        for line in p.read_text(encoding='utf-8',errors='replace').splitlines():
            t=line.split()
            if len(t)==9:
                name,pack=t[:2];nums=list(map(int,t[2:]));
                if name in result:raise ValueError('duplicate pack name')
                result[name]=(pack,*nums)
    return result

def image(root,packs,c):
    if not c['outcome'].startswith('file '):raise ValueError('no fresh file')
    name=c['outcome'][5:];w,h=c['box'][2:];fmt,pitch,rows=c['footprint'],c['pitch'],c['rows']
    if fmt not in BPP or c['size'][2]!=1 or rows!=h or not (w>0 and h>0 and w*BPP[fmt]<=pitch and 0<pitch*rows<=MAX_BYTES):raise ValueError('unsupported texture shape/format')
    want=(w,h,fmt,pitch,rows)
    f=inside(root,name)
    if f.is_file():
        with f.open('rb') as fh:
            header=fh.read(24)
            if len(header)!=24 or header[:4]!=b'PRB1' or struct.unpack('<5I',header[4:])!=want:raise ValueError('header mismatch')
            data=fh.read(pitch*rows+1)
    elif name in packs:
        pack,offset,length,*header=packs[name]
        if tuple(header)!=want or offset<0 or length!=pitch*rows:raise ValueError('packed shape mismatch')
        f=inside(root,pack)
        if offset+length>f.stat().st_size:raise ValueError('truncated packed copy')
        with f.open('rb') as fh:fh.seek(offset);data=fh.read(length)
    else:raise ValueError('missing file/pack')
    if len(data)!=pitch*rows:raise ValueError('invalid copy length')
    return data

def compare(root,packs,a,b):
    x,y=image(root,packs,a),image(root,packs,b);w,h=a['box'][2:];fmt,pitch=a['footprint'],a['pitch'];bpp=BPP[fmt];weights=(.2126,.7152,.0722)
    before=after=0.;count=up=down=0;sha1=hashlib.sha256();sha2=hashlib.sha256()
    for row in range(h):
        p=x[row*pitch:row*pitch+w*bpp];q=y[row*pitch:row*pitch+w*bpp];sha1.update(p);sha2.update(q)
        for i in range(0,w*bpp,bpp):
            aa,bb=rgb(p,i,fmt),rgb(q,i,fmt)
            if not all(map(math.isfinite,(*aa,*bb))):continue
            l1=sum(a*b for a,b in zip(aa,weights));l2=sum(a*b for a,b in zip(bb,weights));before+=l1;after+=l2;count+=1;up+=l2>l1+1e-5;down+=l2<l1-1e-5
    return dict(finite_pixels=count,before_mean=before/count if count else None,after_mean=after/count if count else None,brighter=up,darker=down,identical_bytes=sha1.digest()==sha2.digest())

def audit(root):
    root=root.resolve();packs=pack_index(root);execs=[];current=None;counts=collections.Counter()
    for line in (root/'index.txt').read_text(encoding='utf-8',errors='replace').splitlines():
        m=EXEC.match(line)
        if m:
            current=dict(zip(('id','frame','submission','list_in_submission','list','position','record_frame','program','command'),[*map(int,m.groups()[:7]),*m.groups()[7:]]));current['copies']=[];execs.append(current);continue
        m=COPY.match(line)
        if not m or current is None:continue
        g=m.groups();c=dict(outcome=g[0],role=g[1],place=g[2],resource=g[3],host=g[4],format=int(g[5]),footprint=int(g[6]),size=tuple(map(int,g[7:10])),box=tuple(map(int,g[10:14])),pitch=int(g[14]),rows=int(g[15]),state=g[16]);current['copies'].append(c);counts[(current['program'],c['role'],c['outcome'].split()[0])]+=1
    pairs=[]
    for e in execs:
        for b in (c for c in e['copies'] if c['role']=='ambient'):
            same=lambda a: all(a[k]==b[k] for k in ('resource','host','format','footprint','size','box','pitch','rows'))
            hits=[a for a in e['copies'] if a['role']=='out' and same(a)]
            row=dict(exec=e['id'],frame=e['frame'],program=e['program'],resource=b['resource'],host=b['host'],box=b['box'],status='unverified')
            if len(hits)==1:
                try:row.update(compare(root,packs,hits[0],b));row['status']='paired_fresh_readback'
                except (ValueError,OSError,struct.error) as err:row['reason']=str(err)
            else:row['reason']='missing or ambiguous title output'
            pairs.append(row)
    return {'execution_count':len(execs),'copy_counts':[dict(program=k[0],role=k[1],outcome=k[2],count=n) for k,n in sorted(counts.items())],'title_to_ambient_pairs':pairs,'boundary':'same execution/resource/crop only; not proof of displayed bed material, temporal causality or valid cross-frame history'}

def self_test():
    with tempfile.TemporaryDirectory() as d:
        root=pathlib.Path(d);a='f1-e7-out-test.prb';b='f1-e7-ambient-test.prb';header=(2,1,2,256,1)
        def pixels(v):return struct.pack('<8f',v,v,v,1,v,v,v,1)+b'\0'*224
        (root/a).write_bytes(b'PRB1'+struct.pack('<5I',*header)+pixels(1.0))
        (root/'pack-0.bin').write_bytes(b'\0'*512+pixels(.5));(root/'packs.txt').write_text(f'{b} pack-0.bin 512 256 '+ ' '.join(map(str,header))+'\n')
        line=lambda name,role:f'  copy file {name} role {role} place compute t1+13 uav resource 0x1 host 0x2 format 2 footprint 2 size 2x1x1 box 0,0,2,1 pitch 256 rows 1 state 0x3\n'
        (root/'index.txt').write_text('exec 7 frame 1 submission 8 list-in-submission 0 list 9 pos 0 recorded-at-frame 1 program compute:06bb6e728c7c99bf what dispatch 1x1x1\n'+line(a,'out')+line(b,'ambient'))
        p=audit(root)['title_to_ambient_pairs'][0];assert p['status']=='paired_fresh_readback' and p['finite_pixels']==2 and p['darker']==2 and abs(p['after_mean']-.5)<1e-6
        (root/'pack-0.bin').write_bytes(b'\0'*128);assert audit(root)['title_to_ambient_pairs'][0]['status']=='unverified'
    assert uf(15<<6,6)==1 and uf(0,5)==0 and math.isinf(uf(31<<6,6))
    print('PASS: exact PRB and packed pair, cropped row pitch, finite RGB, missing/truncated evidence rejected')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',nargs='?',type=pathlib.Path);p.add_argument('--self-test',action='store_true');args=p.parse_args()
    if args.self_test:self_test()
    elif args.folder:print(json.dumps(audit(args.folder),indent=2))
    else:p.error('capture folder required')
