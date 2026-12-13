#!/usr/bin/env python3
import argparse,csv,hashlib,json,zipfile
from fractions import Fraction as Q
from pathlib import Path
from collections import Counter
P=argparse.ArgumentParser();P.add_argument('result',type=Path);P.add_argument('archive_dir',type=Path);P.add_argument('output',type=Path);x=P.parse_args();
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def get(phase,name,expected):
 p=next(x.archive_dir.glob('114_earthQ_R36D_'+phase+'_*.zip'));assert sha(p)==expected,p
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None
  return list(csv.DictReader(z.read('results/'+name).decode().splitlines()))
def read(n):return list(csv.DictReader((x.result/n).open()))
def key(r,e=False):return tuple(r[k] if k in ['case','profile'] else Q(r[k]) for k in ['case','profile','depth_shift_m','delta']+(['E_ms'] if e else []))
old_e=get('E','CASE_CATALOGUE.csv','3b3ada13df51c7d321afc8eb4c3892e00724e6f8b160b0b8b4b7a98608086f8e');new_e=read('CASE_CATALOGUE.csv');assert [(r['case'],r['common_depths']) for r in old_e]==[(r['case'],r['common_depths']) for r in new_e]
old_f={key(r):r for r in get('F','ALL_PICK_COMPATIBILITY.csv','a0547e06988ed5d9e57725b1b148a668a5b94c3fa137843684f0552966e6c861')};new_f=read('EXACT_THRESHOLDS.csv');assert len(old_f)==len(new_f)==81
ferr={};
for k in ['mean_required_E_ms','all_pick_required_E_ms']:
 v=max(abs(Q(r[k])-Q(old_f[key(r)][k])) for r in new_f);ferr[k]=float(v);assert v<Q('1e-9')
old_g={key(r,True):r for r in get('G','REVIEW_SUBSET_CERTIFICATES.csv','07c1ba9ca8b94e403a047c81b67f87caf730f573b655b487bdc7f6549b74f59e')};new_g=read('EXACT_REVIEW.csv');assert len(old_g)==len(new_g)==486
fields=['stations','mean_compatible','full_pick_compatible','local_infeasible','cross_edges_after_local','min_withheld','extra_withheld_beyond_local','forced_withheld_depths','local_infeasible_depths','protected_anchor_target_min_withheld','protected_feasible']; mism=[]; different=0
for r in new_g:
 o=old_g[key(r,True)];mism.extend([(key(r,True),k,r[k],o[k]) for k in fields if r[k]!=o[k]]);different+=r['one_optimal_withheld_depths']!=o['one_optimal_withheld_depths']
assert not mism,mism[:20]
result={'catalogues_identical':4,'threshold_pairs_checked':81,'maximum_absolute_threshold_difference_ms':ferr,'review_configurations':486,'invariant_fields_per_configuration':len(fields),'invariant_field_matches':486*len(fields),'alternative_optimum_representatives':different,'interpretation':'An alternative tied maximum antichain is allowed; identical minimum count and forced membership, not same tie representative. Exactness applies to displayed decimals and stipulated model.'}
print(json.dumps(result,indent=2));x.output.write_text(json.dumps(result,indent=2)+'\n')
