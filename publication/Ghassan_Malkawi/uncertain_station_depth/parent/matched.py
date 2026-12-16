"""Matched budget audit. python matched.py WORKBOOK PUBLIC PARENT_RESEARCH OUT"""
import sys,json,csv,statistics
import numpy as np
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
from bisect import bisect_left,bisect_right
W,P,H,O=map(lambda v:Path(v).resolve(),sys.argv[1:5]);O.mkdir(parents=True,exist_ok=False)
old=H/'robust_placement.py';orig=old.read_text();frozen={(r['mask'],r['well'],F(r['delta_m']),int(r['coverage_multiplicity'])):r for r in csv.DictReader((H/'results/scenario_plans.csv').open())};rows=[];plans=[];worked=[];checks=Counter()
def write(p,rs):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
def gselect(points,windows,r,reverse=False):
 if reverse:
  a=gselect([-x for x in points[::-1]],[(-b,-a) for a,b in windows],r)
  return None if a is None else tuple(sorted(len(points)-1-i for i in a))
 S=set()
 for l,u in sorted(windows,key=lambda t:(t[1],t[0])):
  a,b=bisect_left(points,l),bisect_right(points,u)
  if b-a<r:return None
  need=r-sum(a<=j<b for j in S)
  for j in range(b-1,a-1,-1):
   if need<=0:break
   if j not in S:S.add(j);need-=1
  assert need<=0
 return tuple(sorted(S))
def win_at(wins,lo,hi,d):return [(a+d if a>lo else lo,b-d if b<hi else hi) for a,b in wins]
def radius(M,S,r):
 if not M:return float('inf')
 if len(S)<r:return float('-inf')
 return min(sorted((row[j] for j in S),reverse=True)[r-1] for row in M)
def simple(pts,wins,r,budget):
 ranges=[(bisect_left(pts,a),bisect_right(pts,b)) for a,b in wins];needs=[r]*len(ranges);sel=[]
 while len(sel)<budget:
  scores=[0]*(len(pts)+1)
  for (a,b),n in zip(ranges,needs):
   if n>0 and a<b:scores[a]+=1;scores[b]-=1
  score=best=0;jbest=None
  for j in range(len(pts)):
   score+=scores[j]
   if j not in sel and score>best:best=score;jbest=j
  if jbest is None:break
  sel.append(jbest)
  for i,(a,b) in enumerate(ranges):
   if a<=jbest<b:needs[i]-=1
 return tuple(sorted(sel))
def audit_case(ns):
 mask=ns['mask'];well=ns['w']['well'];pts=ns['pts'];z=ns['z'];wins=ns['wins'];xat=ns['xat'];lo,hi=z[0],z[-1];alltargets=ns['core'][0]
 # Conditional non-leakage check: alter hidden target/candidate values after fixed admission and split.
 env=ns['ns']; w=ns['w']; alt=dict(w); alt['t']=w['t'].copy(); alt['t'][w['hid']]+=12345.0
 u=env['integral'](w['z']); dep=np.zeros(len(u));o=w['obs']
 for a,b0 in zip(o[:-1],o[1:]):dep[a:b0+1]=alt['t'][a]+(u[a:b0+1]-u[a])/(u[b0]-u[a])*(alt['t'][b0]-alt['t'][a])
 dep[o]=alt['t'][o];assert np.array_equal(dep,w['refs']['depth']);alt['refs']=dict(w['refs'],depth=dep)
 design=env['make_design'](alt,'open');prior=ns['f'];assert design['options']==prior['options'] and all(np.array_equal(design[k],prior[k]) for k in ('L','U','tg','base','M'))
 checks['fixed_admission_hidden_time_invariance']+=1
 M=[[min(([p-a] if a>lo else [])+([b-p] if b<hi else []),default=float('inf')) for p in pts] for a,b in wins];levels=sorted({F(0)}|{v for row in M for v in row if isinstance(v,F) and v>=0});
 if any(v==float('inf') for row in M for v in row):levels.append(float('inf'))
 def optplan(r,b):
  def at(d,rev=False):
   if d==float('inf'):return gselect(pts,[(lo,hi) if a==lo and q==hi else (hi+1,lo-1) for a,q in wins],r,rev)
   return gselect(pts,win_at(wins,lo,hi,d),r,rev)
  a,c=0,len(levels)-1
  while a<c:
   i=(a+c+1)//2;S=at(levels[i]);a,c=(i,c) if S is not None and len(S)<=b else (a,i-1)
  d=levels[a];R=at(d);L=at(d,True);assert R is not None and L is not None and len(R)==len(L)==b and radius(M,R,r)==radius(M,L,r)==d
  if a+1<len(levels):S=at(levels[a+1]);assert S is None or len(S)>b
  checks['optimal_radius_breakpoint']+=1
  return R,L,d
 for r in [1,2]:
  key=(mask,well,F(0),r);N=tuple(pts.index(F(x)) for x in frozen[key]['selected_nominal_depths_m'].split('|'));b=int(frozen[key]['minimum_sites']);assert len(N)==b
  Nl=gselect(pts,wins,r,True);assert Nl is not None and len(Nl)==b
  R,Rl,rad=optplan(r,b);nr=radius(M,N,r);nlr=radius(M,Nl,r);assert nr<=rad and nlr<=rad
  fmt=lambda S:'|'.join(str(pts[j]) for j in S)
  cr=radius(M,tuple(range(len(pts))),r)
  plans.append(dict(mask=mask,well=well,r=r,budget=b,nominal_radius_m=str(nr),nominal_left_radius_m=str(nlr),robust_radius_m=str(rad),full_catalogue_radius_m=str(cr),nominal_sites=fmt(N),nominal_left_sites=fmt(Nl),robust_sites=fmt(R),robust_left_sites=fmt(Rl)))
  for d in ns['deltas']:
   dw=win_at(wins,lo,hi,d);B=simple(pts,dw,r,b);rec=frozen[(mask,well,d,r)];full=rec['feasible']=='1';count=int(rec['minimum_sites']) if full else None
   assert full==(cr>=d) and (rad>=d)==(full and count<=b)
   used=set(N)|set(Nl)|set(R)|set(Rl)|set(B);ends={j:(xat(max(lo,pts[j]-d)),xat(min(hi,pts[j]+d))) for j in used}
   def metrics(S):
    widths=[]
    for i,x,g,h,*_ in alltargets:
     v=sorted(F(1)+max(abs(x-a),abs(x-u)) for j in S for a,u in [ends[j]])
     widths.append((i,g,min(h,v[r-1]) if len(v)>=r else h))
    E=max([F(0)]+[h/g-1 for i,g,h in widths]);rad0=radius(M,S,r);assert (E==0)==(rad0>=d);checks['direct_plan_goal_tests']+=1
    return E,rad0,widths
   res=[metrics(s) for s in [N,R,B,Nl,Rl]];a,ro,si,al,rl=res
   assert not (a[0]==0 and ro[0]>0) and not (si[0]==0 and ro[0]>0)
   row=dict(mask=mask,well=well,d_m=float(d),r=r,budget=b,full_feasible=int(full),minimum_required_sites='' if count is None else count,extra_sites='' if count is None else count-b,same_budget_rescue=int(a[0]>0 and ro[0]==0),simple_count=len(B),simple_sites=fmt(B),simple_radius_m=str(si[1]))
   for name,val in zip(['nominal','robust','simple','nominal_left','robust_left'],res):row.update({name+'_feasible':int(val[0]==0),name+'_relative_excess_exact':str(val[0]),name+'_relative_excess':float(val[0])})
   rows.append(row)
   if d==25 and r==2 and (not worked or (a[0]>0 and ro[0]==0 and not worked[0]['row']['same_budget_rescue'])):
    worked[:]=[dict(row=row,plan=plans[-1],support_m=list(map(str,(lo,hi))),candidate_depths_m=list(map(str,pts)),target_rows=[dict(depth_m=str(z[i]),x_ms=str(x),goal_ms=str(g),baseline_ms=str(h),nominal_ms=str(a[2][j][2]),robust_ms=str(ro[2][j][2]),simple_ms=str(si[2][j][2])) for j,(i,x,g,h,*_) in enumerate(alltargets)],unmet_depth_windows_m=[[str(a),str(b)] for a,b in wins])]
   checks['full_and_budget_feasibility_parity']+=1
  if len(plans)%100==0:print('matched budgets',len(plans),flush=True)
needle="   c.update(nominal_sites=n0[0],nominal_one_loss_sites=n0[1]);";assert orig.count(needle)==1
src=orig.replace(needle,"   audit_case(locals())\n"+needle)
sys.argv=[str(old),str(W),str(P),str(O/'parent_replay')];ns={'__name__':'__main__','__file__':str(old),'audit_case':audit_case};exec(compile(src,str(old),'exec'),ns)
assert len(rows)==10208 and len(plans)==1276
for file in ['case_critical_radii.csv','nominal_replay.csv','scenario_plans.csv','summary.csv','QA.json']:assert (O/'parent_replay'/file).read_bytes()==(H/'results'/file).read_bytes(),file
write(O/'matched_rows.csv',rows);write(O/'matched_plans.csv',plans);(O/'worked_example.json').write_text(json.dumps(worked[0],indent=2)+'\n')
summary=[]
for r in [1,2]:
 for d in [0,.25,.5,1,2,5,10,25]:
  rr=[v for v in rows if v['r']==r and v['d_m']==d];assert len(rr)==638
  extra=[v['extra_sites'] for v in rr if v['extra_sites']!='' and v['extra_sites']>0]
  s=dict(r=r,d_m=d,n=len(rr),full_feasible=sum(v['full_feasible'] for v in rr),extra_needed=len(extra),median_extra_among_positive=statistics.median(extra) if extra else 0,rescued=sum(v['same_budget_rescue'] for v in rr),rescued_left=sum(v['nominal_left_feasible']==0 and v['robust_feasible']==1 for v in rr))
  for name in ['nominal','robust','simple','nominal_left','robust_left']:
   s[name+'_feasible']=sum(v[name+'_feasible'] for v in rr);s[name+'_median_excess']=statistics.median(v[name+'_relative_excess'] for v in rr);s[name+'_max_excess']=max(v[name+'_relative_excess'] for v in rr)
  summary.append(s)
write(O/'matched_summary.csv',summary);(O/'matched_QA.json').write_text(json.dumps(dict(checks=checks,rows=len(rows),plans=len(plans),parent_output_byte_matches=5,scope='conditional, no new field measurements'),indent=2)+'\n');print('FINISHED',checks,flush=True)
