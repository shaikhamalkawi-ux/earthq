import sys,csv,hashlib,json,collections as co,statistics
from pathlib import Path
from fractions import Fraction as F
from bisect import bisect_left,bisect_right
import numpy as np
sha=lambda b:hashlib.sha256(b).hexdigest()
wb,a31,a32,a4,out=map(lambda x:Path(x).resolve(),sys.argv[1:6]);out.mkdir(exist_ok=False,parents=True)
expected=json.loads((Path(__file__).resolve().parent/'expected_output_sha256.json').read_text())
def verify_output(name):
 assert sha((out/name).read_bytes())==expected[name],name
assert sha(wb.read_bytes())=='932be378481ecf1dabb157b1c18577d0caa192d26a6f761e855daa11b4ce4ce7'
def execute(s,args,part):
 sys.argv=[str(s),*map(str,args)];ns={'__file__':str(s),'__name__':'__main__'};exec(compile(part,str(s),'exec'),ns);return ns
def write(p,rs):
 with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
s=a31/'run.py';execute(s,[wb,out/'admission'],s.read_text().split('METHODS=')[0]);
for n in ('survey_dispositions.csv','mask_registry.csv','well_scores.csv'):verify_output('admission/'+n)
# Original A3.2 prefix checks the admission manifest. Generate it from the
# three newly regenerated and hash-verified outputs, not the private tables.
(out/'admission'/'SHA256SUMS').write_text(''.join(f'{expected["admission/"+n]}  {n}\n' for n in ('survey_dispositions.csv','mask_registry.csv','well_scores.csv')))
print('Admission and mask: 3/3 files byte-identical',flush=True)
sys.path.insert(0,str(a4));from interval_cover import q,prepare,mincost
rows=[];margins=[];calrows=[];qa={'admission_files_byte_identical':3,'calibration_files_byte_identical':0,'design_rows':0,'all_site_checks':0,'negative_perfect_margins':0,'augmentation_cases':0,'one_loss_checks':0,'Q':{},'counts':{}}
def greedy(points,intervals,k):
 S=set()
 for l,r in sorted(intervals,key=lambda x:(x[1],x[0])):
  a,b=bisect_left(points,l),bisect_right(points,r);assert b-a>=k
  deficit=k-sum(a<=i<b for i in S)
  for i in range(b-1,a-1,-1):
   if deficit<=0:break
   if i not in S:S.add(i);deficit-=1
  assert deficit<=0
 return S
for mask,filename in [('dense','run.py'),('sparse','run_sparse.py')]:
 s=a32/filename;src=s.read_text();d=out/mask;ns=execute(s,[wb,out/'admission',d],src[:src.index('def interval(')]);exec(compile(src[src.index('def make_design('):src.index('def values(')],str(s),'exec'),ns)
 write(d/'profile.csv',ns['profile']);write(d/'split.csv',[dict(well=w['well'],province=w['province'],split='FIT' if i<75 else 'CAL2' if i<150 else 'TEST') for i,w in enumerate(ns['W'])]);Q=ns['Q'];(d/'calibration.json').write_text(json.dumps(dict(rank=ns['rank'],scores=Q,multipliers={m:np.exp(Q[m]) for m in ns['METHODS'] if m.endswith('_log')}),indent=2,allow_nan=False,default=lambda v:v.item())+'\n')
 for n in ('profile.csv','split.csv','calibration.json'):verify_output(mask+'/'+n);qa['calibration_files_byte_identical']+=1
 qa['Q'][mask]=float(np.exp(Q['depth_log']));print(mask,'fit/calibration/split: 3/3 files byte-identical',qa['Q'][mask],flush=True)
 for w in ns['cal']:calrows.append(dict(mask=mask,well=w['well'],score=w['scores']['depth_log']))
 for w in ns['test']:
  for scenario in ('open','restricted'):
   f=ns['make_design'](w,scenario);L,U=f['L'],f['U'];t=w['t'];o=w['obs'];obs=[(int(i),q(t[i])-q(t[o[0]]),0) for i in o];options=[(i,e,c) for i,m,c,e in f['options']];targets=[int(i) for i in f['tg']];core=prepare(L,U,obs,[(i,[25,50,100][j%3]) for j,i in enumerate(targets)],options);assert core is not None
   for name,goals in [('variable',[25,50,100]),('uniform25',[25]),('uniform50',[50]),('uniform100',[100])]:
    g=[goals[j%len(goals)] for j in range(len(targets))];P=([(i,x,q(v),h,a,b) for (i,x,_,h,a,b),v in zip(core[0],g)],core[1]);res,req,keep=mincost(P);c=res[0] if res else None;status='BASELINE' if c==0 else 'FEASIBLE' if c is not None else 'NO_DESIGN';row=dict(mask=mask,well=w['well'],province=w['province'],scenario=scenario,goals=name,targets=len(targets),candidates=len(options),required=req,retained=keep,minimum_cost='' if c is None else c,status=status,selected='|'.join(str(j) for j in res[1]) if res else '')
    qa['design_rows']+=1;rows.append(row)
    ok=all(h<=goal or any(abs(x-y)+e<=goal for _,y,e,_,_ in P[1]) for _,x,goal,h,_,_ in P[0]);assert ok==(c is not None);qa['all_site_checks']+=1
    if scenario=='open' and name=='variable' and status=='NO_DESIGN':
     lim=min(goal-min(abs(x-y) for _,y,_,_,_ in P[1]) for _,x,goal,h,_,_ in P[0] if h>goal);assert lim<0;qa['negative_perfect_margins']+=1
     z=list(map(q,w['z']));X=[F(0)]
     for l,u in zip(L,U):X.append(X[-1]+(q(u)-q(l))/2)
     origsites=set(z[i] for i,m,cost,e in f['options']);anchors=set(z[i] for i in o);grid=set();v=max(anchors)-25
     while v>min(anchors):grid.add(v);v-=25
     sites=sorted((origsites|grid)-anchors)
     def x_at(v):
      i=bisect_right(z,v)-1;return X[i] if v==z[i] else X[i]+(X[i+1]-X[i])*(v-z[i])/(z[i+1]-z[i])
     points=[x_at(v) for v in sites];intervals=[(x-(goal-1),x+(goal-1)) for _,x,goal,h,_,_ in P[0] if h>goal];a,b=greedy(points,intervals,1),greedy(points,intervals,2)
     assert all(any(l<=points[j]<=r for j in a) for l,r in intervals)
     for lost in b:assert all(any(l<=points[j]<=r for j in b if j!=lost) for l,r in intervals);qa['one_loss_checks']+=1
     margins.append(dict(mask=mask,well=w['well'],exact_perfect_margin_ms=str(lim),minimum_25m_count=len(a),minimum_25m_one_loss_count=len(b)));qa['augmentation_cases']+=1
 qa['counts'][mask]=dict(co.Counter(r['status'] for r in rows if r['mask']==mask and r['scenario']=='open' and r['goals']=='variable'));print(mask,qa['counts'][mask],flush=True)
write(out/'archive_design_replay.csv',rows);write(out/'perfect_precision_and_25m.csv',margins);write(out/'calibration_scores.csv',calrows);qa['augmentation_medians']=[statistics.median(r[k] for r in margins) for k in ('minimum_25m_count','minimum_25m_one_loss_count')];assert len(rows)==5840 and len(margins)==638
for name in expected:verify_output(name)
qa['output_file_byte_parity']=len(expected)
(out/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2),flush=True)
