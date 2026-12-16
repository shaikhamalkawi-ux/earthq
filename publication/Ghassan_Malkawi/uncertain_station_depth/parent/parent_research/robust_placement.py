from pathlib import Path
import sys,hashlib,json,csv,statistics,itertools,random
from collections import Counter
from fractions import Fraction as F
from bisect import bisect_left,bisect_right
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def q(v):return F(str(v))
def write(p,rs):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
def execute(s,args,part):
 saved=sys.argv;sys.argv=[str(s),*map(str,args)];ns={'__file__':str(s),'__name__':'__main__'}
 try:exec(compile(part,str(s),'exec'),ns)
 finally:sys.argv=saved
 return ns

def greedy(points,windows,k):
 S=set()
 for l,r in sorted(windows,key=lambda x:(x[1],x[0])):
  a,b=bisect_left(points,l),bisect_right(points,r)
  if b-a<k:return None
  need=k-sum(a<=i<b for i in S)
  for i in range(b-1,a-1,-1):
   if need<=0:break
   if i not in S:S.add(i);need-=1
  assert need<=0
 return tuple(sorted(S))
def crit(points,wins,z0,z1,k):
 vals=[]
 for a,b in wins:
  m=[min(([c-a] if a>z0 else [])+([b-c] if b<z1 else []),default=None) for c in points]
  m.sort(key=lambda v:(v is None,v if v is not None else F(0)),reverse=True)
  if len(m)<k:return F(-1)
  vals.append(m[k-1])
 return min((v for v in vals if v is not None),default=None)
def main():
 wb,pub,out=map(lambda x:Path(x).resolve(),sys.argv[1:4]);out.mkdir(parents=True,exist_ok=False)
 p=pub/'south_australia';h=p/'historical';m=json.loads((p/'source_manifest.json').read_text());assert sha(wb)==m['sha256']
 for f,d in m['original_scripts'].items():assert sha(h/f)==d
 expected=json.loads((p/'expected_output_sha256.json').read_text());s=h/'A3.1_UNCHANGED/run.py';execute(s,[wb,out/'admission'],s.read_text().split('METHODS=')[0]);
 for n in ('survey_dispositions.csv','mask_registry.csv','well_scores.csv'):assert sha(out/'admission'/n)==expected['admission/'+n]
 (out/'admission'/'SHA256SUMS').write_text(''.join(f'{expected["admission/"+n]}  {n}\n' for n in ('survey_dispositions.csv','mask_registry.csv','well_scores.csv')))
 sys.path.insert(0,str(h/'A4_UNCHANGED'));from interval_cover import prepare,mincost
 deltas=list(map(F,['0','.25','.5','1','2','5','10','25']));rows=[];cases=[];checks=Counter();Qvals={};nominal=[];rng=random.Random(38114)
 for _ in range(300):
  pts=list(range(rng.randint(3,9)));ins=[tuple(sorted(rng.sample(range(len(pts)+1),2))) for _ in range(rng.randint(1,6))]
  for k in (1,2):
   g=greedy(pts,ins,k);opt=next((j for j in range(len(pts)+1) if any(all(sum(a<=pts[i]<=b for i in ss)>=k for a,b in ins) for ss in itertools.combinations(range(len(pts)),j))),None);assert (None if g is None else len(g))==opt;checks['synthetic_exhaustive']+=1
 for mask,fn in [('dense','run.py'),('sparse','run_sparse.py')]:
  s=h/'A3.2_UNCHANGED'/fn;src=s.read_text();d=out/mask;ns=execute(s,[wb,out/'admission',d],src[:src.index('def interval(')]);exec(compile(src[src.index('def make_design('):src.index('def values(')],str(s),'exec'),ns)
  write(d/'profile.csv',ns['profile']);write(d/'split.csv',[dict(well=w['well'],province=w['province'],split='FIT' if i<75 else 'CAL2' if i<150 else 'TEST') for i,w in enumerate(ns['W'])]);Q=ns['Q'];(d/'calibration.json').write_text(json.dumps(dict(rank=ns['rank'],scores=Q,multipliers={m:np.exp(Q[m]) for m in ns['METHODS'] if m.endswith('_log')}),indent=2,allow_nan=False,default=lambda v:v.item())+'\n')
  for n in ('profile.csv','split.csv','calibration.json'):assert sha(d/n)==expected[mask+'/'+n]
  Qvals[mask]=float(np.exp(Q['depth_log']));print(mask,'locked Q',Qvals[mask],flush=True)
  for w in ns['test']:
   f=ns['make_design'](w,'open');L,U=f['L'],f['U'];t=w['t'];o=w['obs'];obs=[(int(i),q(t[i])-q(t[o[0]]),0) for i in o];opts=[(i,e,c) for i,m,c,e in f['options']];core=prepare(L,U,obs,[(int(i),[25,50,100][j%3]) for j,i in enumerate(f['tg'])],opts);assert core is not None
   if mincost(core)[0] is not None:continue
   req=[(i,x,g,h0) for i,x,g,h0,_,_ in core[0] if h0>g];lim=min(g-min(abs(x-y) for _,y,_,_,_ in core[1]) for i,x,g,h0 in req);assert lim<0
   z=list(map(q,w['z']));X=[F(0)]
   for l,u in zip(L,U):X.append(X[-1]+(q(u)-q(l))/2)
   assert all(a<b for a,b in zip(X,X[1:]));orig={z[i] for i,m,c,e in f['options']};anchors={z[i] for i in o};grid=set();v=max(anchors)-25
   while v>min(anchors):grid.add(v);v-=25
   pts=sorted((orig|grid)-anchors)
   def xat(v):
    i=bisect_right(z,v)-1;return X[i] if v==z[i] else X[i]+(X[i+1]-X[i])*(v-z[i])/(z[i+1]-z[i])
   def zat(v):
    v=max(X[0],min(X[-1],v));i=bisect_right(X,v)-1;return z[i] if v==X[i] else z[i]+(z[i+1]-z[i])*(v-X[i])/(X[i+1]-X[i])
   xs=[xat(c) for c in pts];xwins=[(x-(g-1),x+(g-1)) for i,x,g,h0 in req];wins=[(zat(a),zat(b)) for a,b in xwins];cr=[crit(pts,wins,z[0],z[-1],k) for k in (1,2)];assert all(v is None or v>=0 for v in cr)
   # exact check at critical radius and any strictly greater radius using direct endpoint comparisons
   for k,r in enumerate(cr,1):
    if r is not None:
     for dd,expect in [(r,True),(r+F(1,10**9),False)]:
      ok=all(sum(a<=max(z[0],c-dd) and min(z[-1],c+dd)<=b for c in pts)>=k for a,b in wins);assert ok==expect;checks['critical_endpoint']+=1
   c=dict(mask=mask,well=w['well'],targets=len(req),sites=len(pts),critical_no_loss_exact_m='inf' if cr[0] is None else str(cr[0]),critical_one_loss_exact_m='inf' if cr[1] is None else str(cr[1]),critical_no_loss_m='inf' if cr[0] is None else float(cr[0]),critical_one_loss_m='inf' if cr[1] is None else float(cr[1]));n0=[]
   for delta in deltas:
    dw=[(a+delta if a>z[0] else z[0],b-delta if b<z[-1] else z[-1]) for a,b in wins]
    if len(cases)%23==0:
     for (a,b),(l,r) in zip(xwins,dw):
      for c0 in pts:assert (l<=c0<=r)==(a<=xat(max(z[0],c0-delta)) and xat(min(z[-1],c0+delta))<=b);checks['depth_vs_x']+=1
    for k in (1,2):
     sel=greedy(pts,dw,k);feas=sel is not None;assert feas==(cr[k-1] is None or delta<=cr[k-1]);checks['scenario_vs_critical']+=1
     if feas:assert all(sum(l<=pts[j]<=r for j in sel)>=k for l,r in dw);checks['coverage']+=1
     if len(cases)%37==0 and delta in (0,5,25):
      mat=np.array([[float(l<=p0<=r) for p0 in pts] for l,r in dw]);sol=milp(np.ones(len(pts)),integrality=np.ones(len(pts)),bounds=Bounds(0,1),constraints=LinearConstraint(mat,k,np.inf),options={'time_limit':10});assert (sol.status==2 if not feas else sol.success and abs(sol.fun-len(sel))<1e-6);checks['real_milp']+=1
     if delta==0:
      original=greedy(xs,xwins,k);assert original is not None and len(original)==len(sel);n0.append(len(sel));checks['nominal_count']+=1
     rows.append(dict(mask=mask,well=w['well'],delta_m=float(delta),coverage_multiplicity=k,feasible=int(feas),minimum_sites='' if not feas else len(sel),selected_nominal_depths_m='' if not feas else '|'.join(str(pts[j]) for j in sel)))
   c.update(nominal_sites=n0[0],nominal_one_loss_sites=n0[1]);cases.append(c);nominal.append(dict(mask=mask,well=w['well'],exact_perfect_margin_ms=str(lim),minimum_25m_count=n0[0],minimum_25m_one_loss_count=n0[1]))
  print(mask,'cases',sum(c['mask']==mask for c in cases),flush=True)
 assert len(cases)==638 and Counter(c['mask'] for c in cases)=={'dense':317,'sparse':321};write(out/'nominal_replay.csv',nominal);assert sha(out/'nominal_replay.csv')==expected['perfect_precision_and_25m.csv'];write(out/'case_critical_radii.csv',cases);write(out/'scenario_plans.csv',rows)
 summary=[]
 for mask in ('all','dense','sparse'):
  for delta in deltas:
   for k in (1,2):
    rr=[r for r in rows if (mask=='all' or r['mask']==mask) and r['delta_m']==float(delta) and r['coverage_multiplicity']==k];ok=[r for r in rr if r['feasible']];base={(c['mask'],c['well']):c['nominal_sites' if k==1 else 'nominal_one_loss_sites'] for c in cases};summary.append(dict(mask=mask,delta_m=float(delta),coverage_multiplicity=k,n=len(rr),feasible=len(ok),infeasible=len(rr)-len(ok),median_sites=statistics.median(r['minimum_sites'] for r in ok) if ok else '',more_sites_than_nominal=sum(r['minimum_sites']>base[r['mask'],r['well']] for r in ok)))
 write(out/'summary.csv',summary)
 for r in summary:
  if r['mask']=='all':print(r,flush=True)
 qa=dict(workbook_sha256=sha(wb),historical_output_hashes_verified=10,nominal_augmentation_counts_byte_identical=True,cases=len(cases),scenario_rows=len(rows),Q=Qvals,checks=dict(checks),scope='conditional hypothetical placement sensitivity; no physical calibration');(out/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2),flush=True)
if __name__=='__main__':main()
