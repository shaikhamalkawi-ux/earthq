"""Exact small-catalogue reference for shared-record graphs and review.
Uses fractions; exponential enumeration is deliberate for small tests, not the
optimized paper implementation. Never changes measurements or admits a model.
"""
from itertools import combinations, product
from checkshot_reference import q, project
from fractions import Fraction as F

def closure(matrix):
    D=[list(map(q,r)) for r in matrix];n=len(D)
    if not n or any(len(r)!=n for r in D): raise ValueError('square matrix required')
    for i in range(n):D[i][i]=min(0,D[i][i])
    for k in range(n):
        for i in range(n):
            for j in range(n):D[i][j]=min(D[i][j],D[i][k]+D[k][j])
    return None if any(D[i][i]<0 for i in range(n)) else D

def recorded_closure(projected, stations, anchors):
    if not projected: return None
    I=list(stations)
    D=[[min(U[i][j] for _,U,_ in projected) for j in I] for i in I]
    for ai,i in enumerate(I):
        for aj,j in enumerate(I):
            if i in anchors and j in anchors:D[ai][aj]=min(D[ai][aj],q(anchors[j])-q(anchors[i]))
    return closure(D)

def target_diameter(profiles,deltas,allowance,anchors,selected,target):
    """Paired-profile conditional full latent target hull diameter. None=REVIEW."""
    pp=project(profiles,deltas,allowance,anchors);I=sorted(set(anchors)|set(selected));e=q(allowance)
    n=len(profiles[0]);
    if not 0<=target<n or target in I or any(not 0<=i<n for i in I):raise ValueError('target must be excluded from measured sites')
    if not pp:return None
    s=[list(map(q,r)) for r in profiles];d=list(map(q,deltas))
    def b(p,i,j):return s[p][j]-s[p][i]+d[p]*abs(s[p][j]-s[p][i])
    vals=[]
    for p,r in product(pp,repeat=2):
        D=recorded_closure([p,r],I,anchors)
        if D is not None:
            vals.append(min(b(p[0],target,i)+e+D[a][c]+b(r[0],j,target)+e for a,i in enumerate(I) for c,j in enumerate(I)))
    return max(vals)

def worst_survivors(profiles,deltas,allowance,anchors,selected):
    pp=project(profiles,deltas,allowance,anchors);I=sorted(set(anchors)|set(selected))
    if len(pp)>12:raise ValueError('reference subset guard: at most 12 viable named passes')
    if not pp:return None
    for k in range(len(pp),0,-1):
        if any(recorded_closure(c,I,anchors) is not None for c in combinations(pp,k)):return k
    raise AssertionError('viable pass must have an extension')

def pair_deficits(profile,delta,allowance,readings):
    s=list(map(q,profile));d,e=q(delta),q(allowance);y={i:q(v) for i,v in readings.items()}
    if not 0<=d<1 or e<0 or any(a>=b for a,b in zip(s,s[1:])) or any(not 0<=i<len(s) for i in y): raise ValueError('invalid model')
    return {(i,j):max(F(0),abs((y[i]-s[i])-(y[j]-s[j]))-d*abs(s[i]-s[j])-2*e) for i,j in combinations(sorted(y),2)}

def cap_for_set(deficits,selected):
    R=set(selected);caps=[]
    for (i,j),d in deficits.items():
        k=int(i in R)+int(j in R)
        if d>0 and k==0:return None
        if k:caps.append(d/k)
    return max(caps,default=F(0))

def review_frontier(profiles,deltas,allowance,readings,protected=()):
    """Exact enumeration over review sets, guarded at 18 editable sites.
    Returns best cap for each at-most budget, with one witness. None=infeasible.
    """
    if not profiles or len(profiles)!=len(deltas):raise ValueError('pass labels/bands mismatch')
    ds=[pair_deficits(p,d,allowance,readings) for p,d in zip(profiles,deltas)]
    c=sorted(set(readings)-set(protected))
    if len(c)>18:raise ValueError('reference review enumeration guard')
    best=None;out=[]
    for n in range(len(c)+1):
        for R in combinations(c,n):
            for p,d in enumerate(ds):
                cap=cap_for_set(d,R)
                if cap is not None:
                    v=(cap,len(R),p,R)
                    if best is None or v<best:best=v
        out.append(best)
    return out
