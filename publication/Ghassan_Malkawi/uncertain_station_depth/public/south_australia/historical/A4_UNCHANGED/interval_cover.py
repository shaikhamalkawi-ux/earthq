"""Exact rational interval containment and independent-well portfolio optimization."""
from fractions import Fraction as F
from bisect import bisect_left,bisect_right
from itertools import combinations
from math import inf

def q(x): return F(str(x))
def prepare(lower,upper,obs,targets,options):
    lo=list(map(q,lower));hi=list(map(q,upper));n=len(lo)+1
    assert len(hi)==len(lo) and all(0<=a<=b for a,b in zip(lo,hi))
    X=[F(0)];K=[F(0)]
    for a,b in zip(lo,hi):X.append(X[-1]+(b-a)/2);K.append(K[-1]+(b+a)/2)
    # datum may be any fixed anchor; at least one anchor required
    o=[(X[i],q(y)-K[i],q(e)) for i,y,e in obs];assert o and all(e>=0 for x,y,e in o)
    if any(abs(y-v)>e+r+abs(x-u) for x,y,e in o for u,v,r in o):return None
    t=[]
    for i,g in targets:
        x=X[i];a=max(y-e-abs(x-u) for u,y,e in o);b=min(y+e+abs(x-u) for u,y,e in o)
        assert a<=b
        t.append((i,x,q(g),(b-a)/2,a+K[i],b+K[i]))
    c=[(i,X[i],q(e),int(cost),j) for j,(i,e,cost) in enumerate(options)];assert all(e>=0 and cost>=0 for i,x,e,cost,j in c)
    return t,c

def mincost(P,slack=F(0)):
    t,c=P;req=[(x-g-slack,x+g+slack,k) for k,(i,x,g,h,a,b) in enumerate(t) if h>g+slack]
    # Larger-left/smaller-right requirements are more restrictive. Sweep by
    # decreasing L and increasing R, keeping only strictly decreasing R.
    req.sort(key=lambda r:(-r[0],r[1],r[2]));keep=[];best=None
    for a,b,k in req:
        if best is None or b<best:keep.append((a,b,k));best=b
    keep.reverse();L=[r[0] for r in keep];R=[r[1] for r in keep];n=len(keep)
    intervals=[]
    for i,x,e,cost,j in c:
        l=bisect_left(R,x+e);r=bisect_right(L,x-e)-1
        if l<=r:intervals.append((l,r,cost,j))
    dp=[None]*(n+1);dp[n]=(0,())
    for k in range(n-1,-1,-1):
        v=[(cost+dp[r+1][0],tuple(sorted((j,)+dp[r+1][1]))) for l,r,cost,j in intervals if l<=k<=r and dp[r+1] is not None]
        if v:dp[k]=min(v,key=lambda a:(a[0],len(a[1]),a[1]))
    return dp[0],len(req),n

def widths(P,selection):
    t,c=P
    return [min([h]+[abs(x-c[j][1])+c[j][2] for j in selection]) for i,x,g,h,a,b in t]
def slack_value(P,s):return max([F(0)]+[w-r[2] for w,r in zip(widths(P,s),P[0])])
def breaks(P):
    t,c=P;return {F(0)}|{max(F(0),h-g) for i,x,g,h,a,b in t}|{max(F(0),min(h,abs(x-y)+e)-g) for i,x,g,h,a,b in t for j,y,e,cost,k in c}
def portfolio(Ps,budget):
    levels=sorted(set().union(*(breaks(P) for P in Ps)));a,b=0,len(levels)-1
    def eval(s):
        r=[mincost(P,s)[0] for P in Ps];return (sum(v[0] for v in r),r) if all(v is not None for v in r) else (inf,r)
    while a<b:
        m=(a+b)//2
        if eval(levels[m])[0]<=budget:b=m
        else:a=m+1
    cost,plans=eval(levels[a]);assert cost<=budget
    return levels[a],cost,plans
