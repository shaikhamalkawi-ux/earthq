"""Exact arithmetic teaching/reference functions for the stipulated nominal model.
Not the archived empirical implementation. No input data are bundled here.
All numeric arguments should be integers, decimal strings, or Fraction values.
"""
from fractions import Fraction as F
from itertools import combinations


def q(x):
    return x if isinstance(x, F) else F(str(x))


def precision_halfwidth(records, target, selected=()):
    """Residual-space records (x, a, e) include the exact protected datum.
    selected=(candidate x, reading allowance). Returns sharp radius or raises
    on a missing/incompatible cohort. Does not admit a physical model.
    """
    rec = [tuple(map(q, r)) for r in records]
    if not rec or any(e < 0 for x,a,e in rec):
        raise ValueError('nonempty records with nonnegative allowances required')
    if not any(e == 0 for x,a,e in rec):
        raise ValueError('include the protected exact datum')
    if any(abs(a-b)>e+d+abs(x-y) for (x,a,e),(y,b,d) in combinations(rec,2)):
        raise ValueError('incompatible cohort: REVIEW')
    t=q(target)
    lo=max(a-e-abs(t-x) for x,a,e in rec)
    hi=min(a+e+abs(t-x) for x,a,e in rec)
    future=[]
    for x,e in selected:
        x,e=q(x),q(e)
        if e<0: raise ValueError('negative future allowance')
        future.append(abs(t-x)+e)
    return min([(hi-lo)/2]+future)


def overlap(intervals):
    """Maximum closed-interval overlap, starts before ends at a tie."""
    events=sorted((x,t) for l,h in intervals if l<=h for x,t in ((l,0),(h,1)))
    n=best=0
    for x,t in events:
        if t==0: n+=1; best=max(best,n)
        else: n-=1
    return best


def points(events):
    a=sorted(set(events))
    return sorted(a+[(x+y)/2 for x,y in zip(a,a[1:])])


def project(profiles, deltas, allowance, anchors):
    """Monotone integrated times on a shared ordered station support.
    anchors: dict {station index: recorded time}; free time origin.
    Each retained pass is a separate named model, even if duplicated.
    Output: list (original label, directed recorded bound U, intervals I).
    """
    s=[tuple(map(q,r)) for r in profiles]; ds=list(map(q,deltas)); e=q(allowance)
    if not s or len(ds)!=len(s) or e<0 or any(not 0<=d<1 for d in ds):
        raise ValueError('invalid profile or band')
    n=len(s[0]); a={i:q(v) for i,v in anchors.items()}
    if n<1 or any(len(r)!=n or any(x>=y for x,y in zip(r,r[1:])) for r in s):
        raise ValueError('strictly increasing integrated profiles required')
    if not a or any(not isinstance(i,int) or not 0<=i<n for i in a):
        raise ValueError('nonempty valid anchors required')
    out=[]
    for label,(r,d) in enumerate(zip(s,ds)):
        U=[[F(0) if i==j else r[j]-r[i]+d*abs(r[j]-r[i])+2*e for j in range(n)] for i in range(n)]
        if any(a[j]-a[i]>U[i][j] for i in a for j in a): continue
        I=[(max(v-U[i][j] for j,v in a.items()),min(v+U[j][i] for j,v in a.items())) for i in range(n)]
        if any(l>h for l,h in I): raise AssertionError('viable pass projection inconsistent')
        out.append((label,U,I))
    return out


def _slice(projected,j,k,t):
    return [(max(I[k][0],t-U[k][j]),min(I[k][1],t+U[j][k])) for _,U,I in projected if I[j][0]<=t<=I[j][1]]


def _events(projected,j,k):
    c=[v for _,_,I in projected for v in I[k]]
    offsets=[v for _,U,_ in projected for v in (-U[k][j],U[j][k])]
    return set(v for _,_,I in projected for v in I[j]) | {x-y for x in c for y in offsets}


def design_two(profiles,deltas,allowance,anchors,candidates):
    """Exact small reference implementation of event reduction (recomputes
    slices on merged event grids rather than using optimized table lookups).
    Reports survivor counts, not an empirical benchmark or arbitrary horizon.
    """
    pp=project(profiles,deltas,allowance,anchors)
    c=sorted(set(candidates)); n=len(profiles[0])
    if len(c)<2 or any(not isinstance(i,int) or i in anchors or not 0<=i<n for i in c):
        raise ValueError('two distinct unmeasured candidates required')
    if len(pp)<2: return {'status':'REVIEW' if not pp else 'NO_ALTERNATIVE','viable':len(pp)}
    events={(j,k):_events(pp,j,k) for j in c for k in c if j!=k}
    fixed={(j,k):max(overlap(_slice(pp,j,k,t)) for t in points(events[j,k])) for j,k in events if j<k}
    adaptive={j:max(min(overlap(_slice(pp,j,k,t)) for k in c if k!=j) for t in points(set().union(*(events[j,k] for k in c if k!=j)))) for j in c}
    return {'status':'OK','viable':len(pp),'one':{j:overlap([I[j] for _,_,I in pp]) for j in c},'fixed':fixed,'adaptive':adaptive}
