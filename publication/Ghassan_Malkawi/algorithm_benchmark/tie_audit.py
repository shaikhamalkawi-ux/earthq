"""U1467E replay and tie sensitivity on frozen nominal profiles, no refit.
Exact integer arithmetic at a common scale of 10**30 per ms.
The deterministic policy uses the inherited 1e-9 ms width tie threshold;
also report the range across all tied one-site choices, preserving G objective.
"""
from pathlib import Path
import csv,hashlib,itertools,json,sys
from decimal import Decimal,localcontext
from functools import lru_cache
from collections import Counter
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=False)
assert hashlib.sha256(p.read_bytes()).hexdigest()=='fcdaf457b50c0efe948c365abc61a1a7d1a70a13fd6f0a433cfc11e7ad1f302d'
rows=[r for r in csv.DictReader(p.open()) if r['well']=='U1467E' and r['group']=='15'];names=sorted({r['pass_file'] for r in rows});assert len(names)==3 and len(rows)==33
R=[sorted([r for r in rows if r['pass_file']==name],key=lambda r:Decimal(r['depth_m'])) for name in names];z=[Decimal(r['depth_m']) for r in R[0]];Y=[Decimal(r['relative_vsp_ms']) for r in R[0]];S=[[Decimal(r['relative_sonic_ms']) for r in rr] for rr in R];assert all([Decimal(r['depth_m']) for r in rr]==z and [Decimal(r['relative_vsp_ms']) for r in rr]==Y for rr in R)
N=len(z);P=len(names);Q=10**30;tol=10**21

def scale(x):
    v=x*Q;assert v==v.to_integral_value();return int(v)
def closure(A):
    n=len(A);d=[list(r) for r in A]
    for k in range(n):
        for i in range(n):
            for j in range(n):d[i][j]=min(d[i][j],d[i][k]+d[k][j])
    return d if all(d[i][i]>=0 for i in range(n)) else None

def text(v):return str(Decimal(v)/Q)

def run(delta,E):
    e=scale(E);y=[scale(v) for v in Y];B=[[[scale(b-a+delta*abs(b-a)) for b in s] for a in s] for s in S]
    @lru_cache(None)
    def setinfo(I):
        m=len(I);pairs=[];g=0
        for k in range(1,P+1):
            for ps in itertools.combinations(range(P),k):
                A=[[0 if i==j else min(B[p][i][j] for p in ps)+2*e for j in I] for i in I];D=closure(A)
                if D is not None:
                    g=max(g,k)
                    if k<=2:pairs.append((ps[0],ps[-1],D))
        return P-g,pairs
    @lru_cache(None)
    def scores(I,t):
        G,pairs=setinfo(I);W=0
        for p,q,D in pairs:
            for p,q in {(p,q),(q,p)}:
                W=max(W,min(B[p][t][i]+e+D[a][b]+B[q][j][t]+e for a,i in enumerate(I) for b,j in enumerate(I)))
        return G,W
    def observed(I,t,a):
        survivors=[p for p in range(P) if all(y[j]-y[i]<=B[p][i][j]+2*e for i in I for j in I)]
        intervals=[(names[p],max(y[i]-B[p][t][i]-e for i in I)-y[a],min(y[i]+B[p][i][t]+e for i in I)-y[a]) for p in survivors]
        hit=any(lo<=y[t]-y[a]+e and hi>=y[t]-y[a]-e for _,lo,hi in intervals)
        return {'surviving_passes':[names[p] for p in survivors],'recorded_target_relative_ms':text(y[t]-y[a]),'intervals':[[p,text(lo),text(hi)] for p,lo,hi in intervals],'held_out_band_intersects':hit,'realized_hull_ms':text(max(hi for _,lo,hi in intervals)-min(lo for _,lo,hi in intervals)) if intervals else None}
    rr=[];ex=None
    for a in range(N):
        for t in range(N):
            if t==a:continue
            C=[i for i in range(N) if i not in (a,t)];one=[((i,),*scores(tuple(sorted((a,i))),t)) for i in C];two=[(ij,*scores(tuple(sorted((a,*ij))),t)) for ij in itertools.combinations(C,2)]
            def tied(opts):
                maxg=max(x[1] for x in opts);w=min(x[2] for x in opts if x[1]==maxg);return [x for x in opts if x[1]==maxg and x[2]<=w+tol]
            one_tied=tied(one);one0=min(one_tied,key=lambda x:x[0]);joint=min(tied(two),key=lambda x:x[0]);nested=[min(tied([r for r in two if x[0][0] in r[0]]),key=lambda x:x[0]) for x in one_tied];nested0=nested[one_tied.index(one0)]
            rr.append({'delta':str(delta),'E':str(E),'anchor':str(z[a]),'target':str(z[t]),'one_ties':len(one_tied),'one_G':one0[1],'joint_G':joint[1],'nested_G':nested0[1],'nested_best_G':max(x[1] for x in nested),'nested_worst_G':min(x[1] for x in nested),'joint_W':text(joint[2]),'nested_W':text(nested0[2]),'nested_best_W_at_best_G':text(min(x[2] for x in nested if x[1]==max(r[1] for r in nested)))})
            if a==0 and t==N-1 and E==Decimal('3') and delta==Decimal('0.01898528771'):
                near=tuple(sorted(sorted(C,key=lambda i:(abs(z[i]-z[t]),i))[:2]));ng,nw=scores(tuple(sorted((a,*near))),t);bg,bw=scores((a,),t)
                ex={'anchor_m':str(z[a]),'target_m':str(z[t]),'E':str(E),'delta':str(delta),'plans':{}}
                for label,plan,g,w in [('anchor_only',(),bg,bw),('one',*one0),('nested',*nested0),('joint',*joint),('nearest',near,ng,nw)]:
                    I=tuple(sorted((a,*plan)));ex['plans'][label]={'sites_m':[str(z[i]) for i in plan],'G':g,'W_ms':text(w),'observed':observed(I,t,a)}
    return rr,ex
with localcontext() as ctx:
    ctx.prec=90;allrows=[];example=None
    for d in map(Decimal,['0.01898528771','0.01936059789']):
        for e in map(Decimal,['1','1.1','1.25','1.5','2','3']):
            rr,ex=run(d,e);allrows+=rr
            if ex:example=ex
    def summarize(R):return {'n':len(R),'joint_positive':sum(r['joint_G']>0 for r in R),'nested_positive':sum(r['nested_G']>0 for r in R),'nested_best_positive':sum(r['nested_best_G']>0 for r in R),'nested_worst_positive':sum(r['nested_worst_G']>0 for r in R),'multi_tie':sum(r['one_ties']>1 for r in R),'tie_changes_G':sum(r['nested_best_G']!=r['nested_worst_G'] for r in R)}
    summary={'all':summarize(allrows),'E3_first':summarize([r for r in allrows if r['E']=='3' and r['delta']=='0.01898528771']),'scope':'New conditional sensitivity on frozen profiles; not independent field data. Width tie threshold 1e-9 ms on exact represented values. Count is optimized first. Near ties, not necessarily exact ties.'}
    with (out/'TIE_CASES.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(allrows[0]));w.writeheader();w.writerows(allrows)
    (out/'TIE_SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');(out/'WORKED_CASE.json').write_text(json.dumps(example,indent=2)+'\n');print(json.dumps(summary,indent=2));print(json.dumps(example,indent=2))
