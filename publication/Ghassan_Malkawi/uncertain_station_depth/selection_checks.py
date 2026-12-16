"""Independent binary-optimization checks on arbitrary and interval coverage."""
import itertools as it, random, json
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
rng=random.Random(38117);checks=0;gaps=0;noninterval=0
for trial in range(240):
 n=rng.randint(2,9);m=rng.randint(1,6);A=np.zeros((m,n),bool)
 for i in range(m):
  if trial%2: A[i]=[rng.random()<.5 for _ in range(n)]
  else:
   a,b=sorted(rng.choices(range(n),k=2));A[i,a:b+1]=1
 ranges=[np.flatnonzero(row) for row in A]
 contig=all(len(a)==0 or len(a)==a[-1]-a[0]+1 for a in ranges)
 for r in (1,2):
  if not contig:noninterval+=1
  opt=next((k for k in range(n+1) if any(np.all(A[:,ss].sum(axis=1)>=r) for ss in it.combinations(range(n),k))),None)
  sol=milp(np.ones(n),integrality=np.ones(n),bounds=Bounds(0,1),constraints=LinearConstraint(A.astype(float),r,np.inf),options={'mip_rel_gap':0});assert (opt is None and sol.status==2) or (opt is not None and sol.success and abs(sol.fun-opt)<1e-6)
  if contig and opt is not None:
   S=set()
   for a in sorted(ranges,key=lambda z:(z[-1],z[0])):
    k=r-sum(a[0]<=j<=a[-1] for j in S)
    for j in range(int(a[-1]),int(a[0])-1,-1):
     if k<=0:break
     if j not in S:S.add(j);k-=1
   assert len(S)==opt and np.all(A[:,tuple(sorted(S))].sum(axis=1)>=r);gaps+=1
  checks+=1
print(json.dumps(dict(exhaustive_vs_MILP=checks,nonconsecutive_instances=noninterval,interval_greedy_vs_exhaustive=gaps),indent=2))
