"""Synthetic tests only; the subset oracle is separate from the event solver."""
import unittest, random, sys
from itertools import combinations
from pathlib import Path
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from checkshot_reference import precision_halfwidth, overlap, project, design_two


def subset_oracle(pp,c):
    sets=[q for n in range(1,len(pp)+1) for q in combinations(pp,n)]
    ij={}
    for j in c:
        for k in c:
            if j==k: continue
            entries=[]
            for subset in sets:
                lj=max(I[j][0] for _,_,I in subset); hj=min(I[j][1] for _,_,I in subset)
                lk=max(I[k][0] for _,_,I in subset); hk=min(I[k][1] for _,_,I in subset)
                a=-min(U[k][j] for _,U,_ in subset); b=min(U[j][k] for _,U,_ in subset)
                lo=max(lj,lk-b);hi=min(hj,hk-a)
                if lj<=hj and lk<=hk and a<=b and lo<=hi: entries.append((lo,hi,len(subset)))
            ij[j,k]=entries
    fixed={(j,k):max([n for l,h,n in ij[j,k]]+[0]) for j,k in ij if j<k}
    adaptive={}
    for j in c:
        e=sorted({x for k in c if k!=j for l,h,n in ij[j,k] for x in (l,h)})
        ts=e+[(x+y)/2 for x,y in zip(e,e[1:])]
        adaptive[j]=max([min(max([n for l,h,n in ij[j,k] if l<=t<=h]+[0]) for k in c if k!=j) for t in ts]+[0])
    return fixed,adaptive

class TestReference(unittest.TestCase):
    def test_precision(self):
        self.assertEqual(precision_halfwidth([(0,0,0)],10),10)
        self.assertEqual(precision_halfwidth([(0,0,0)],10,[(9,'0.25')]),F(5,4))
    def test_incompatible(self):
        with self.assertRaises(ValueError): precision_halfwidth([(0,0,0),(1,3,0)],1)
    def test_closed_tie(self): self.assertEqual(overlap([(0,1),(1,2),(1,1)]),3)
    def test_adaptivity_example(self):
        p=[[0,14,25,26,40],[0,11,20,29,32],[0,12,18,32,46]]
        d=design_two(p,[0]*3,'2.5',{0:0},[1,2,3,4])
        self.assertEqual(list(d['fixed'].values()),[3,3,2,2,2,2]);self.assertEqual(min(d['adaptive'].values()),1)
    def test_no_survivor(self):
        self.assertEqual(design_two([[0,1,2,3],[0,2,3,4]],[0,0],0,{0:0,1:10},[2,3])['status'],'REVIEW')
    def test_duplicate_labels(self):
        r=design_two([[0,1,2],[0,1,2]],[0,0],0,{0:0},[1,2]);self.assertEqual(r['fixed'][(1,2)],2)
    def test_subset_oracle(self):
        rng=random.Random(163)
        for case in range(100):
            p=[]
            for _ in range(rng.randint(2,4)):
                r=[0]
                for i in range(4):r.append(r[-1]+rng.randint(1,10))
                p.append(r)
            ds=[F(rng.randint(0,3),10) for _ in p];e=F(rng.randint(0,6),2);a={0:0};c=[1,2,3,4]
            pp=project(p,ds,e,a);r=design_two(p,ds,e,a,c);f,v=subset_oracle(pp,c)
            self.assertEqual(r['fixed'],f,case);self.assertEqual(r['adaptive'],v,case)

if __name__=='__main__':unittest.main()
