"""Independent scalar model of 64-slot shader permutation, not a GPU claim."""
import random
import unittest

def spread6(v):
    v=(v|(v<<8))&0xf00f
    v=(v|(v<<4))&0xc30c3
    return (v|(v<<2))&0x249249

def bitonic(xs):
    xs=xs[:]
    k=2
    while k<=64:
        j=k//2
        while j:
            for i in range(64):
                p=i^j
                if p>i:
                    xs[i],xs[p]=sorted([xs[i],xs[p]],reverse=bool(i&k))
            j//=2
        k*=2
    return xs

def reorder(centers):
    assert len(centers)==64
    valid=[c for c in centers if c is not None]
    lo=tuple(min(p[a] for p in valid) for a in range(3)) if valid else (0,0,0)
    hi=tuple(max(p[a] for p in valid) for a in range(3)) if valid else (0,0,0)
    def q(c,a):
        d=hi[a]*.5-lo[a]*.5
        return int(min(1,max(0,(c*.5-lo[a]*.5)/d))*63) if d>0 else 0
    keys=[]
    for i,c in enumerate(centers):
        if c is None: keys.append(0xffffffc0|i); continue
        m=sum(spread6(q(c[a],a))<<a for a in range(3))
        keys.append((m<<6)|i)
    result=bitonic(keys)
    assert result==sorted(keys)
    return [x&63 for x in result]

class Locality(unittest.TestCase):
    def test_spread(self):
        for v in range(64):
            self.assertEqual(spread6(v),sum(((v>>i)&1)<<(3*i) for i in range(6)))
    def test_all_validity_and_duplicates(self):
        rng=random.Random(117)
        for count in range(65):
            for _ in range(12):
                points=[tuple(rng.randrange(-5,6) for _ in range(3)) for _ in range(count)]+[None]*(64-count)
                rng.shuffle(points)
                order=reorder(points)
                self.assertEqual(sorted(order),list(range(64)))
                self.assertTrue(all(points[i] is not None for i in order[:count]))
                self.assertTrue(all(points[i] is None for i in order[count:]))
    def test_adversarial_locality(self):
        points=[((i%4)*128+(i//4)*2+.5,.5,1) for i in range(64)]
        points[-1]=None
        def max_width(order):
            widths=[]
            for p in range(0,64,4):
                xs=[points[i][0] for i in order[p:p+4] if points[i] is not None]
                widths.append(max(xs)-min(xs)+1 if xs else 0)
            return max(widths)
        before=max_width(list(range(64)))
        after=max_width(reorder(points))
        self.assertGreaterEqual(before,384)
        self.assertLessEqual(after,140)
        print(f'adversarial tile parent width: {before} -> {after}')
    def test_finite_extremes(self):
        centers=[(-3.4e38,0,0),(3.4e38,0,0)]*32
        self.assertEqual(sorted(reorder(centers)),list(range(64)))

if __name__=='__main__':
    unittest.main()
