"""A3.1 read-only source reconstruction. Python 3, numpy, scipy. See frozen protocol.md."""
from pathlib import Path
import sys, zipfile, xml.etree.ElementTree as ET, collections as co, hashlib, math, csv, json, itertools, time
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import linprog
P=Path(sys.argv[1]); OUT=Path(sys.argv[2] if len(sys.argv)>2 else '.'); OUT.mkdir(exist_ok=True,parents=True)
assert hashlib.sha256(P.read_bytes()).hexdigest()=='932be378481ecf1dabb157b1c18577d0caa192d26a6f761e855daa11b4ce4ce7'
assert hashlib.sha256(Path(__file__).with_name('protocol.md').read_bytes()).hexdigest()==Path(__file__).with_name('protocol.sha256').read_text().split()[0]
ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
with zipfile.ZipFile(P) as z:
 assert z.testzip() is None
 ss=[''.join(t.text or '' for t in si.findall('.//m:t',ns)) for si in ET.fromstring(z.read('xl/sharedStrings.xml'))]
 def rows():
  for row in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).findall('m:sheetData/m:row',ns)[1:]:
   d={}
   for c in row.findall('m:c',ns):
    v=c.find('m:v',ns)
    if v is not None and v.text is not None: d[''.join(x for x in c.get('r') if x.isalpha())]=ss[int(v.text)] if c.get('t')=='s' else v.text
   yield d
 data=list(rows())
def num(x):
 try:
  a=float(x); return a if math.isfinite(a) else None
 except (ValueError,TypeError): return None
def texts(rows,k): return sorted({d.get(k,'').strip() for d in rows}-{''})
def write_csv(name,rs):
 if not rs: return
 with open(OUT/name,'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
def write_json(name,a): (OUT/name).write_text(json.dumps(a,indent=2,allow_nan=False,default=lambda x:x.item())+'\n')
by=co.defaultdict(list)
for d in data: by[d['AM']].append(d)
ledger=[]; candidates=co.defaultdict(list)
for s,ds in sorted(by.items()):
 w=texts(ds,'B'); prov=texts(ds,'E'); dev=texts(ds,'M'); pr=prov[0] if len(prov)==1 else ('MIXED' if prov else 'UNKNOWN'); depth=co.defaultdict(list); invalid=0
 for d in ds:
  x,y=num(d.get('AJ')),num(d.get('AG'))
  if x is None or y is None: invalid+=1;continue
  depth[x].append((y,d['AL']))
 valid=[(x,*sorted(v)[0]) for x,v in sorted(depth.items())]
 reason='ELIGIBLE'
 if dev!=['Vertical']: reason='NOT_VERTICAL'
 elif len(w)!=1: reason='AMBIGUOUS_WELL_ID'
 elif any(max(t[0] for t in v)-min(t[0] for t in v)>1e-6 for v in depth.values()): reason='CONFLICTING_DEPTH'
 elif any(b[1]<=a[1] for a,b in zip(valid,valid[1:])): reason='NONINCREASING_TIME'
 elif len(valid)<7: reason='FEWER_THAN_7_DEPTHS'
 row=dict(survey=s,well=w[0] if len(w)==1 else '|'.join(w),province=pr,deviation='|'.join(dev),rows=len(ds),invalid_rows=invalid,distinct_depths=len(valid),duplicate_depth_rows=len(ds)-invalid-len(valid),status=reason)
 ledger.append(row)
 if reason=='ELIGIBLE': candidates[w[0]].append((s,pr,valid,row))
selected=[]
for w,cs in candidates.items():
 cs.sort(key=lambda a:(-len(a[2]),a[0])); s,pr,v,r=cs[0];r['status']='SELECTED'
 for a in cs[1:]: a[3]['status']='SECONDARY_SURVEY'
 selected.append((w,s,pr,v))
selected.sort(key=lambda a:hashlib.sha256(('earthQ-A3.1-2026-11-28|'+a[0]).encode()).hexdigest())
assert len(selected)>150
write_csv('survey_dispositions.csv',ledger)
well_data=[]; masks=[]
for k,(w,s,pr,v) in enumerate(selected):
 z=np.array([a[0] for a in v]); t=np.array([a[1] for a in v]); n=len(v)
 obs=np.array(sorted(set(range(0,n,3))|{n-1})); h=np.array(sorted(set(range(n))-set(obs))); assert len(h)>0
 ref=np.interp(z,z[obs],t[obs]); pred=PchipInterpolator(z[obs],t[obs])(z)
 bracket=np.searchsorted(obs,h); L=obs[bracket-1]; R=obs[bracket]; slope=(t[R]-t[L])/(z[R]-z[L]); scale=np.minimum(ref[h]-t[L],t[R]-ref[h]); assert min(scale)>0
 slopes=np.diff(t)/np.diff(z); refslopes=np.diff(ref)/np.diff(z); ratio=slopes/refslopes
 part='CAL' if k<150 else 'TEST'
 d=dict(well=w,survey=s,province=pr,part=part,z=z,t=t,obs=obs,h=h,L=L,R=R,ref=ref,pred=pred,scale=scale,slope=slope,ratio=ratio,measurement=[a[2] for a in v],scores={'earthQ_slope':float(np.max(abs(ratio-1))),'linear_scaled':float(np.max(abs(t[h]-ref[h])/scale)),'PCHIP_scaled':float(np.max(abs(t[h]-pred[h])/scale)),'PCHIP_unscaled':float(np.max(abs(t[h]-pred[h])))})
 well_data.append(d)
 for i,a in enumerate(v): masks.append(dict(well=w,survey=s,province=pr,part=part,measurement=a[2],index=i,depth_m=a[0],retained=int(i in obs)))
write_csv('mask_registry.csv',masks)
write_csv('well_scores.csv',[{k:d[k] for k in ('well','survey','province','part')}|{'retained':len(d['obs']),'hidden':len(d['h'])}|d['scores'] for d in well_data])
METHODS=['earthQ_slope','linear_scaled','PCHIP_scaled','PCHIP_unscaled','monotone_bracket']
def quantile(ds,key):
 n=len(ds); rank=math.ceil(.95*(n+1)); assert rank<=n
 return sorted(d['scores'][key] for d in ds)[rank-1]
def physical(tl,tr,dx,dy,s,q):
 low=np.maximum(tl+np.maximum(0,1-q)*s*dx,tr-(1+q)*s*dy)
 up=np.minimum(tl+(1+q)*s*dx,tr-np.maximum(0,1-q)*s*dy)
 return low,up
def eval_split(cal,tes,label):
 q={m:quantile(cal,m) for m in METHODS[:-1]}; out=[]; added=[]; lp_checks=0; max_lp_error=0.; eq_checks=0; max_eq_error=0.
 for d in tes:
  z,t,h,L,R,ref,pred,scale,s=[d[k] for k in ('z','t','h','L','R','ref','pred','scale','slope')]; tl,tr=t[L],t[R]; dx,dy=z[h]-z[L],z[R]-z[h]; y=t[h]
  lo,hi=physical(tl,tr,dx,dy,s,q['earthQ_slope']); assert np.all(lo<=hi+1e-8)
  # Unclipped target-calibrated earthQ algebraic equivalence check.
  qt=q['linear_scaled']; e_lo=np.maximum(tl+(1-qt)*s*dx,tr-(1+qt)*s*dy);e_hi=np.minimum(tl+(1+qt)*s*dx,tr-(1-qt)*s*dy)
  max_eq_error=max(max_eq_error,float(np.max(abs(e_lo-(ref[h]-qt*scale)))),float(np.max(abs(e_hi-(ref[h]+qt*scale)))));eq_checks+=len(h)
  pairs={'earthQ_slope':(lo,hi,(lo+hi)/2),'linear_scaled':(ref[h]-qt*scale,ref[h]+qt*scale,ref[h]),'PCHIP_scaled':(pred[h]-q['PCHIP_scaled']*scale,pred[h]+q['PCHIP_scaled']*scale,pred[h]),'PCHIP_unscaled':(pred[h]-q['PCHIP_unscaled'],pred[h]+q['PCHIP_unscaled'],pred[h]),'monotone_bracket':(tl,tr,(tl+tr)/2)}
  # Independent 2-increment LP, first hidden target in every test well.
  a,b=float(dx[0]),float(dy[0]); sl,sh=max(0,1-q['earthQ_slope'])*s[0],(1+q['earthQ_slope'])*s[0]; bounds=[(sl*a,sh*a),(sl*b,sh*b)]
  lres=linprog([1,0],A_eq=[[1,1]],b_eq=[tr[0]-tl[0]],bounds=bounds,method='highs');ures=linprog([-1,0],A_eq=[[1,1]],b_eq=[tr[0]-tl[0]],bounds=bounds,method='highs');assert lres.success and ures.success
  max_lp_error=max(max_lp_error,abs(tl[0]+lres.fun-lo[0]),abs(tl[0]-ures.fun-hi[0]));lp_checks+=2
  for m,(a,b,p) in pairs.items():
   for j,i in enumerate(h):
    miss=max(float(a[j]-y[j]),float(y[j]-b[j]),0.); width=float(b[j]-a[j]); out.append(dict(split=label,well=d['well'],survey=d['survey'],province=d['province'],measurement=d['measurement'][i],index=int(i),depth_m=float(z[i]),observed_ms=float(y[j]),left_depth_m=float(z[L[j]]),right_depth_m=float(z[R[j]]),method=m,lower_ms=float(a[j]),upper_ms=float(b[j]),point_ms=float(p[j]),width_ms=width,absolute_error_ms=float(abs(p[j]-y[j])),covered=int(miss<=1e-8),miss_ms=miss,interval_score=width+40*miss))
  # Additional known measurement, selected using only hidden depths. Reference frozen.
  j=int(np.argmin(abs(z[h]-np.median(z[h])))); i=h[j]; keep=np.arange(len(h))!=j
  if not np.any(keep): continue
  comp=bool(lo[j]-1e-8<=y[j]<=hi[j]+1e-8)
  a2=lo.copy();b2=hi.copy(); newobs=np.sort(np.append(d['obs'],i)); br=np.searchsorted(newobs,h[keep]); l2=newobs[br-1]; r2=newobs[br]
  # Added point is inside one original segment, never changes reference on any segment.
  if comp:
   a2[keep],b2[keep]=physical(t[l2],t[r2],z[h[keep]]-z[l2],z[r2]-z[h[keep]],s[keep],q['earthQ_slope']); assert np.all(a2[keep]>=lo[keep]-1e-7) and np.all(b2[keep]<=hi[keep]+1e-7) and np.all(a2[keep]<=b2[keep]+1e-7)
  added.append(dict(split=label,well=d['well'],province=d['province'],selected_measurement=d['measurement'][i],depth_m=float(z[i]),compatible=int(comp),remaining_targets=int(sum(keep)),worst_width_before_ms=float(np.max((hi-lo)[keep])),worst_width_after_ms=float(np.max((b2-a2)[keep])) if comp else '',mean_width_before_ms=float(np.mean((hi-lo)[keep])),mean_width_after_ms=float(np.mean((b2-a2)[keep])) if comp else '',remaining_all_covered=int(np.all((y[keep]>=a2[keep]-1e-8)&(y[keep]<=b2[keep]+1e-8))) if comp else ''))
 assert max_eq_error<1e-7 and max_lp_error<1e-7
 summary=[]
 def metric(rs):
  group=co.defaultdict(list)
  for r in rs: group[r['well']].append(r)
  return dict(wells=len(group),targets=len(rs),well_all_covered=sum(all(r['covered'] for r in g) for g in group.values()),wells_failed=sum(not all(r['covered'] for r in g) for g in group.values()),well_coverage_pct=100*np.mean([all(r['covered'] for r in g) for g in group.values()]),target_coverage_pct=100*np.mean([r['covered'] for r in rs]),target_misses=sum(1-r['covered'] for r in rs),mean_width_ms=np.mean([r['width_ms'] for r in rs]),median_width_ms=np.median([r['width_ms'] for r in rs]),equal_well_mean_width_ms=np.mean([np.mean([r['width_ms'] for r in g]) for g in group.values()]),mae_ms=np.mean([r['absolute_error_ms'] for r in rs]),equal_well_mae_ms=np.mean([np.mean([r['absolute_error_ms'] for r in g]) for g in group.values()]),mean_interval_score=np.mean([r['interval_score'] for r in rs]))
 for m in METHODS:
  rs=[r for r in out if r['method']==m]; summary.append(dict(split=label,province='ALL',method=m)|metric(rs))
  for pr in sorted(set(r['province'] for r in rs)):
   summary.append(dict(split=label,province=pr,method=m)|metric([r for r in rs if r['province']==pr]))
 comp=[a for a in added if a['compatible']]; before=np.array([a['worst_width_before_ms'] for a in comp]); after=np.array([a['worst_width_after_ms'] for a in comp]); valid=before>1e-12
 stats=dict(calibration_wells=len(cal),test_wells=len(tes),rank=math.ceil(.95*(len(cal)+1)),quantiles=q,all_segment_slope_wells=sum(np.all((d['ratio']>=max(0,1-q['earthQ_slope'])-1e-10)&(d['ratio']<=1+q['earthQ_slope']+1e-10)) for d in tes),equivalence_targets=eq_checks,equivalence_max_error_ms=max_eq_error,lp_checks=lp_checks,lp_max_error_ms=max_lp_error,addition_wells=len(added),addition_compatible=len(comp),addition_worst_width_mean_before_ms=float(before.mean()),addition_worst_width_mean_after_ms=float(after.mean()),addition_worst_width_mean_pct_reduction=float(100*np.mean(1-after[valid]/before[valid])),addition_worst_width_strictly_reduced=int(np.sum(after<before-1e-8)),addition_remaining_all_covered=sum(a['remaining_all_covered'] for a in comp))
 return out,summary,stats,added
cal=[d for d in well_data if d['part']=='CAL']; tes=[d for d in well_data if d['part']=='TEST']; assert not ({d['well'] for d in cal}&{d['well'] for d in tes})
r,m,s,a=eval_split(cal,tes,'primary'); r2,m2,s2,a2=eval_split([d for d in well_data if d['province']!='Otway'],[d for d in well_data if d['province']=='Otway'],'Otway_holdout')
write_csv('target_results.csv',r+r2); write_csv('metrics.csv',m+m2);write_csv('added_reading.csv',a+a2);write_csv('earthQ_failures.csv',[x for x in r+r2 if x['method']=='earthQ_slope' and not x['covered']]);
counts=dict(source_rows=len(data),surveys=len(by),survey_status=dict(co.Counter(d['status'] for d in ledger)),selected_wells=len(well_data),primary=s,Otway_holdout=s2)
write_json('summary.json',counts)
print(json.dumps(counts,indent=2,default=lambda x:x.item()));print('\nALL METRICS:');print(json.dumps([d for d in m+m2 if d['province']=='ALL'],indent=2,default=lambda x:x.item()))
