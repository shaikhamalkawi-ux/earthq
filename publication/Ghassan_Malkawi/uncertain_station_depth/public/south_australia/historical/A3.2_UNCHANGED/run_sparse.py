"""Read-only A3.2 analysis; see frozen protocol. Run with workbook, A3.1 extracted dir, output dir."""
import sys, pathlib, zipfile, hashlib, xml.etree.ElementTree as ET, collections as co, math, csv, json, itertools
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import linprog, milp, Bounds, LinearConstraint
P,A,O=map(pathlib.Path,sys.argv[1:4]);O.mkdir(parents=True,exist_ok=True)
assert hashlib.sha256(P.read_bytes()).hexdigest()=='932be378481ecf1dabb157b1c18577d0caa192d26a6f761e855daa11b4ce4ce7'
for line in (A/'SHA256SUMS').read_text().splitlines():
 h,f=line.split(maxsplit=1);assert hashlib.sha256((A/f).read_bytes()).hexdigest()==h
assert hashlib.sha256(pathlib.Path(__file__).with_name('protocol.md').read_bytes()).hexdigest()==pathlib.Path(__file__).with_name('protocol.sha256').read_text().split()[0]
assert hashlib.sha256(pathlib.Path(__file__).with_name('sparse_protocol.md').read_bytes()).hexdigest()==pathlib.Path(__file__).with_name('sparse_protocol.sha256').read_text().split()[0]
ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
with zipfile.ZipFile(P) as zz:
 ss=[''.join(t.text or '' for t in si.findall('.//m:t',ns)) for si in ET.fromstring(zz.read('xl/sharedStrings.xml'))]; tm={}
 for row in ET.fromstring(zz.read('xl/worksheets/sheet1.xml')).findall('m:sheetData/m:row',ns)[1:]:
  d={}
  for c in row.findall('m:c',ns):
   col=''.join(x for x in c.get('r') if x.isalpha())
   if col not in ('AG','AL','AJ'):continue
   v=c.find('m:v',ns)
   if v is not None and v.text is not None:d[col]=ss[int(v.text)] if c.get('t')=='s' else v.text
  try:tm[d['AL']]=(float(d['AJ']),float(d['AG']))
  except (KeyError,ValueError):pass
by=co.defaultdict(list)
for r in csv.DictReader(open(A/'mask_registry.csv')):by[r['well']].append(r)
W=[]
for w,rs in by.items():
 rs.sort(key=lambda r:int(r['index']));z=np.array([float(r['depth_m']) for r in rs]); t=np.array([tm[r['measurement']][1] for r in rs]); assert np.allclose(z,[tm[r['measurement']][0] for r in rs],atol=1e-10,rtol=0);assert min(np.diff(t))>0
 obs=np.array(sorted(set(range(0,len(rs),9))|{len(rs)-1}));hid=np.array(sorted(set(range(len(rs)))-set(obs)));W.append(dict(well=w,province=rs[0]['province'],part=rs[0]['part'],z=z,t=t,obs=obs,hid=hid,ids=[r['measurement'] for r in rs]))
assert [d['part'] for d in W]==['CAL']*150+['TEST']*365
fit,cal,test=W[:75],W[75:150],W[150:]; assert len(set(d['well'] for d in W))==515
# Fit depth-dependent reference slowness from fitting wells only.
B=co.defaultdict(list)
for d in fit:
 z,t=d['z'],d['t']; m=(z[1:]+z[:-1])/2; s=np.diff(t)/np.diff(z); k=np.minimum(10,np.maximum(-1,np.floor(m/500))).astype(int)
 for b in sorted(set(k)):B[b].append((float(np.median(m[k==b])),float(np.median(np.log(s[k==b])))))
profile=[dict(bin=b,wells=len(a),depth_m=float(np.median([x[0] for x in a])),slowness_ms_per_m=float(np.exp(np.median([x[1] for x in a])))) for b,a in sorted(B.items()) if len(a)>=5]
px=np.array([d['depth_m'] for d in profile]);py=np.array([d['slowness_ms_per_m'] for d in profile]);assert np.all(np.diff(px)>0)
def integral(z):
 allz=np.unique(np.r_[z,px]); g=np.interp(allz,px,py); integ=np.r_[0,np.cumsum(np.diff(allz)*(g[1:]+g[:-1])/2)];return integ[np.searchsorted(allz,z)]
for d in W:
 z,t,obs,hid=(d[k] for k in ('z','t','obs','hid'));u=integral(z); lin=np.interp(z,z[obs],t[obs]); pc=PchipInterpolator(z[obs],t[obs])(z);dep=np.zeros(len(z));
 for a,b in zip(obs[:-1],obs[1:]):dep[a:b+1]=t[a]+(u[a:b+1]-u[a])/(u[b]-u[a])*(t[b]-t[a])
 dep[obs]=t[obs];pc[obs]=t[obs];lin[obs]=t[obs]
 d['refs']={'linear':lin,'depth':dep,'pchip':pc}; d['scores']={}
 for name,r in d['refs'].items():
  assert np.all(np.diff(r)>0);rat=np.diff(t)/np.diff(r);d['scores'][name+'_log']=float(np.max(abs(np.log(rat))));d['scores'][name+'_relative']=float(np.max(abs(rat-1)))
 d['scores']['pchip_conformal']=float(np.max(abs(t[hid]-pc[hid])))
METHODS=['linear_log','depth_log','pchip_log','linear_relative','depth_relative','pchip_conformal'];rank=math.ceil(.95*(len(cal)+1)); Q={m:sorted(d['scores'][m] for d in cal)[rank-1] for m in METHODS}
def bounds(d,m):
 r=d['refs'][m.split('_')[0]]; inc=np.diff(r);q=Q[m]
 if m.endswith('_log'):a,b=np.exp(-q),np.exp(q)
 else:a,b=max(0.,1-q),1+q
 return inc*a,inc*b

def interval(d,L,U,anchors,lo,hi):
 # All-node sharp directed difference-constraint propagation, also feasibility.
 n=len(d['z']);x=np.arange(n)[:,None];i=np.asarray(anchors)[None,:];p=np.r_[0,np.cumsum(L)];q=np.r_[0,np.cumsum(U)];
 low=np.max(lo[None,:]+np.where(x>=i,p[x]-p[i],q[x]-q[i]),axis=1);high=np.min(hi[None,:]+np.where(x>=i,q[x]-q[i],p[x]-p[i]),axis=1);return low,high,bool(np.all(low<=high+1e-7))
rows=[];wellrows=[]
for d in test:
 z,t,o,h=(d[k] for k in ('z','t','obs','hid'))
 for m in METHODS:
  if m=='pchip_conformal':p=d['refs']['pchip'][h];lo=p-Q[m];hi=p+Q[m];consistent=''
  else:
   L,U=bounds(d,m); a,b,feas=interval(d,L,U,o,t[o],t[o]);assert feas;lo,hi=a[h],b[h];p=(lo+hi)/2; consistent=int(np.all(np.diff(t)>=L-1e-8) and np.all(np.diff(t)<=U+1e-8))
  miss=np.maximum(np.maximum(lo-t[h],t[h]-hi),0);width=hi-lo;cover=miss<=1e-7
  wellrows.append(dict(well=d['well'],province=d['province'],method=m,targets=len(h),all_covered=int(np.all(cover)),all_increment_consistent=consistent,covered=int(sum(cover)),mean_width_ms=float(np.mean(width)),mae_ms=float(np.mean(abs(p-t[h])))))
  for j,i in enumerate(h):rows.append(dict(well=d['well'],province=d['province'],method=m,index=int(i),depth_m=z[i],observed_ms=t[i],low_ms=lo[j],high_ms=hi[j],width_ms=width[j],abs_error_ms=abs(p[j]-t[i]),covered=int(cover[j]),miss_ms=miss[j],interval_score=width[j]+40*miss[j]))
def output_csv(name,rs):
 if not rs:return
 with open(O/name,'w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
def dump(name,x): (O/name).write_text(json.dumps(x,indent=2,allow_nan=False,default=lambda v:v.item())+'\n')
metrics=[]
for m in METHODS:
 for prov in ['ALL']+sorted(set(d['province'] for d in test)):
  r=[x for x in rows if x['method']==m and (prov=='ALL' or x['province']==prov)];w=[x for x in wellrows if x['method']==m and (prov=='ALL' or x['province']==prov)];metrics.append(dict(method=m,province=prov,wells=len(w),all_covered=sum(x['all_covered'] for x in w),all_increment_consistent=sum(x['all_increment_consistent'] for x in w) if m!='pchip_conformal' else '',targets=len(r),covered=sum(x['covered'] for x in r),mean_width_ms=np.mean([x['width_ms'] for x in r]),median_width_ms=np.median([x['width_ms'] for x in r]),mae_ms=np.mean([x['abs_error_ms'] for x in r]),mean_interval_score=np.mean([x['interval_score'] for x in r])))
output_csv('profile.csv',profile);output_csv('split.csv',[dict(well=d['well'],province=d['province'],split='FIT' if i<75 else 'CAL2' if i<150 else 'TEST') for i,d in enumerate(W)]);output_csv('metrics.csv',metrics);output_csv('target_results.csv',rows);output_csv('well_results.csv',wellrows);output_csv('depth_log_failures.csv',[r for r in rows if r['method']=='depth_log' and not r['covered']]);dump('calibration.json',dict(rank=rank,scores=Q,multipliers={m:np.exp(Q[m]) for m in METHODS if m.endswith('_log')}));print('CALIBRATION',Q,flush=True);print('METRICS',*[r for r in metrics if r['province']=='ALL'],sep='\n',flush=True)
# Target-wise sharp prospective pair diameter for exact initial anchors and noisy added readings.
def make_design(d,scenario):
 z,t,o,hidden=(d[k] for k in ('z','t','obs','hid'));L,U=bounds(d,'depth_log');X=np.r_[0,np.cumsum(U-L)];Y=np.r_[0,np.cumsum(L)];cand=hidden[::2];tg=hidden[1::2];frac=(z[cand]-z[0])/(z[-1]-z[0]);
 if scenario=='restricted':cand=cand[(frac<=.75)&((frac<.35)|(frac>.50))]
 options=[]
 for i in cand:
  c=1+int(np.floor(2*(z[i]-z[0])/(z[-1]-z[0])));options.extend([(int(i),'standard',c,2.5 if scenario=='open' else 5.),(int(i),'precision',c+1,.5 if scenario=='open' else 1.)])
 idx=np.array([i for i,m,c,e in options],dtype=int);cost=np.array([c for i,m,c,e in options],dtype=int);tau=np.array([e for i,m,c,e in options]);j=np.searchsorted(o,tg);a,b=o[j-1],o[j];slack=t[b]-t[a]-(Y[b]-Y[a]);C=X[b]-X[a];cap=np.minimum(slack,C-slack);assert min(cap)>=-1e-7;cap=np.maximum(cap,0.)
 base=np.minimum(cap,np.minimum(X[tg]-X[a],X[b]-X[tg]));M=np.minimum(base[None,:],abs(X[idx,None]-X[tg][None,:])+2*tau[:,None]);k=(X[-1]-X[0])/(z[-1]-z[0]);gb=k*np.minimum(z[tg]-z[a],z[b]-z[tg]);G=np.minimum(gb[None,:],k*abs(z[idx,None]-z[tg][None,:])+2*tau[:,None]);return dict(d=d,L=L,U=U,tg=tg,options=options,cost=cost,base=base,M=M,gb=gb,G=G,scenario=scenario)
def values(F,mode):
 base,M=(F['base'],F['M']) if mode=='true' else (F['gb'],F['G']);return base,M

def mincost(F,w,mode,choose=False):
 base,M=values(F,mode);req=np.flatnonzero(base>w+1e-9);n=len(req);cost=F['cost'];
 if n==0:return (0,())
 cover=M[:,req]<=w+1e-9; rng=[]
 for j in range(len(cost)):
  p=np.flatnonzero(cover[j]);
  if len(p):
   assert len(p)==p[-1]-p[0]+1; rng.append((int(p[0]),int(p[-1]),j))
 inf=10**9;dp=[(inf,())]*(n+1);dp[n]=(0,())
 for i in range(n-1,-1,-1):
  best=(inf,())
  for l,r,j in rng:
   if l<=i<=r and dp[r+1][0]<inf:
    v=(int(cost[j])+dp[r+1][0],tuple(sorted((j,)+dp[r+1][1])))
    if v<best:best=v
  dp[i]=best
 return dp[0]
def width(F,sel,mode='true'):
 base,M=values(F,mode);return np.minimum(base,np.min(M[list(sel)],axis=0)) if len(sel) else base.copy()
def optimize(F,budget,mode):
 base,M=values(F,mode);levels=np.unique(np.r_[base,M.ravel()]);lo,hi=0,len(levels)-1
 while lo<hi:
  mid=(lo+hi)//2
  if mincost(F,levels[mid],mode)[0]<=budget:hi=mid
  else:lo=mid+1
 c,s=mincost(F,levels[lo],mode);assert c<=budget and np.max(width(F,s,mode))<=levels[lo]+2e-8;return s

def greedy(F,budget):
 s=[];remain=budget;used=set();w=F['base'].copy()
 while True:
  v=[]
  for j,(i,m,c,e) in enumerate(F['options']):
   if c>remain or i in used:continue
   new=np.minimum(w,F['M'][j]);im=float(np.sum(w-new));
   if im>1e-9:v.append(((float(np.max(new)), -im/c,j),j,new))
  if not v:break
  _,j,w=min(v,key=lambda x:x[0]);s.append(j);remain-=F['options'][j][2];used.add(F['options'][j][0])
 return tuple(sorted(s))
def reveal(F,sel,bias):
 d=F['d'];t,o=d['t'],d['obs'];opts=[F['options'][j] for j in sel];a=np.r_[o,[i for i,m,c,e in opts]].astype(int);e=np.r_[np.zeros(len(o)),[e for i,m,c,e in opts]];shift=np.r_[np.zeros(len(o)),np.full(len(opts),min([x[3] for x in opts],default=0.) if bias else 0.)];y=t[a]+shift;lo,hi,feas=interval(d,F['L'],F['U'],a,y-e,y+e);tg=F['tg'];
 if not feas:return (0,'','')
 actual=float(np.max(hi[tg]-lo[tg]));assert actual<=np.max(width(F,sel))+1e-7
 return (1,actual,int(np.all((lo[tg]<=t[tg]+1e-7)&(hi[tg]>=t[tg]-1e-7))))
D=[];Fs={};lpmax=0.;lpn=0;milpn=0;milpmax=0.;
for wi,d in enumerate(test):
 for sc in ('open','restricted'):
  F=make_design(d,sc);Fs[d['well'],sc]=F;base=float(max(F['base']));mc,ms=mincost(F,.5*base,'true')
  for budget in (3,6):
   selections={'earthQ_exact':optimize(F,budget,'true'),'geometry_exact':optimize(F,budget,'geo'),'earthQ_greedy':greedy(F,budget)};ex=selections['earthQ_exact'];assert max(width(F,ex))<=min(max(width(F,s)) for s in selections.values())+1e-7
   for method,s in selections.items():
    opts=[F['options'][j] for j in s];assert len({i for i,m,c,e in opts})==len(opts);c=sum(c for i,m,c,e in opts);assert c<=budget;val=float(np.max(width(F,s)));rv=reveal(F,s,False);rb=reveal(F,s,True)
    D.append(dict(well=d['well'],province=d['province'],scenario=sc,budget=budget,method=method,candidates=len(F['options'])//2,targets=len(F['tg']),cost_units=c,selected='|'.join(f'{d["z"][i]:.9g}m:{m}:{e:g}ms:{cost}' for i,m,cost,e in opts),selected_ids='|'.join(d['ids'][i] for i,m,c,e in opts),baseline_ms=base,prospective_worst_ms=val,min_cost_half_baseline=mc if mc<10**9 else '',nominal_feasible=rv[0],nominal_worst_ms=rv[1],nominal_all_covered=rv[2],shared_bias_feasible=rb[0],shared_bias_worst_ms=rb[1],shared_bias_all_covered=rb[2]))
   # Independent two-model LP on selected optimum (all nodes in worst target's original bracket).
   if wi<35:
    target=int(F['tg'][np.argmax(width(F,ex))]);o=d['obs'];j=np.searchsorted(o,target);a,b=o[j-1],o[j];n=b-a;L,U=F['L'][a:b],F['U'][a:b];bounds2=list(zip(L,U))*2;eq=[np.r_[np.ones(n),np.zeros(n)],np.r_[np.zeros(n),np.ones(n)]];T=d['t'][b]-d['t'][a];ub=[];rhs=[]
    for k in ex:
     i,m,c,e=F['options'][k]
     if a<i<b:
      v=(np.arange(a+1,b+1)<=i).astype(float);q=np.r_[v,-v];ub.extend([q,-q]);rhs.extend([2*e,2*e])
    v=(np.arange(a+1,b+1)<=target).astype(float);sol=linprog(np.r_[-v,v],A_eq=eq,b_eq=[T,T],A_ub=ub or None,b_ub=rhs or None,bounds=bounds2,method='highs');assert sol.success;err=abs(-sol.fun-max(width(F,ex)));lpmax=max(lpmax,err);lpn+=1;assert err<1e-6
    # Independent MILP solves fixed threshold minimum cost, at optimum and at half baseline.
    for threshold in [float(max(width(F,ex))),.5*base]:
     req=F['base']>threshold+1e-9;cc=F['cost'];known=mincost(F,threshold,'true')[0];
     if not np.any(req):assert known==0;continue
     if not len(cc):assert known>=10**9;continue
     cover=(F['M'][:,req]<=threshold+1e-9).astype(float).T
     res=milp(cc.astype(float),integrality=np.ones(len(cc)),bounds=Bounds(0,1),constraints=LinearConstraint(cover,1,np.inf),options={'time_limit':10})
     assert (res.status==2 and known>=10**9) or (res.success and abs(res.fun-known)<1e-6),(known,res.message);milpn+=1
 if (wi+1)%100==0:print('DESIGN WELLS',wi+1,flush=True)
output_csv('design.csv',D)
# Pooled 5-well portfolio. Sum cost at shared threshold, exact discrete search.
def pooled(fs,budget,mode):
 levels=np.unique(np.concatenate([np.r_[values(f,mode)[0],values(f,mode)[1].ravel()] for f in fs]));lo,hi=0,len(levels)-1
 while lo<hi:
  mid=(lo+hi)//2
  if sum(mincost(f,levels[mid],mode)[0] for f in fs)<=budget:hi=mid
  else:lo=mid+1
 r=[mincost(f,levels[lo],mode) for f in fs];assert sum(c for c,s in r)<=budget;return [s for c,s in r]
port=[]
for sc in ('open','restricted'):
 for i in range(0,len(test),5):
  fs=[Fs[d['well'],sc] for d in test[i:i+5]]
  for b in (15,30):
   picks={'earthQ_pooled':pooled(fs,b,'true'),'geometry_pooled':pooled(fs,b,'geo'),'equal_allocation':[optimize(f,b//5,'true') for f in fs]};
   for method,sets in picks.items():
    vals=[float(max(width(f,s))) for f,s in zip(fs,sets)];c=sum(sum(f['cost'][list(s)]) for f,s in zip(fs,sets));port.append(dict(group=i//5,scenario=sc,budget=b,method=method,wells='|'.join(f['d']['well'] for f in fs),cost_units=int(c),worst_ms=max(vals),mean_ms=np.mean(vals),selected=';'.join(f['d']['well']+':'+','.join(f['d']['ids'][f['options'][j][0]]+'_'+f['options'][j][1] for j in s) for f,s in zip(fs,sets))))
output_csv('portfolio.csv',port)
S=[]
for sc in ('open','restricted'):
 for budget in (3,6):
  a=[r for r in D if r['scenario']==sc and r['budget']==budget];byw=co.defaultdict(dict)
  for r in a:byw[r['well']][r['method']]=r
  for m in ('earthQ_exact','geometry_exact','earthQ_greedy'):
   r=[v[m] for v in byw.values()];deltas=np.array([v[m]['prospective_worst_ms']-v['earthQ_exact']['prospective_worst_ms'] for v in byw.values()]);S.append(dict(scenario=sc,budget=budget,method=m,n=len(r),mean_base_ms=np.mean([v['baseline_ms'] for v in r]),mean_worst_ms=np.mean([v['prospective_worst_ms'] for v in r]),mean_cost_units=np.mean([v['cost_units'] for v in r]),strictly_worse_than_exact=int(sum(deltas>1e-7)),max_gap_ms=max(deltas),half_baseline_feasible=sum(v['min_cost_half_baseline']!='' and v['min_cost_half_baseline']<=budget for v in r),nominal_feasible=sum(v['nominal_feasible'] for v in r),nominal_all_covered=sum(v['nominal_all_covered']==1 for v in r),bias_feasible=sum(v['shared_bias_feasible'] for v in r),bias_all_covered=sum(v['shared_bias_all_covered']==1 for v in r)))
PS=[]
for sc in ('open','restricted'):
 for b in (15,30):
  gr=co.defaultdict(dict)
  for r in port:
   if r['scenario']==sc and r['budget']==b:gr[r['group']][r['method']]=r
  for m in ('earthQ_pooled','geometry_pooled','equal_allocation'):
   rr=[g[m] for g in gr.values()];dd=np.array([g[m]['worst_ms']-g['earthQ_pooled']['worst_ms'] for g in gr.values()]);assert min(dd)>=-1e-7;PS.append(dict(scenario=sc,budget=b,method=m,groups=len(rr),mean_worst_ms=np.mean([r['worst_ms'] for r in rr]),mean_cost_units=np.mean([r['cost_units'] for r in rr]),strictly_worse=int(sum(dd>1e-7)),max_gap_ms=max(dd)))
output_csv('design_summary.csv',S);output_csv('portfolio_summary.csv',PS);dump('summary.json',dict(fit=len(fit),cal=len(cal),test=len(test),metrics=[r for r in metrics if r['province']=='ALL'],design=S,portfolio=PS,lp_checks=lpn,lp_max_error_ms=lpmax,milp_checks=milpn));print('DESIGN',*S,sep='\n');print('PORTFOLIO',*PS,sep='\n');print('CHECKS',lpn,lpmax,milpn)
