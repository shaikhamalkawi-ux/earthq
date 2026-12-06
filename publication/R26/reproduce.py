"""Replay decisions from archived synthetic ttcrpy arrivals (no solver execution).
Run python reproduce.py --out results from the companion folder.
"""
import argparse, csv, json, hashlib
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
import numpy as np
import simulation as sim
import stability as st
import refine as rf
ROOT=Path(__file__).resolve().parent

def load(n): return json.loads((ROOT/'data'/n).read_text())
def main(out):
 out.mkdir(parents=True,exist_ok=True)
 vec=load('arrival_vectors.json'); expected=load('fine_audit_expected.json'); retro=load('retrospective_expected.json')
 frozen=ROOT/'frozen_5_to_2p5_predictions.csv'; assert hashlib.sha256(frozen.read_bytes()).hexdigest()==(ROOT/'FROZEN_PREDICTIONS_SHA256.txt').read_text().strip()
 fr=list(csv.DictReader(frozen.open())); assert fr==[{k:str(v) for k,v in r.items()} for r in rf.freeze()]
 new={k:v['2.5'] for k,v in vec.items()}; rows,s=rf.evaluate(new,fr)
 for key in ('overall','by_case','selected_only'):assert s[key]==expected['registered_summary'][key],key
 st.save_csv(out/'fine_membership_replay.csv',rows)
 counts=Counter(); target=[]; retro_rows=[]; planchecks=0
 for c in sim.CASES:
  cid=c['id']; pp=sim.catalogue(c); designs,chosen=sim.plan(c);planchecks+=len(designs)
  T={h:list(map(st.q9,vec[cid][h])) for h in ('20','10','5','2.5')}
  for noise,errors in sim.NOISE.items():
   n=list(map(lambda x:F(str(x)),errors))
   for des in designs:
    S=des['sites'];ids=(0,)+S;U=[st.allpair(p,sim.DELTA,sim.E,ids) for p in pp];y={h:st.relative(t,ids,n) for h,t in T.items()}
    a=st.classify(U,y['10']);b=st.classify(U,y['5']);r=max(abs(y['20'][i]-y['10'][i]) for i in ids);lo,hi=st.uniform(y['10'],r);g,p=st.robust(U,lo,hi);inside=all(lo[i]<=y['5'][i]<=hi[i] for i in ids);stable=g==p
    retro_rows.append(dict(case=cid,noise=noise,sites_m=';'.join(str(int(sim.DEPTHS[i])) for i in S),stable=stable,inside=inside,membership_changed=a!=b))
    counts.update({'pairs':1,'membership_changes':a!=b,'uniform_guard_stable':stable,'uniform_guard_sensitive':not stable,'uniform_fine_inside':inside,'uniform_false_stable':stable and a!=b,'uniform_sensitive_with_change':not stable and a!=b})
  # Target calculation from newly archived arrivals, separate from frozen endpoint.
  target+=sim.audit(c,new[cid],'ttcrpy',2.5,designs,chosen,'NUMERICAL_COMPARATOR')
 for k,v in counts.items():assert v==retro['overall'][k],(k,v,retro['overall'][k])
 assert planchecks==145 and len(target)==435
 bykey={(r['case'],r['noise'],r['sites_m']):r for r in rows}; assert len(bykey)==435
 assert all(';'.join(str(x[0]) for x in json.loads(r['intervals_json']))==bykey[r['case'],r['noise'],r['sites_m']]['new_survivors'] for r in target)
 t={'pairs':len(target),'premise_rows':sum(r['conditional_premises'] for r in target),'premise_violations':sum(r['conditional_premises'] and not r['truth_in_union'] for r in target),'nonempty':sum(r['status']=='NONEMPTY' for r in target),'target_outside_nonempty':sum(r['status']=='NONEMPTY' and not r['truth_in_union'] for r in target)}
 assert all(v==expected['posthoc_target_audit'][k] for k,v in t.items())
 st.save_csv(out/'fine_target_replay.csv',target);st.save_csv(out/'retrospective_guard_replay.csv',retro_rows)
 qa={'frozen_prediction_rows':len(fr),'design_rows':planchecks,'retrospective':dict(counts),'fresh':s,'posthoc_target':t,'exact_boundary_controls':st.synthetic_tests(),'scope':'Decision replay from archived synthetic arrival values; no solver rerun, no physical validation.'}
 (out/'replay_summary.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=Path('results'));main(p.parse_args().out)
