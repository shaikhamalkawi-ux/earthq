import sys,json,csv,zipfile,hashlib,itertools,math
from pathlib import Path
from fractions import Fraction as F
import numpy as np
from scipy.optimize import linprog
from scipy.integrate import cumulative_trapezoid
R=Path(sys.argv[1]); D=Path(sys.argv[2]); O=Path(sys.argv[3]); O.mkdir(parents=True,exist_ok=True)
P=json.loads((Path(__file__).parent/'protocol.json').read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def write(name,rows):
 assert rows,name
 with (O/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
# Portable replay: D is the freshly generated, hash-verified predecessor directory.
assert D.is_dir()
manifest={Path(x['relative_path']).name:x for x in json.loads((R/'SOURCE_VERIFICATION.json').read_text())['files'] if 'unchanged' not in x.get('record_type','')}
# Read original archive bytes against earlier acquisition receipt, not extracted copies.
profiles={}; loc=[]; docs={}; checks=0
for n in ['206-1256D_standard.zip','309-1256D_standard.zip','312-1256D_standard.zip','206-1256D_documents.zip','309-1256D_documents.zip','312-1256D_documents.zip','206-1256D_vsp_ascii.zip','312-1256D_vsp_ascii.zip','ggge1419-sup-0002-ts01.txt','ggge1419-sup-0003-ts02.txt','ggge1419-sup-0001-readme.txt']:
 b=(R/n).read_bytes();assert sha(b)==manifest[n]['sha256'] and len(b)==manifest[n]['size_bytes'];loc.append(manifest[n]);checks+=1
 if n.endswith('.zip'):
  with zipfile.ZipFile(R/n) as z:
   assert z.testzip() is None
   for k in z.namelist():
    nm=Path(k).name
    if 'dsi' in nm and nm.endswith('.dat') and not any(x in nm for x in ['misc','sgt','proc2008']):
     b=z.read(k);ls=b.decode('ascii').splitlines(); cols=ls[4].split(); assert cols[:2]==['DEPTH_WMSF','DTCO']; assert ls[5].split()[:2]==['m','us/ft']; a=np.loadtxt(ls[6:]); assert np.all(np.diff(a[:,0])>0) and np.all(a[:,1]>0) and np.max(np.diff(a[:,0]))<=1; profiles[nm]=(a[:,0],a[:,1]/304.8)
    if 'info-std' in nm or 'stacks-summary' in nm:docs[nm]=z.read(k)
(O/'SOURCE_LOCATORS.json').write_text(json.dumps(loc,indent=2)+'\n')
assert len(profiles)==7
picks={}
for tag,fn in [('206','ggge1419-sup-0002-ts01.txt'),('312','ggge1419-sup-0003-ts02.txt')]:
 rr={}
 for l in (R/fn).read_text().splitlines()[1:]:
  if not l.strip():continue
  q=l.split(); x=F(q[0]); m=F(q[2])*1000; a=[F(t)*1000 for t in q[3:] if t!='99.9999'];rr[float(x)]=(m,min(a),max(a))
 picks[tag]=rr
# Source-version offset: exact printed arithmetic from hash-checked parent ledger.
cross=list(csv.DictReader((D/'SWIFT_STACK_CROSSWALK.csv').read_text().splitlines()))
offset=[]
for tag in ('206','312'):
 for scope in ['all_unique','finite_T5_only'] if tag=='312' else ['all_unique']:
  rows=[r for r in cross if r['campaign']==tag and r['status'].startswith('unique')]
  if scope=='finite_T5_only':
   ids={r['station'] for r in csv.DictReader((D/'T5_T55_TIME_SEMANTIC_CROSSWALK.csv').read_text().splitlines())}
   rows=[r for r in rows if r['shot_no'] in ids]
  a=[F(r['swift_minus_stack_ms']) for r in rows];lo=min(a);hi=max(a);cen=(lo+hi)/2;rad=(hi-lo)/2
  offset.append(dict(campaign=tag,scope=scope,n=len(a),min_difference_ms=float(lo),max_difference_ms=float(hi),best_constant_ms=float(cen),min_residual_radius_ms=float(rad),min_at_depth=rows[a.index(lo)]['swift_depth_m'],max_at_depth=rows[a.index(hi)]['swift_depth_m']))
write('SOURCE_VERSION_OFFSET.csv',offset)
# Compute nominal reoccupation diagnostics using both ambiguous shallow-older alternatives.
# Depth correction is a model-based counterfactual, not a geometric match.
def integ(name,zs):
 z,d=profiles[name];assert min(zs)>=z[0] and max(zs)<=z[-1]
 c=cumulative_trapezoid(d,z,initial=0); i=np.clip(np.searchsorted(z,zs,side='right')-1,0,len(z)-2);h=zs-z[i];v=c[i]+h*d[i]+.5*h*h*(d[i+1]-d[i])/(z[i+1]-z[i]);v-=v[0]
 for j,q in enumerate(zs):
  t=np.r_[zs[0],z[(z>zs[0])&(z<q)],q];assert abs(v[j]-np.trapezoid(np.interp(t,z,d),t))<1e-9
 return v
reoc=[]
for old in (729.1,729.7):
 for model in ['no_depth_correction','206-1256D_dsi.dat','309-1256D-ph2_dsi2.dat']:
  ds=[];lows=[];highs=[]
  for a,b in [(609.6,610.6),(699.6,700.7),(old,732.7)]:
   x,lo,hi=picks['206'][a];y,l,h=picks['312'][b];d=0 if model=='no_depth_correction' else float(integ(model,np.array([a,b]))[1]);ds.append(float(y-x)-d);lows.append(float(l-hi)-d);highs.append(float(h-lo)-d)
  reoc.append(dict(old_deepest_label=old,depth_sensitivity=model,n=3,mean_difference_min_ms=min(ds),mean_difference_max_ms=max(ds),best_constant_ms=(max(ds)+min(ds))/2,min_residual_radius_ms=(max(ds)-min(ds))/2,observed_pick_diff_intersection_lower_ms=max(lows),observed_pick_diff_intersection_upper_ms=min(highs),pick_difference_intersection_nonempty=max(lows)<=min(highs)+1e-12,extra_symmetric_interval_slack_ms=max(0,(max(lows)-min(highs))/2),status='HOLD_nonidentical_depths_source_configs'))
write('CANDIDATE_REOCCUPATION_OFFSET.csv',reoc)
# Exact EP4 uniform E required for free-origin bounded-error feasibility; independent adjacent latent LP.
def reqE(s,y,delta):
 ds=s[None,:]-s[:,None]; dy=y[None,:]-y[:,None]; x=np.abs(dy-ds)-delta*np.abs(ds);i,j=np.unravel_index(np.argmax(x),x.shape);return max(0,x[i,j]/2),i,j

def lpE(s,y,delta):
 n=len(s);A=[];b=[]
 for i in range(n):
  for sg in (-1,1):
   r=np.zeros(n+1);r[i]=sg;r[-1]=-1;A.append(r);b.append(sg*y[i])
 for i in range(n-1):
  d=s[i+1]-s[i];assert d>0
  r=np.zeros(n+1);r[i+1]=1;r[i]=-1;A.append(r);b.append((1+delta)*d);A.append(-r);b.append(-(1-delta)*d)
 c=np.zeros(n+1);c[-1]=1;v=linprog(c,A_ub=A,b_ub=b,bounds=[(None,None)]*n+[(0,None)],method='highs');assert v.success;return v.fun
compat=[];cases=[];plans=[];psummary=[];lpcount=0;lpwidthcount=0;witnessrows=[]
for case in P['cases']:
 names=case['profiles'];rr=picks[case['catalogue']];sh=P['depth_scenarios_m'];lo=max(269,max(profiles[k][0][0] for k in names))-min(sh);hi=min(profiles[k][0][-1] for k in names)-max(sh)
 zs=np.array([x for x in rr if lo<=x<=hi and (case['ceiling'] is None or x<=case['ceiling'])]); y=np.array([float(rr[x][0]) for x in zs]);y-=y[0];assert len(zs)>=4
 cases.append(dict(case=case['name'],station_count=len(zs),anchor_m=zs[0],target_m=zs[-1],eligible=len(zs)-2,plans=math.comb(len(zs)-2,2),common_depths=';'.join(map(str,zs)),nominal_overlap_only=True))
 for h in sh:
  ss=np.array([integ(k,zs+h) for k in names]);
  for k,s in zip(names,ss):
   for delta in P['delta']:
    e,i,j=reqE(s,y,delta);v=lpE(s,y,delta);assert abs(e-v)<1e-8;lpcount+=1
    compat.append(dict(case=case['name'],depth_shift_m=h,profile=k,delta=delta,min_required_E_ms=e,independent_lp_E_ms=v,witness_depth1_m=zs[i],witness_depth2_m=zs[j],passes_at_E1=e<=1+1e-9,passes_at_E3=e<=3+1e-9))
 # Proof of no guaranteed exclusion: midpoint of all nominal predictions, translated to exact anchor reading.
 ss=np.array([integ(k,zs) for k in names]);mid=(ss.max(axis=0)+ss.min(axis=0))/2;maxdist=float(np.abs(ss-mid).max());assert maxdist<=min(P['E_ms']);
 for j,z in enumerate(zs):witnessrows.append(dict(case=case['name'],depth_m=z,common_reading_relative_to_anchor_ms=mid[j],max_abs_difference_ms=float(np.max(np.abs(ss[:,j]-mid[j])))))
 # EP4 attained W formula for each plan; verify with independent LP on selected optimum and baselines.
 def U(s,d,E):
  a=s[None,:]-s[:,None];v=a+d*np.abs(a)+2*E;np.fill_diagonal(v,0);return v
 def B(s,d):
  a=s[None,:]-s[:,None];return a+d*np.abs(a)
 def width(pair,d,E):
  I=[0,*pair];t=len(zs)-1; mx=-np.inf
  for p,q in itertools.product(range(len(names)),repeat=2):
   up,uq=U(ss[p],d,E),U(ss[q],d,E);bp,bq=B(ss[p],d),B(ss[q],d);D0=np.minimum(up[np.ix_(I,I)],uq[np.ix_(I,I)])
   for k in range(len(I)):D0=np.minimum(D0,D0[:,k,None]+D0[None,k,:])
   assert np.min(np.diag(D0))>=-1e-8
   v=np.min(bp[t,I][:,None]+E+D0+bq[I,t][None,:]+E);mx=max(mx,v)
  return float(mx)
 # Independent LP: two latent paths, one shared recorded vector on anchor + two selected sites, objective Tq_target-Tp_target.
 def oracle(pair,d,E):
  I=[0,*pair];t=len(zs)-1;ix=sorted(set(I+[t]));n=len(ix);N=2*n+len(I);maxw=-np.inf
  for p,q in itertools.product(range(len(names)),repeat=2):
   A=[];b=[]
   for a,k in enumerate((p,q)):
    for j in range(n-1):
     diff=ss[k,ix[j+1]]-ss[k,ix[j]];r=np.zeros(N);r[a*n+j+1]=1;r[a*n+j]=-1;A.extend([r,-r]);b.extend([(1+d)*diff,-(1-d)*diff])
    for j,v in enumerate(I):
     r=np.zeros(N);r[a*n+ix.index(v)]=1;r[2*n+j]=-1;A.extend([r,-r]);b.extend([E,E])
   c=np.zeros(N);c[n-1]=1;c[2*n-1]=-1;bounds=[(None,None)]*N;bounds[2*n]=(0,0)
   lp=linprog(c,A_ub=A,b_ub=b,bounds=bounds,method='highs');assert lp.success;maxw=max(maxw,-lp.fun)
  return maxw
 cand=list(itertools.combinations(range(1,len(zs)-1),2));unif=min(cand,key=lambda ij:(abs(zs[ij[0]]-(2*zs[0]+zs[-1])/3)+abs(zs[ij[1]]-(zs[0]+2*zs[-1])/3),ij));prox=cand[-1]
 for d in P['delta'][1:]:
  for E in P['E_ms']:
   vals=[width(pair,d,E) for pair in cand]; mn=min(vals);best=next(pair for pair,v in zip(cand,vals) if v<=mn+1e-9)
   for pair,v in zip(cand,vals):plans.append(dict(case=case['name'],delta=d,E_ms=E,z1_m=zs[pair[0]],z2_m=zs[pair[1]],guaranteed_exclusions=0,worst_target_hull_width_ms=v))
   for role,pair in [('exact_width',best),('uniform',unif),('proximity',prox)]:
    W=width(pair,d,E);lp=oracle(pair,d,E);assert abs(W-lp)<1e-8,(case,role,W,lp);lpwidthcount+=1
    I=[0,*pair];viable=[i for i in range(len(names)) if reqE(ss[i,I],y[I],d)[0]<=E+1e-9]; intervals=[(max(y[I]-B(ss[i],d)[-1,I]-E),min(y[I]+B(ss[i],d)[I,-1]+E)) for i in viable]; assert all(a<=b+1e-8 for a,b in intervals)
    psummary.append(dict(case=case['name'],delta=d,E_ms=E,policy=role,z1_m=zs[pair[0]],z2_m=zs[pair[1]],G=0,W_ms=W,lp_W_ms=lp,actual_surviving_passes=len(viable),actual_target_reading_compatible=any(reqE(ss[i,I+[len(zs)-1]],y[I+[len(zs)-1]],d)[0]<=E+1e-9 for i in viable),actual_latent_target_hull_width_ms=max(b for a,b in intervals)-min(a for a,b in intervals) if intervals else '',actual_target_ms=y[-1],status='conditional_nominal_not_admitted'))
write('CASE_CATALOGUE.csv',cases);write('OBSERVED_COMPATIBILITY.csv',compat);write('COMMON_READING_WITNESSES.csv',witnessrows);write('K2_ALL_PLANS.csv',plans);write('K2_COMPARISON.csv',psummary)
summary={'source_checks':checks,'named_profiles':len(profiles),'regenerated_parent':'D','compatibility_lp_checks':lpcount,'target_width_lp_checks':lpwidthcount,'catalogues':cases,'evaluated_plan_settings':len(plans),'policy_rows':len(psummary),'all_plan_guaranteed_exclusions_zero':all(r['guaranteed_exclusions']==0 for r in plans),'status':'private conditional; no independent physical calibration or admitted field validation'}
(O/'SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
