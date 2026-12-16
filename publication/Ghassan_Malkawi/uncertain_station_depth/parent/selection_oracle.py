"""Small exact independent exhaustive selection and edge controls; no workbook required."""
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
from bisect import bisect_left,bisect_right
import random,json,sys
src=Path(__file__).with_name('matched.py').read_text();exec(src[src.index('def gselect('):src.index('def simple(')])
rng=random.Random(421);ncheck=0
for _ in range(200):
 pts=list(map(F,range(1,rng.randint(4,9))));lo,hi=F(0),F(10);wins=[tuple(map(F,sorted(rng.choices(range(11),k=2)))) for k in range(rng.randint(1,5))]
 M=[[min(([p-a] if a>lo else [])+([b-p] if b<hi else []),default=float('inf')) for p in pts] for a,b in wins]
 for r in (1,2):
  for b in range(len(pts)+1):
   vals=[radius(M,S,r) for i in range(b+1) for S in combinations(range(len(pts)),i)];best=max(vals)
   levels=sorted({F(0)}|{v for row in M for v in row if isinstance(v,F) and v>=0});levels.append(float('inf'))
   def feasible(d):
    w=[(lo,hi) if a==lo and q==hi else (hi+1,lo-1) for a,q in wins] if d==float('inf') else win_at(wins,lo,hi,d)
    s=gselect(pts,w,r);return s is not None and len(s)<=b
   ok=[d for d in levels if feasible(d)];assert (not ok and best<0) or (bool(ok) and max(ok)==best);ncheck+=1
# Explicit conventions and boundary tests
assert radius([],(),2)==float('inf') and radius([[F(1)]],(),1)==float('-inf')
assert gselect([F(1)],[(F(2),F(1))],1) is None
assert gselect([F(1)],[(F(1),F(1))],1)==(0,)
assert gselect([F(1)],[(F(0),F(10))],2) is None
# whole-support window survives arbitrarily large clipped displacement; partial endpoint is internal
assert win_at([(F(0),F(10))],F(0),F(10),F(100))==[(F(0),F(10))]
assert win_at([(F(0),F(8))],F(0),F(10),F(3))==[(F(0),F(5))]
# plateau: x(z)=0 for z in [0,1], x=z-1 afterwards, x^{-1}({0})=[0,1] not a single point.
# zero tolerance with tau>0 gives reversed window and cannot cover unmet goal.
assert gselect([F(1)],[(F(2),F(0))],1) is None
Path(sys.argv[1]).write_text(json.dumps({'budget_radius_exhaustive_checks':ncheck,'explicit_edge_checks':7,'scope':'constructed only; negative signed margin means no feasible nonnegative displacement; plateau preimage needs interval not ordinary inverse'},indent=2)+'\n');print(ncheck)
