import csv,json,hashlib,zipfile,sys,itertools
from pathlib import Path
from fractions import Fraction
import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.optimize import linprog
from bs4 import BeautifulSoup
R=Path(sys.argv[1]);O=Path(sys.argv[2]); EDIR=Path(sys.argv[3]); O.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def write_csv(n,rows):
 with (O/n).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
receipt={Path(x['relative_path']).name:x for x in json.loads((R/'SOURCE_VERIFICATION.json').read_text())['files']}
source_names=['309-1256D_standard.zip','312-1256D_standard.zip','206-1256D_documents.zip','309-1256D_documents.zip','312-1256D_documents.zip','ggge1419-sup-0003-ts02.txt','ggge1419-sup-0001-readme.txt']
for n in source_names:
 b=(R/n).read_bytes();assert len(b)==receipt[n]['size_bytes'] and sha(b)==receipt[n]['sha256'],n
 if n.endswith('.zip'):
  with zipfile.ZipFile(R/n) as z:assert z.testzip() is None
publisher=(R/'publisher.htm.html') if (R/'publisher.htm.html').exists() else (R/'publisher.htm');b=publisher.read_bytes();assert len(b)==receipt['publisher.htm']['size_bytes'] and sha(b)==receipt['publisher.htm']['sha256'];
(O/'SOURCE_LOCATORS.json').write_text(json.dumps([receipt[n] for n in source_names]+[receipt['publisher.htm']],indent=2)+'\n')
# Portable replay: load the freshly generated E catalogue, not an archived result.
p=json.loads((Path(__file__).parent.parent/'E'/'protocol.json').read_text()); case_rows=list(csv.DictReader((EDIR/'CASE_CATALOGUE.csv').read_text().splitlines())); old=list(csv.DictReader((EDIR/'OBSERVED_COMPATIBILITY.csv').read_text().splitlines()))
oldmap={(r['case'],float(r['depth_shift_m']),r['profile'],float(r['delta'])):float(r['min_required_E_ms']) for r in old}
profiles={}
for f in source_names[:2]:
 with zipfile.ZipFile(R/f) as z:
  for n in z.namelist():
   nm=Path(n).name
   if nm in {k for c in p['cases'] for k in c['profiles']}:
    lines=z.read(n).decode('ascii').splitlines();assert lines[4].split()[:2]==['DEPTH_WMSF','DTCO'];assert lines[5].split()[:2]==['m','us/ft'];a=np.loadtxt(lines[6:]);assert np.all(np.diff(a[:,0])>0) and np.all(a[:,1]>0) and np.max(np.diff(a[:,0]))<=1;profiles[nm]=(a[:,0],a[:,1]/304.8)
# Exact decimal source parse before any floating conversion; subtract common reference for numerics.
records={}
for l in (R/'ggge1419-sup-0003-ts02.txt').read_text().splitlines()[1:]:
 if not l.strip():continue
 q=l.split();assert len(q)==14;z=float(q[0]);assert z not in records
 m=Fraction(q[2])*1000;ys=[(k+1,Fraction(t)*1000) for k,t in enumerate(q[3:]) if t!='99.9999'];assert ys
 assert abs(sum(v for _,v in ys)/len(ys)-m)<=Fraction(1,20)
 records[z]=(m,ys)
assert len(records)==48 and sum(len(x[1]) for x in records.values())==292

def integrate(n,zs):
 z,d=profiles[n];assert zs.min()>=z.min() and zs.max()<=z.max();c=cumulative_trapezoid(d,z,initial=0);i=np.clip(np.searchsorted(z,zs,side='right')-1,0,len(z)-2);h=zs-z[i];v=c[i]+h*d[i]+.5*h*h*(d[i+1]-d[i])/(z[i+1]-z[i]);return v-v[0]

def threshold(s,lo,hi,d):
 diff=s[None,:]-s[:,None]; deficit=hi[None,:]-lo[:,None]-diff-d*np.abs(diff);i,j=np.unravel_index(np.argmax(deficit),deficit.shape);return max(0,float(deficit[i,j]/2)),i,j

def oracle(s,ys,d):
 n=len(s);A=[];b=[]
 for i,arr in enumerate(ys):
  for y in arr:
   for sg in (-1,1):
    r=np.zeros(n+1);r[i]=sg;r[-1]=-1;A.append(r);b.append(sg*y)
 for i in range(n-1):
  ds=s[i+1]-s[i];assert ds>0
  r=np.zeros(n+1);r[i+1]=1;r[i]=-1;A.extend([r,-r]);b.extend([(1+d)*ds,-(1-d)*ds])
 c=np.zeros(n+1);c[-1]=1;lp=linprog(c,A_ub=A,b_ub=b,bounds=[(None,None)]*n+[(0,None)],method='highs');assert lp.success
 assert np.max(np.array(A)@lp.x-np.array(b))<1e-7
 return lp.fun,lp.x[:-1]
rows=[];scen=[];witness=[]
for case,cr in zip(p['cases'],case_rows):
 assert case['name']==cr['case'];zs=np.array([float(x) for x in cr['common_depths'].split(';')]);assert len(zs)==int(cr['station_count']);ref=records[zs[0]][0];means=np.array([float(records[z][0]-ref) for z in zs]);ys=[np.array([float(v-ref) for k,v in records[z][1]]) for z in zs];lo=np.array([min(a) for a in ys]);hi=np.array([max(a) for a in ys]);nc=sum(map(len,ys))
 for h,n,d in itertools.product(p['depth_scenarios_m'],case['profiles'],p['delta']):
  s=integrate(n,zs+h);e,i,j=threshold(s,lo,hi,d);m,_,_=threshold(s,means,means,d);oldval=oldmap[(case['name'],h,n,d)];assert abs(m-oldval)<1e-9;lp,x=oracle(s,ys,d);assert abs(e-lp)<1e-9;assert e>=m-1e-9
  # Independent expanded ordered-pick audit, including same-station pairs.
  iv=np.repeat(np.arange(len(zs)),[len(a) for a in ys]);yv=np.concatenate(ys);sv=s[iv];diff=sv[None,:]-sv[:,None];ex=max(0,float(np.max(yv[None,:]-yv[:,None]-diff-d*np.abs(diff))/2));assert abs(e-ex)<1e-9
  # Closed-form attainable witness via tight upper envelopes on the directed path metric.
  dif=s[None,:]-s[:,None];D=dif+d*np.abs(dif);pot=np.min((lo+e)[:,None]+D,axis=0);assert np.all(pot>=hi-e-1e-9) and np.all(pot<=lo+e+1e-9);assert np.max(pot[None,:]-pot[:,None]-D)<1e-9
  k1=records[zs[i]][1][int(np.argmin(ys[i]))][0];k2=records[zs[j]][1][int(np.argmax(ys[j]))][0]
  rows.append(dict(case=case['name'],profile=n,depth_shift_m=h,delta=d,station_count=len(zs),individual_picks=nc,mean_required_E_ms=m,all_pick_required_E_ms=e,increase_ms=e-m,lp_E_ms=lp,witness_low_depth_m=zs[i],witness_low_pick_slot=k1,witness_high_depth_m=zs[j],witness_high_pick_slot=k2,within_station_witness=i==j,minimum_row_containment_radius_ms=float(max(hi-lo)/2)))
  for E in p['E_ms']:
   scen.append(dict(case=case['name'],profile=n,depth_shift_m=h,delta=d,E_ms=E,mean_compatible=m<=E+1e-9,all_picks_compatible=e<=E+1e-9))
  for z,latent,low,high in zip(zs,x,lo,hi):
   witness.append(dict(case=case['name'],profile=n,depth_shift_m=h,delta=d,depth_m=z,latent_relative_ms=latent,max_abs_pick_residual_ms=max(abs(latent-low),abs(latent-high)),threshold_ms=e))
assert len(rows)==len(old)==81 and len(scen)==486
write_csv('ALL_PICK_COMPATIBILITY.csv',rows);write_csv('SCENARIOS.csv',scen);write_csv('LP_WITNESSES.csv',witness)
summary=[]
for cr in case_rows:
 case=cr['case'];a=[r for r in rows if r['case']==case and r['depth_shift_m']==0 and r['delta']==p['delta'][1]]
 summary.append(dict(case=case,stations=a[0]['station_count'],picks=a[0]['individual_picks'],mean_E_min=min(r['mean_required_E_ms'] for r in a),mean_E_max=max(r['mean_required_E_ms'] for r in a),all_E_min=min(r['all_pick_required_E_ms'] for r in a),all_E_max=max(r['all_pick_required_E_ms'] for r in a),all_pass_E1=sum(r['all_pick_required_E_ms']<=1+1e-9 for r in a),profiles=len(a)))
write_csv('NOMINAL_SUMMARY.csv',summary)
summary2=[]
for d,E in itertools.product(p['delta'],p['E_ms']):
 a=[r for r in scen if r['delta']==d and r['E_ms']==E];summary2.append(dict(delta=d,E_ms=E,model_shift_cases=len(a),mean_pass=sum(r['mean_compatible'] for r in a),all_pick_pass=sum(r['all_picks_compatible'] for r in a),mean_pass_all_fail=sum(r['mean_compatible'] and not r['all_picks_compatible'] for r in a)))
write_csv('SCENARIO_SUMMARY.csv',summary2)
# Document the source lineage and only assert what actual notes say.
ledger=[]
for fn in source_names[2:5]:
 with zipfile.ZipFile(R/fn) as z:
  for n in sorted(z.namelist()):
   if 'info-std' not in n and 'info-vsp' not in n:continue
   raw=z.read(n);s=BeautifulSoup(raw,'html.parser').get_text(' ',strip=True)
   assert '3643.5' in s
   ledger.append(dict(archive=fn,member=n,sha256=sha(raw),mentions_driller_datum='3645.4' in s,mentions_manual_depth_matching='manually' in s,mentions_VSP_calibration=bool(__import__('re').search(r'VSP.{0,80}calibrat|calibrat.{0,80}VSP',s,__import__('re').I)),status='documentary only; absence of explicit calibration statement is not proof of absence'))
write_csv('SOURCE_NOTE_LEDGER.csv',ledger)
# Controls: incompatible repeats at one station even with delta>0; exact feasible latent path with multiple consistent readings.
s=np.array([0.,10.]);q=[np.array([0.,3.]),np.array([10.])];e,*_=threshold(s,np.array([min(a) for a in q]),np.array([max(a) for a in q]),0.1);assert e==1.5 and abs(oracle(s,q,0.1)[0]-e)<1e-9
q=[np.array([0.,0.]),np.array([10.,10.])];e,*_=threshold(s,np.array([min(a) for a in q]),np.array([max(a) for a in q]),0.);assert e==0 and oracle(s,q,0.)[0]==0
out={'regenerated_parent':'E','source_checks':len(source_names)+1,'zip_checks':5,'s2_rows':len(records),'s2_picks':292,'mean_baseline_reproduced':len(rows),'independent_all_pick_LP_checks':len(rows),'max_lp_difference_ms':max(abs(r['all_pick_required_E_ms']-r['lp_E_ms']) for r in rows),'expanded_pick_pair_checks':len(rows),'envelope_witness_checks':len(rows),'scenario_rows':len(scen),'negative_positive_controls':2,'nominal_summary':summary,'nonzero_delta_E1': [x for x in summary2 if x['delta']!=0 and x['E_ms']==1],'status':'conditional retrospective, not physical calibration or independent field validation'}
(O/'VERIFICATION.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
