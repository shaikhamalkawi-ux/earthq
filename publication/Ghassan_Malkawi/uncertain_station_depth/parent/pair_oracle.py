"""Independent exact graph oracle: two separate latent profiles and common reading nodes.
No R38A code imported. Finite Cartesian placement controls and explicit attaining witnesses.
"""
from fractions import Fraction as F
from itertools import product,combinations
import random,json,sys
from pathlib import Path

def pair(target,anchors,future):
 # Residual-coordinate x nodes; coincident positions share a latent node within each copy.
 X=sorted({F(0),target}|{x for x,y,e in anchors}|{x for x,e in future});ix={v:i for i,v in enumerate(X)};n=len(X);o=2*n;N=o+1+len(future);edges=[]
 def edge(i,j,w):edges.append((i,j,F(w)))
 for b in (0,n):
  for i in range(n-1):
   gap=X[i+1]-X[i];edge(b+i,b+i+1,gap);edge(b+i+1,b+i,gap)
  edge(o,b+ix[0],0);edge(b+ix[0],o,0)
  for x,y,e in anchors:edge(o,b+ix[x],y+e);edge(b+ix[x],o,-y+e)
 for k,(x,e) in enumerate(future):
  j=o+1+k
  for b in (0,n):edge(b+ix[x],j,e);edge(j,b+ix[x],e)
 # Bellman-Ford from copy B's target. Distances themselves give a maximizing potential.
 source=n+ix[target];dist=[None]*N;dist[source]=F(0)
 for _ in range(N-1):
  changed=False
  for i,j,w in edges:
   if dist[i] is not None and (dist[j] is None or dist[j]>dist[i]+w):dist[j]=dist[i]+w;changed=True
  if not changed:break
 assert all(v is not None for v in dist) and all(dist[j]<=dist[i]+w for i,j,w in edges)
 pot=[v-dist[o] for v in dist];assert pot[ix[0]]==pot[n+ix[0]]==0
 for b in (0,n):
  assert all(abs(pot[b+ix[x]]-y)<=e for x,y,e in anchors)
  assert all(abs(pot[b+ix[x]]-pot[o+1+k])<=e for k,(x,e) in enumerate(future))
  assert all(abs(pot[b+i+1]-pot[b+i])<=X[i+1]-X[i] for i in range(n-1))
 val=pot[ix[target]]-pot[n+ix[target]];assert val==dist[ix[target]] and val>=0
 return val/2,dict(x=list(map(str,X)),profile_A=list(map(str,pot[:n])),profile_B=list(map(str,pot[n:2*n])),common_readings=list(map(str,pot[o+1:])),halfwidth=str(val/2))

def check(target,anchors,boxes,r):
 baseline,_=pair(target,anchors,[]);m=sorted(e+max(abs(target-a),abs(target-b)) for a,b,e in boxes);formula=min(baseline,m[r-1]) if len(m)>=r else baseline
 best=F(-1);n=0;win=None
 for placement in product(*(sorted({a,(a+b)/2,b}) for a,b,e in boxes)):
  for lost in range(min(r-1,len(boxes))+1):
   for loss in combinations(range(len(boxes)),lost):
    value,witness=pair(target,anchors,[(x,boxes[j][2]) for j,x in enumerate(placement) if j not in loss]);n+=1
    if value>best:best=value;win=dict(placement=list(map(str,placement)),lost_labels=list(loss),**witness)
 assert best==formula,(target,anchors,boxes,r,best,formula)
 return n,win
rng=random.Random(38115);total=0;cases=0;witnesses=[]
explicit=[(F(5),[],[],1),(F(5),[],[(F(2),F(2),F(0))],2),(F(0),[],[(F(0),F(3),F(0))],1),(F(5),[(F(10),F(0),F(0))],[(F(0),F(10),F(0)),(F(4),F(6),F(0))],2),(F(5),[],[(F(4),F(6),F(0)),(F(4),F(6),F(0))],2),(F(5),[],[(F(0),F(10),F(0))],1),(F(4),[(F(8),F(2),F(1))],[(F(3),F(3),F(0)),(F(5),F(7),F(1))],1)]
for _ in range(80):
 t=F(rng.randint(0,10));anchors=[(F(10),F(rng.randint(-2,2)),F(rng.randint(0,2)))];boxes=[]
 for j in range(rng.randrange(4)):
  a,b=sorted([rng.randint(0,10),rng.randint(0,10)]);boxes.append((F(a),F(b),F(rng.randint(0,4),2)))
 explicit.append((t,anchors,boxes,rng.randint(1,3)))
for t,a,b,r in explicit:
 n,w=check(t,a,b,r);total+=n;cases+=1;witnesses.append(dict(target=str(t),anchors=[[str(v) for v in x] for x in a],boxes=[[str(v) for v in x] for x in b],r=r,attainment=w,enumerated=n))
# Common shift: x=z, target=5, planned 4,6, independent ±1 -> halfwidth 2.
# Common shift h in [-1,1] yields min(|4+h-5|,|6+h-5|)=1-|h| <=1.
ind,_=check(F(5),[],[(F(3),F(5),F(0)),(F(5),F(7),F(0))],1)
common=max(pair(F(5),[],[(F(4)+d,F(0)),(F(6)+d,F(0))])[0] for d in [F(-1),F(-1,2),F(0),F(1,2),F(1)])
assert common==1
# Unknown depth counterexample: T_A(z)=3z, realized z=4, T_A(5)=15;
# T_B(z)=1.8z up to 5, then slope 3, realized z=6, T_B(5)=9. Both y=12.
assert F(3)*4==F(9,5)*5+3==12
out=dict(cases=cases,exact_pair_graph_and_witness_checks=total,common_shift={'independent_radius':2,'coupled_radius':str(common)},unknown_at_reveal={'datum':0,'slowness_bounds':[1,3],'target':5,'nominal_station':5,'allowed_depth':[4,6],'shared_reading':12,'target_A':15,'target_B':9,'known_position_worst_radius':1,'unknown_position_radius_lower_bound':3},scope='Constructed checks only; exact represented arithmetic. Finite midpoint/endpoint/loss enumeration checks algebra, proof establishes continuous domain.',witnesses=witnesses)
Path(sys.argv[1]).write_text(json.dumps(out,indent=2)+'\n');print(cases,total)
