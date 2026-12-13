import csv,json,hashlib,zipfile,sys,itertools
from pathlib import Path
from fractions import Fraction
from functools import lru_cache
import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.optimize import milp, linprog, Bounds, LinearConstraint
R=Path(sys.argv[1]);O=Path(sys.argv[2]);EDIR=Path(sys.argv[3]);FDIR=Path(sys.argv[4]);O.mkdir(parents=True,exist_ok=True)
TOL=1e-9
sha=lambda b:hashlib.sha256(b).hexdigest()
def write(n,rows):
 with (O/n).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def zread(z,n):return z.read(next(k for k in z.namelist() if Path(k).name==n))
receipt={Path(x['relative_path']).name:x for x in json.loads((R/'SOURCE_VERIFICATION.json').read_text())['files']}
inputs=['309-1256D_standard.zip','312-1256D_standard.zip','ggge1419-sup-0003-ts02.txt','ggge1419-sup-0001-readme.txt']
for n in inputs:
 b=(R/n).read_bytes();assert sha(b)==receipt[n]['sha256'] and len(b)==receipt[n]['size_bytes'],n
(O/'SOURCE_LOCATORS.json').write_text(json.dumps([receipt[n] for n in inputs],indent=2)+'\n')
# Portable replay: read verified, regenerated predecessors.
p=json.loads((Path(__file__).parent.parent/'E'/'protocol.json').read_text()); cases=list(csv.DictReader((EDIR/'CASE_CATALOGUE.csv').read_text().splitlines()))
old=list(csv.DictReader((FDIR/'ALL_PICK_COMPATIBILITY.csv').read_text().splitlines()))
oldmap={(r['case'],float(r['depth_shift_m']),r['profile'],float(r['delta'])):r for r in old}
profiles={}
for n in inputs[:2]:
 with zipfile.ZipFile(R/n) as z:
  assert z.testzip() is None
  for k in z.namelist():
   name=Path(k).name
   if name in {a for c in p['cases'] for a in c['profiles']}:
    lines=z.read(k).decode('ascii').splitlines();assert lines[4].split()[:2]==['DEPTH_WMSF','DTCO'] and lines[5].split()[:2]==['m','us/ft'];a=np.loadtxt(lines[6:]);assert np.all(np.diff(a[:,0])>0) and np.all(a[:,1]>0) and np.max(np.diff(a[:,0]))<=1;profiles[name]=(a[:,0],a[:,1]/304.8)
rec={}
for l in (R/inputs[2]).read_text().splitlines()[1:]:
 if not l.strip():continue
 q=l.split();assert len(q)==14;rec[float(q[0])]=(Fraction(q[2])*1000,[Fraction(t)*1000 for t in q[3:] if t!='99.9999'])
assert len(rec)==48 and sum(len(x[1]) for x in rec.values())==292
# Check observed source spread independently of Sonic (exact rational decimal arithmetic).
station=[]
for z,(m,y) in sorted(rec.items()):
 span=max(y)-min(y);assert abs(sum(y)/len(y)-m)<=Fraction(1,20)
 station.append(dict(depth_m=z,picks=len(y),observed_range_ms=float(span),min_common_time_radius_ms=float(span/2),E1_possible=span<=2))
write('SOURCE_STATION_CONTAINMENT.csv',station)
def integrate(name,z):
 x,d=profiles[name];assert z.min()>=x.min() and z.max()<=x.max();c=cumulative_trapezoid(d,x,initial=0);i=np.clip(np.searchsorted(x,z,side='right')-1,0,len(x)-2);h=z-x[i];v=c[i]+h*d[i]+.5*h*h*(d[i+1]-d[i])/(x[i+1]-x[i]);return v-v[0]
# Exact finite graph solver: maximum independent subset of conflict graph via include/exclude recursion.
# Return one optimal mask. Then force/include tests determine all necessary omissions.
def graph_solver(adj):
 @lru_cache(None)
 def solve(mask):
  if not mask:return (0,0)
  v=max((i for i in range(len(adj)) if mask>>i&1),key=lambda i:(adj[i]&mask).bit_count())
  if not (adj[v]&mask):return mask.bit_count(),mask
  without=mask&~(1<<v);a,am=solve(without);b,bm=solve(without&~adj[v]);b+=1;bm|=1<<v
  return (b,bm) if b>a else (a,am)
 return solve

def lp_check(s,lo,hi,d,E,keep):
 # Independent latent-time LP: constraints between retained adjacent stations, not all-pair inequalities.
 ix=[i for i in range(len(s)) if keep>>i&1];n=len(ix)
 if n==0:return True
 A=[];b=[]
 for j in range(n-1):
  dif=s[ix[j+1]]-s[ix[j]];a=np.zeros(n);a[j+1]=1;a[j]=-1;A.extend([a,-a]);b.extend([(1+d)*dif,-(1-d)*dif])
 bounds=[(hi[i]-E,lo[i]+E) for i in ix]
 assert all(a<=b+TOL for a,b in bounds)
 # Floating rounding on degenerate interval endpoints only.
 bounds=[(min(a,b),b) for a,b in bounds]
 res=linprog(np.zeros(n),A_ub=np.array(A) if A else None,b_ub=np.array(b) if b else None,bounds=bounds,method='highs');return res.success

rows=[];edges=[];n_milp=0;n_lp=0;forced_all=[]
for c,cr in zip(p['cases'],cases):
 assert c['name']==cr['case'];z=np.array([float(x) for x in cr['common_depths'].split(';')]);n=len(z);ref=rec[z[0]][0]
 lo=np.array([float(min(rec[x][1])-ref) for x in z]);hi=np.array([float(max(rec[x][1])-ref) for x in z]);mu=np.array([float(rec[x][0]-ref) for x in z]);
 for h,profile,d in itertools.product(p['depth_scenarios_m'],c['profiles'],p['delta']):
  s=integrate(profile,z+h);diff=s[None,:]-s[:,None];D=diff+d*abs(diff);deficit=hi[None,:]-lo[:,None]-D
  e=max(0,deficit.max()/2);m=max(0,(mu[None,:]-mu[:,None]-D).max()/2);o=oldmap[c['name'],h,profile,d];assert abs(e-float(o['all_pick_required_E_ms']))<TOL and abs(m-float(o['mean_required_E_ms']))<TOL
  for E in p['E_ms']:
   bad=[i for i in range(n) if hi[i]-lo[i]>2*E+TOL];valid=sum(1<<i for i in range(n) if i not in bad);adj=[0]*n;conf=[];allconf=[]
   for i,j in itertools.combinations(range(n),2):
    if max(deficit[i,j],deficit[j,i])>2*E+TOL:
     allconf.append((i,j))
     if (valid>>i&1) and (valid>>j&1):
      conf.append((i,j));adj[i]|=1<<j;adj[j]|=1<<i
      if E==1:edges.append(dict(case=c['name'],profile=profile,h=h,delta=d,E_ms=E,depth1=z[i],depth2=z[j],pair_minimum_E_ms=max(deficit[i,j],deficit[j,i])/2))
   solve=graph_solver(adj);size,keep=solve(valid);assert (size==n)==(e<=E+TOL);assert lp_check(s,lo,hi,d,E,keep);n_lp+=1
   # Independent binary MILP using all pair conflicts + mandatory within-station infeasibility.
   B=np.zeros((len(allconf),n));
   for r,(i,j) in enumerate(allconf):B[r,i]=B[r,j]=1
   ub=np.ones(n);ub[bad]=0
   res=milp(-np.ones(n),integrality=np.ones(n),bounds=Bounds(np.zeros(n),ub),constraints=LinearConstraint(B,-np.inf,np.ones(len(B))) if len(B) else None,options={'mip_rel_gap':0});assert res.success and abs(-res.fun-size)<TOL;n_milp+=1
   necessary=list(bad)
   for i in range(n):
    if valid>>i&1 and 1+solve(valid&~(1<<i)&~adj[i])[0]<size:necessary.append(i)
   # Check the protected first/last station case separately: no inference that users must delete these.
   protected=1|1<<(n-1)
   if (protected&valid)!=protected or (adj[0]>>(n-1)&1):prot=None
   else:
    ps,pm=solve(valid&~protected&~adj[0]&~adj[n-1]);prot=ps+2;assert lp_check(s,lo,hi,d,E,pm|protected);n_lp+=1
   row=dict(case=c['name'],profile=profile,depth_shift_m=h,delta=d,E_ms=E,stations=n,mean_compatible=m<=E+TOL,full_pick_compatible=size==n,local_infeasible=len(bad),cross_edges_after_local=len(conf),min_withheld=n-size,extra_withheld_beyond_local=n-size-len(bad),one_optimal_withheld_depths=';'.join(str(z[i]) for i in range(n) if not (keep>>i&1)),forced_withheld_depths=';'.join(str(z[i]) for i in sorted(necessary)),local_infeasible_depths=';'.join(str(z[i]) for i in bad),protected_anchor_target_min_withheld='' if prot is None else n-prot,protected_feasible=prot is not None)
   rows.append(row)
assert len(rows)==486
write('REVIEW_SUBSET_CERTIFICATES.csv',rows);write('E1_CROSS_CONFLICTS.csv',edges)
a=[r for r in rows if r['E_ms']==1 and r['delta']!=0];bad=[r for r in a if not r['full_pick_compatible']];assert len(a)==54 and len(bad)==46
from collections import Counter
summary=[]
for c in [x['name'] for x in p['cases']]:
 a1=[r for r in a if r['case']==c];summary.append(dict(case=c,cases=len(a1),full_compatible=sum(r['full_pick_compatible'] for r in a1),local_only_fail=sum(r['local_infeasible']>0 and r['extra_withheld_beyond_local']==0 for r in a1),cross_only_fail=sum(r['local_infeasible']==0 and r['min_withheld']>0 for r in a1),both_local_and_cross=sum(r['local_infeasible']>0 and r['extra_withheld_beyond_local']>0 for r in a1),minimum_withheld_counts=dict(Counter(r['min_withheld'] for r in a1)),protected_infeasible=sum(not r['protected_feasible'] for r in a1)))
out=dict(source_files_verified=len(inputs),archive_crc=2,regenerated_predecessors=2,station_count=len(station),station_E1_impossible=[r for r in station if not r['E1_possible']],scenarios=len(rows),MILP_checks=n_milp,latent_LP_checks=n_lp,nonzero_delta_E1={'cases':len(a),'fail':len(bad),'local_only':sum(r['local_infeasible']>0 and r['extra_withheld_beyond_local']==0 for r in bad),'cross_only':sum(r['local_infeasible']==0 for r in bad),'both':sum(r['local_infeasible']>0 and r['extra_withheld_beyond_local']>0 for r in bad),'min_withheld_counts':dict(Counter(r['min_withheld'] for r in a)),'protected_infeasible':sum(not r['protected_feasible'] for r in a),'by_case':summary},status='conditional review only; no observation rejected or deleted')
(O/'VERIFICATION.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
