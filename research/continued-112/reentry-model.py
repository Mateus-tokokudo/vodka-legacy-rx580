#!/usr/bin/env python3
"""Independent metadata-only kept-mip policy model. No game assets or hardware claims."""
from collections import OrderedDict
from random import Random
MAX_NAMES, LOOK_AHEAD, AGAIN, PROTECT = 8192, 8, 60_000, 60_000

class Policy:
    def __init__(self): self.marks = OrderedDict()
    def forget(self, name): self.marks.pop(name, None)
    def put(self, name, key, now, kind):
        self.forget(name)
        while len(self.marks) >= MAX_NAMES: self.marks.popitem(last=False)
        self.marks[name] = (key, now, kind)
    def enter(self, name, key, now):
        prior = self.marks.pop(name, None)
        if prior and prior[0] == key and prior[2] == 'dropped' and 0 <= now-prior[1] <= AGAIN:
            self.put(name,key,now,'protected')
    def protected(self, name, key, now):
        mark = self.marks.get(name)
        return bool(mark and mark[0] == key and mark[2] == 'protected' and 0 <= now-mark[1] <= PROTECT)

def evict(kept, policy, now, soft):
    old = next(iter(kept))
    chosen = old
    if soft:
        chosen = next((name for name in list(kept)[:LOOK_AHEAD] if not policy.protected(name,kept[name][0],now)),old)
    key,size = kept.pop(chosen)
    if soft: policy.put(chosen,key,now,'dropped')
    else: policy.forget(chosen)
    assert soft or chosen == old
    return size

rng = Random(319332)
policy=Policy();kept=OrderedDict();total=0;evictions=0
for t in range(25_000):
    now=t*7; name=rng.randrange(128); key=rng.randrange(3); size=rng.randrange(1,16)
    old=kept.pop(name,None)
    if old:
        total-=old[1]
        if key != old[0]: policy.forget(name)
    else: policy.enter(name,key,now)
    kept[name]=(key,size);total+=size
    limit=rng.randrange(0,128); pressure=rng.randrange(4)==0
    short=rng.randrange(0,48) if pressure else 0
    soft=not pressure and limit!=0
    while kept and (total>limit or short>0):
        n=evict(kept,policy,now,soft); total-=n; short=max(0,short-n);evictions+=1
    assert total==sum(v[1] for v in kept.values()) and total<=limit
    assert short==0 or not kept
    assert len(policy.marks)<=MAX_NAMES
    if limit==0: assert not kept
print(f'PASS 25,000 randomized budget/identity cases; {evictions} evictions accounted exactly; forced pressure kept oldest-first')

# The proposal cannot grow the pool. A tiny illustrative locality workload
# is not a gameplay trace or a universal improvement claim.
def compare(prefer):
    kept=OrderedDict();p=Policy();miss=0;now=0
    for batch in range(15):
        for n in ([0,1,2,3] + list(range(10+batch*8,18+batch*8)) + [0,1,2,3]):
            now+=20
            if n in kept: v=kept.pop(n)
            else: miss+=1;p.enter(n,0,now);v=(0,1)
            kept[n]=v
            while len(kept)>8:evict(kept,p,now,prefer)
    return miss
print('Illustrative fixed-size hot/scan workload misses (LRU, opt-in):',compare(False),compare(True))
