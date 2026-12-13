"""Exact integer synthetic comparison: same projected inputs and complete scores.
No observations. Time unit 1/50 ms, delta=1/50, E=3 ms, one anchor zero.
"""
import bisect,csv,gc,heapq,json,platform,random,statistics,sys,time,tracemalloc
from pathlib import Path

def instance(P,N,seed):
    r=random.Random(seed); base=[r.randint(15,35) for _ in range(N)];s=[]
    for p in range(P):
        v=[0]
        for q in base:v.append(v[-1]+max(1,q+r.randint(-9,9)))
        s.append(v)
    U=[[[0 if i==j else 50*(v[j]-v[i])+abs(v[j]-v[i])+300 for j in range(N+1)] for i in range(N+1)] for v in s]
    return ([[-u[i][0] for i in range(1,N+1)] for u in U],[[u[0][i] for i in range(1,N+1)] for u in U],[[[u[i+1][j+1] for j in range(N)] for i in range(N)] for u in U])

def overlap(intervals):
    k=m=0
    for _,sign in sorted((v,sgn) for a,b in intervals for v,sgn in ((a,-1),(b,1))):k-=sign;m=max(m,k)
    return m

def points(ev):return [t for i,x in enumerate(ev) for t in ([x,(x+ev[i+1])//2] if i+1<len(ev) else [x])]
def value(tab,t):
    ev,vals=tab;i=bisect.bisect_left(ev,t)
    if i<len(ev) and ev[i]==t:return vals[2*i]
    return 0 if i==0 or i==len(ev) else vals[2*i-1]

def event_pair(L,H,B,j,k):
    first=[(l[j],h[j]) for l,h in zip(L,H)]
    constants={x for l,h in zip(L,H) for x in (l[k],h[k])};intercepts={x for u in B for x in (-u[k][j],u[j][k])}
    ev=sorted({2*x for a,b in first for x in (a,b)}|{2*(c-d) for c in constants for d in intercepts});vals=[]
    for t in points(ev):
        active=[]
        for p,(a,b) in enumerate(first):
            if 2*a<=t<=2*b:
                lo=max(2*L[p][k],t-2*B[p][k][j]);hi=min(2*H[p][k],t+2*B[p][j][k])
                if lo<=hi:active.append((lo,hi))
        vals.append(overlap(active))
    return ev,vals

def subset_pair(L,H,B,j,k):
    P=len(L);intervals=[]
    def rec(p,lj,hj,lk,hk,a,b,count):
        if count:
            lo=max(lj,lk-b);hi=min(hj,hk-a)
            if lj>hj or lk>hk or a>b or lo>hi:return
            intervals.append((2*lo,2*hi,count))
        for q in range(p,P):rec(q+1,max(lj,L[q][j]),min(hj,H[q][j]),max(lk,L[q][k]),min(hk,H[q][k]),max(a,-B[q][k][j]),min(b,B[q][j][k]),count+1)
    inf=10**20;rec(0,-inf,inf,-inf,inf,-inf,inf,0)
    ev=sorted({v for a,b,w in intervals for v in (a,b)}|{2*v for l,h in zip(L,H) for v in (l[j],h[j])});intervals.sort();vals=[];heap=[];i=0
    for t in points(ev):
        while i<len(intervals) and intervals[i][0]<=t:
            a,b,w=intervals[i];heapq.heappush(heap,(-w,b));i+=1
        while heap and heap[0][1]<t:heapq.heappop(heap)
        vals.append(-heap[0][0] if heap else 0)
    return ev,vals

def solve(data,algorithm):
    L,H,B=data;N=len(L[0]);one=[overlap([(l[j],h[j]) for l,h in zip(L,H)]) for j in range(N)];fixed=[];adaptive=[];evcounts=[]
    for j in range(N):
        row=[(k,algorithm(L,H,B,j,k)) for k in range(N) if k!=j]
        evcounts.extend(len(tab[0]) for _,tab in row);fixed.extend((j,k,max(tab[1])) for k,tab in row)
        ev=sorted({v for _,tab in row for v in tab[0]});adaptive.append(max(min(value(tab,t) for _,tab in row) for t in points(ev)))
    return {'one':one,'fixed':fixed,'adaptive':adaptive},{'pair_tables':len(evcounts),'max_events':max(evcounts),'sum_events':sum(evcounts)}

def checks():
    S=[[0,14,25,26,40],[0,11,20,29,32],[0,12,18,32,46]]
    B=[[[2*(v[j+1]-v[i+1])+(0 if i==j else 10) for j in range(4)] for i in range(4)] for v in S];L=[[2*x-10 for x in v[1:]] for v in S];H=[[2*x+10 for x in v[1:]] for v in S]
    a,_=solve((L,H,B),event_pair);b,_=solve((L,H,B),subset_pair);assert a==b and min(v for _,_,v in a['fixed'])==2 and min(a['adaptive'])==1
    for seed in range(80):
        d=instance(2+seed%6,2+seed%5,seed);a,_=solve(d,event_pair);b,_=solve(d,subset_pair);assert a==b and min(a['adaptive'])<=min(v for _,_,v in a['fixed'])
    return 81

def main(out):
    out.mkdir(parents=True,exist_ok=False);verified=checks();rows=[];scores=[]
    grid=sorted(set([(p,6) for p in (2,3,4,6,8,10,12)]+[(p,n) for p in (3,8) for n in (4,8,12)]))
    for P,N in grid:
        for seed in (701,702):
            d=instance(P,N,seed);res={};stats={};times={};methods=(event_pair,subset_pair) if seed%2 else (subset_pair,event_pair)
            for a in methods:
                name=a.__name__;vals=[]
                for _ in range(3):
                    gc.collect();t=time.perf_counter();res[name],stats[name]=solve(d,a);vals.append(time.perf_counter()-t)
                times[name]=vals
            assert res['event_pair']==res['subset_pair'],(P,N,seed);scores.append({'P':P,'N':N,'seed':seed,**res['event_pair']})
            for a in methods:
                name=a.__name__;gc.collect();tracemalloc.start();rr,ss=solve(d,a);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();assert rr==res[name]
                rows.append(dict(P=P,N=N,seed=seed,method=name,median_seconds=statistics.median(times[name]),min_seconds=min(times[name]),max_seconds=max(times[name]),peak_python_bytes=peak,**stats[name],one_min=min(rr['one']),fixed_min=min(v for _,_,v in rr['fixed']),adaptive_min=min(rr['adaptive']),exact_score_match=True))
            print(P,N,seed,round(statistics.median(times['event_pair']),5),round(statistics.median(times['subset_pair']),5),flush=True)
    with (out/'timings.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (out/'exact_scores.json').write_text(json.dumps(scores,indent=2)+'\n')
    cpu=next((x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'unknown') if Path('/proc/cpuinfo').exists() else 'unknown'
    (out/'qa.json').write_text(json.dumps(dict(checks=verified,matched_instances=len(rows)//2,rows=len(rows),timed_repetitions=3,python=sys.version,platform=platform.platform(),cpu=cpu,grid=grid,seeds=[701,702],input_units='1/50 ms; delta=1/50; E=3 ms',memory='tracemalloc peak Python allocation excluding common input; separate run',scope='Synthetic exact reference implementations only; no field evidence or general speed claim'),indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
