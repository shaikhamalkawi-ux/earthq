"""Exact rational graph and physical-time LP checks, separate from archive replay."""
import itertools as it, random, json, sys
from fractions import Fraction as F
import numpy as np
from scipy.optimize import linprog, milp, Bounds, LinearConstraint
from pathlib import Path
rng=random.Random(38116)

def oracle(l,u,obs,t,boxes,hidden=True):
    # Integer node physical depth. Common reading node per surviving label.
    # Difference graph in PHYSICAL T coordinates, without residual formula.
    n=len(l)+1; m=2*n+len(boxes)+1; root=m-1; edges=[]
    for w in range(2):
        off=w*n
        for i,(a,b) in enumerate(zip(l,u)):
            edges += [(off+i,off+i+1,b),(off+i+1,off+i,-a)]
        for i,y,e in obs: edges += [(root,off+i,y+e),(off+i,root,-y+e)]
        for j,(a,b,e) in enumerate(boxes):
            z=2*n+j
            edges += [(z,off+a,e),(off+b,z,e)]
    # Feasible potential from virtual source, then shortest from B target.
    def bf(start=None):
        d=[F(0) if start is None else None for _ in range(m)]
        if start is not None:d[start]=F(0)
        for _ in range(m):
            changed=False
            for a,b,v in edges:
                if d[a] is not None and (d[b] is None or d[b]>d[a]+v):d[b]=d[a]+v;changed=True
            if not changed:return d
        raise ValueError('negative cycle')
    bf(); ds=bf(n+t); assert all(v is not None for v in ds); z=[v-ds[root] for v in ds]
    assert all(z[b]-z[a]<=v for a,b,v in edges)
    # Witness: y lies in interval of attainable T at unknown depth +/- e.
    for j,(a,b,e) in enumerate(boxes):
        y=z[2*n+j]
        for off in (0,n):
            assert z[off+a]-e<=y<=z[off+b]+e
            value=max(z[off+a],min(z[off+b],y));assert abs(value-y)<=e
            # Explicit depth with linear T segments (including flat intervals).
            for i in range(a,b+1):
                if z[off+i]==value:depth=F(i);break
                if i<b and z[off+i]<value<z[off+i+1]:depth=F(i)+(value-z[off+i])/(z[off+i+1]-z[off+i]);break
            else:raise AssertionError('missing witness depth')
            assert a<=depth<=b
    val=(z[t]-z[n+t])/2
    assert val==ds[t]/2
    return val,edges,z

def coords(l,u):
    x=[F(0)];k=[F(0)]
    for a,b in zip(l,u): x.append(x[-1]+(b-a)/2);k.append(k[-1]+(b+a)/2)
    return x,k

def formula(l,u,obs,t,boxes,r=1,mutation=None):
    x,k=coords(l,u);h=(min(y-k[i]+e+abs(x[t]-x[i]) for i,y,e in obs)-max(y-k[i]-e-abs(x[t]-x[i]) for i,y,e in obs))/2
    if h<0:raise ValueError('inconsistent')
    a=[]
    for j,b,e in boxes:
        if mutation=='revealed':v=e+max(abs(x[t]-x[j]),abs(x[t]-x[b]))
        else:v=e+((0 if mutation=='omit_k' else k[b]-k[j])+abs(x[t]-x[j])+abs(x[t]-x[b]))/2
        a.append(v)
    if mutation=='ignore_loss':r=1
    return min(h,sorted(a)[r-1]) if len(a)>=r else h

def lp(edges,z,t,n):
    m=len(z);A=np.zeros((len(edges),m));b=[]
    for i,(v,w,a) in enumerate(edges):A[i,w]+=1;A[i,v]-=1;b.append(float(a))
    c=np.zeros(m);c[t]=-1;c[n+t]=1
    sol=linprog(c,A_ub=A,b_ub=b,bounds=[(None,None)]*(m-1)+[(0,0)],method='highs');assert sol.success
    return -sol.fun/2

checks=0;lp_checks=0;mutations={x:0 for x in ['revealed','omit_k','ignore_loss']};maxlp=0
for trial in range(160):
    n=rng.randint(3,9);l=[F(rng.randint(0,4),2) for _ in range(n-1)];u=[a+F(rng.randint(0,6),2) for a in l]
    profile=[F(0)]
    for a,b in zip(l,u):profile.append(profile[-1]+(a+b)/2)
    datum=rng.randrange(n);profile=[v-profile[datum] for v in profile];obs=[(datum,F(0),F(0))]
    for i in rng.sample(range(n),rng.randrange(n)):
        e=F(rng.randint(0,4),2);obs.append((i,profile[i]+e*rng.choice([-1,0,1]),e))
    t=rng.randrange(n);boxes=[(*sorted(rng.choices(range(n),k=2)),F(rng.randint(0,3),2)) for _ in range(rng.randint(0,5))]
    for r in [1,2,3,len(boxes)+1]:
        vals=[]
        for deleted in it.combinations(range(len(boxes)),min(r-1,len(boxes))):
            s=[b for j,b in enumerate(boxes) if j not in deleted];v,edges,z=oracle(l,u,obs,t,s);assert v==formula(l,u,obs,t,s);checks+=1;vals.append(v)
            if checks%11==0:
                error=abs(float(v)-lp(edges,z,t,n));assert error<1e-8;maxlp=max(error,maxlp);lp_checks+=1
        truth=max(vals);assert truth==formula(l,u,obs,t,boxes,r)
        for mutation in mutations:mutations[mutation]+=int(formula(l,u,obs,t,boxes,r,mutation)!=truth)
assert all(mutations.values())
# Locked E21.4 example
l=[F(1)]*6;u=[F(3)]*6;obs=[(0,F(0),F(0))];v,edges,z=oracle(l,u,obs,5,[(4,6,F(0))]);assert v==3
rev=max(oracle(l,u,obs,5,[(a,a,F(0))])[0] for a in [4,6]);assert rev==1
# Empty/inconsistent old data must not yield a radius.
try:oracle([F(1)],[F(3)],[(0,F(0),F(0)),(1,F(10),F(0))],1,[])
except ValueError:pass
else:raise AssertionError('inconsistent data accepted')
# Nonconsecutive candidate column on three inclusion-minimal target intervals.
# x=depth, k=2*depth, D=[9,11], tau=0 -> q=2,w=1,m=10.
centers=[9,10,11];goals=[F(3),F(5,2),F(3)];intervals=[(F(t)-g,F(t)+g) for t,g in zip(centers,goals)]
assert all(not (a<=c and d<=b) for i,(a,b) in enumerate(intervals) for j,(c,d) in enumerate(intervals) if i!=j)
col=[int(2+max(1,abs(t-10))<=g) for t,g in zip(centers,goals)];assert col==[1,0,1]
# Candidate row can be disconnected when heterogeneous interval widths.
# Same target, different independent placement sets: [8,8],[6,14],[12,12], order 8,10,12; tau=0, g=3.
row=[int((2*(b-a)+abs(10-a)+abs(10-b))/2<=3) for a,b in [(8,8),(6,14),(12,12)]];assert row==[1,0,1]
print(json.dumps(dict(exact_pair_graph_and_witness_checks=checks,independent_physical_lp_checks=lp_checks,max_lp_difference_ms=maxlp,mutation_detections=mutations,known_example={'revealed':int(rev),'hidden':int(v),'witness_A':list(map(str,z[:7])),'witness_B':list(map(str,z[7:14])),'shared_y':str(z[14])},nonconsecutive_column=col,nonconsecutive_row=row,inconsistent_review=True),indent=2))
