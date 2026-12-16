"""Paired hidden/revealed replay. python replay.py WORKBOOK PUBLIC PARENT OUT"""
from pathlib import Path
import csv,json,sys,hashlib,statistics
from fractions import Fraction as F
from collections import Counter
from bisect import bisect_right
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
W,P,H,O=map(lambda v:Path(v).resolve(),sys.argv[1:5]);O.mkdir(parents=True,exist_ok=False)
old=H/'parent_research'/'robust_placement.py';priorplan={(r['mask'],r['well'],int(r['r'])):r for r in csv.DictReader((H/'results/matched_plans.csv').open())};priorrow={(r['mask'],r['well'],F(r['d_m']),int(r['r'])):r for r in csv.DictReader((H/'results/matched_rows.csv').open())};rows=[];qa=Counter();example=None

def write(p,rs):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
def milpsolve(A,r):
 sol=milp(np.ones(A.shape[1]),integrality=np.ones(A.shape[1]),bounds=Bounds(0,1),constraints=LinearConstraint(A.astype(float),r,np.inf),options={'mip_rel_gap':0.0,'time_limit':60})
 assert sol.success,sol.message
 S=tuple(int(i) for i in np.flatnonzero(sol.x>.5));assert abs(sol.fun-len(S))<1e-6 and np.all(A[:,S].sum(axis=1)>=r);qa['milp_optimal']+=1
 return S
def minimum(A,r,sample=False):
 if np.any(A.sum(axis=1)<r):return None,'full_fail'
 ranges=[np.flatnonzero(row) for row in A];contiguous=all(len(a)==a[-1]-a[0]+1 for a in ranges)
 if not contiguous:return milpsolve(A,r),'milp_nonconsecutive'
 S=set()
 for aa in sorted(ranges,key=lambda a:(a[-1],a[0])):
  l,u=int(aa[0]),int(aa[-1]);need=r-sum(l<=j<=u for j in S)
  for j in range(u,l-1,-1):
   if need<=0:break
   if j not in S:S.add(j);need-=1
  assert need<=0
 S=tuple(sorted(S));assert np.all(A[:,S].sum(axis=1)>=r);qa['exact_interval_minimum']+=1
 if sample:assert len(milpsolve(A,r))==len(S);qa['interval_vs_milp']+=1
 return S,'interval'
def simple(A,r,b):
 need=np.full(A.shape[0],r);S=[]
 for _ in range(b):
  scores=A[need>0].sum(axis=0);scores[S]=0;j=int(np.argmax(scores))
  if scores[j]==0:break
  S.append(j);need-=A[:,j]
 return tuple(sorted(S))
def pad(S,b,n):return tuple(sorted(set(S)|set([j for j in range(n) if j not in S][:b-len(S)])))
def audit_case(ns):
 global example
 mask=ns['mask'];well=ns['w']['well'];pts=ns['pts'];z=ns['z'];xat=ns['xat'];lo,hi=z[0],z[-1];targets=ns['core'][0];req=[i for i,v in enumerate(targets) if v[3]>v[2]];L,U=ns['L'],ns['U'];K=[F(0)]
 for l,u in zip(L,U):K.append(K[-1]+(F(str(l))+F(str(u)))/2)
 def kat(v):
  i=bisect_right(z,v)-1;return K[i] if v==z[i] else K[i]+(K[i+1]-K[i])*(v-z[i])/(z[i+1]-z[i])
 idx={p:i for i,p in enumerate(pts)};frozen={};budgets={}
 for r in (1,2):
  pp=priorplan[mask,well,r];frozen[r]=tuple(idx[F(x)] for x in pp['robust_sites'].split('|'));budgets[r]=int(pp['budget']);assert len(frozen[r])==budgets[r]
 qa['cases']+=1
 for d in ns['deltas']:
  ab=[(max(lo,p-d),min(hi,p+d)) for p in pts];xa=[xat(a) for a,b in ab];xb=[xat(b) for a,b in ab];q=[F(1)+(kat(b)-kat(a))/2 for a,b in ab];m=[(a+b)/2 for a,b in zip(xa,xb)];w=[(b-a)/2 for a,b in zip(xa,xb)];assert all(q0>=1+w0 for q0,w0 in zip(q,w))
  A=np.array([[qj+max(wj,abs(targets[i][1]-mj))<=targets[i][2] for qj,wj,mj in zip(q,w,m)] for i in req],dtype=bool);qa['exact_coverage_cells']+=A.size
  if d==0:assert all(all(A[ii,j]==(abs(targets[i][1]-xa[j])+1<=targets[i][2]) for j in range(len(pts))) for ii,i in enumerate(req))
  for r in (1,2):
   S=frozen[r];budget=budgets[r];prior=priorrow[mask,well,d,r];exact,method=minimum(A,r,sample=(qa['cases']%29==1 and d in (0,5,25)));full=exact is not None;nmin=len(exact) if full else None
   ok=bool(np.all(A[:,S].sum(axis=1)>=r));best=full and nmin<=budget
   B=simple(A,r,budget);good=bool(np.all(A[:,B].sum(axis=1)>=r));assert not good or best;assert not ok or best
   Hplan=pad(exact,budget,len(pts)) if best else ();assert not best or len(Hplan)==budget and np.all(A[:,Hplan].sum(axis=1)>=r)
   def widths(S,hidden):
    ans=[]
    for i,x,g,h0,*_ in targets:
     v=sorted(q[j]+max(w[j],abs(x-m[j])) if hidden else F(1)+max(abs(x-xa[j]),abs(x-xb[j])) for j in S)
     ans.append(min(h0,v[r-1]) if len(v)>=r else h0)
    return ans
   reve=widths(S,False);hid=widths(S,True);gw=widths(B,True);hw=widths(Hplan,True) if best else None
   assert all(h>=v for h,v in zip(hid,reve));assert all(h<=t[2] for h,t in zip(hid,targets))==ok
   assert all(h<=t[2] for h,t in zip(reve,targets))==bool(int(prior['robust_feasible']));assert all(h<=t[2] for h,t in zip(gw,targets))==good
   if hw is not None:assert all(h<=t[2] for h,t in zip(hw,targets))
   if d==0:assert hid==reve and best and ok and nmin==budget
   if d!=0:assert not full or int(prior['full_feasible']);assert not best or int(prior['robust_feasible'])
   fmt=lambda ss:'|'.join(str(pts[j]) for j in ss)
   increases=[h-v for h,v in zip(hid,reve)];relative=lambda ww:max([F(0)]+[v/t[2]-1 for v,t in zip(ww,targets)])
   rec=dict(mask=mask,well=well,d_m=float(d),r=r,budget=budget,targets=len(targets),unmet_targets=len(req),catalogue_size=len(pts),revealed_frozen_pass=int(prior['robust_feasible']),hidden_frozen_pass=int(ok),hidden_optimal_pass=int(best),hidden_greedy_pass=int(good),hidden_full_feasible=int(full),hidden_minimum_count='' if not full else nmin,hidden_additional_count='' if not full else nmin-budget,plan_solver=method,greedy_count=len(B),loss_of_depth_info=int(int(prior['robust_feasible']) and not ok),relocation_rescue=int(best and not ok),strict_target_increases=sum(v>0 for v in increases),max_increase_ms=float(max(increases)),mean_increase_ms=float(sum(increases)/len(increases)),frozen_hidden_relative_excess=float(relative(hid)),greedy_hidden_relative_excess=float(relative(gw)),exact_hidden_relative_excess='' if hw is None else float(relative(hw)),frozen_sites=fmt(S),optimal_sites=fmt(Hplan),minimum_sites=fmt(exact) if full else '',greedy_sites=fmt(B));rows.append(rec)
   for j,(i,x,g,h0,*_) in enumerate(targets):
    target_writer.writerow(dict(mask=mask,well=well,d_m=float(d),r=r,target_depth_m=str(z[i]),goal_ms=str(g),baseline_ms=str(h0),frozen_revealed_ms=str(reve[j]),frozen_hidden_ms=str(hid[j]),hidden_optimal_ms='' if hw is None else str(hw[j]),hidden_greedy_ms=str(gw[j])))
   qa['target_width_checks']+=len(targets);qa['scenarios']+=1
   if example is None and d==25 and r==2 and int(prior['robust_feasible']) and not ok:
    example=dict(row=rec,targets=[dict(depth_m=float(z[t[0]]),goal_ms=float(t[2]),revealed_ms=float(reve[j]),hidden_ms=float(hid[j]),optimal_ms=None if hw is None else float(hw[j])) for j,t in enumerate(targets)])
 if qa['cases']%50==0:print('R38C cases',qa['cases'],flush=True)
fields='mask well d_m r target_depth_m goal_ms baseline_ms frozen_revealed_ms frozen_hidden_ms hidden_optimal_ms hidden_greedy_ms'.split();f=(O/'paired_targets.csv').open('w',newline='');target_writer=csv.DictWriter(f,fieldnames=fields);target_writer.writeheader()
orig=old.read_text();needle="   c.update(nominal_sites=n0[0],nominal_one_loss_sites=n0[1]);";assert orig.count(needle)==1
src=orig.replace(needle,"   audit_case(locals())\n"+needle);sys.argv=[str(old),str(W),str(P),str(O/'parent_replay')];exec(compile(src,str(old),'exec'),{'__name__':'__main__','__file__':str(old),'audit_case':audit_case});f.close()
assert len(rows)==10208 and qa['cases']==638
for name in ['case_critical_radii.csv','nominal_replay.csv','scenario_plans.csv','summary.csv','QA.json']:
 assert (O/'parent_replay'/name).read_bytes()==(H/'parent_research/results'/name).read_bytes();qa['R38A_byte_matches']+=1
write(O/'paired_cases.csv',rows);(O/'worked_example.json').write_text(json.dumps(example,indent=2)+'\n')
summ=[]
for r in (1,2):
 for d in [0,.25,.5,1,2,5,10,25]:
  rr=[a for a in rows if a['r']==r and a['d_m']==d];assert len(rr)==638
  s=dict(r=r,d_m=d,n=len(rr));s.update({k:sum(v[k] for v in rr) for k in ('revealed_frozen_pass','hidden_frozen_pass','hidden_optimal_pass','hidden_greedy_pass','hidden_full_feasible','loss_of_depth_info','relocation_rescue')});s['extra_labels']=s['hidden_full_feasible']-s['hidden_optimal_pass'];s['full_impossible']=638-s['hidden_full_feasible'];s['noninterval_milp']=sum(v['plan_solver']=='milp_nonconsecutive' for v in rr);s['greedy_early_stop']=sum(v['greedy_count']<v['budget'] for v in rr);s['median_max_increase_ms']=statistics.median(v['max_increase_ms'] for v in rr);summ.append(s)
write(O/'paired_summary.csv',summ);(O/'QA.json').write_text(json.dumps(dict(checks=qa,scenarios=len(rows),scope='historical conditional comparison; no field calibration',workbook_sha256=hashlib.sha256(W.read_bytes()).hexdigest()),indent=2)+'\n');print('FINISHED',qa,flush=True)
