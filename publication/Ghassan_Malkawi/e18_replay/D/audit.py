"""Private 1256D documentary and conditional nominal-coordinate audit.
Run: python audit.py INPUT_ROOT OUTPUT_ROOT. Original files stay untouched.
Inputs: names listed in SOURCE_LOCATORS.json; connector may append .html to .htm.
"""
import csv,json,re,sys,hashlib,zipfile,itertools,statistics
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal
import numpy as np
from bs4 import BeautifulSoup
from scipy.integrate import cumulative_trapezoid
R=Path(sys.argv[1]); O=Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True)
def h(b):return hashlib.sha256(b).hexdigest()
def file(n):
 p=R/n
 if not p.exists() and n.endswith('.htm'):p=R/(n+'.html')
 return p
manifest=json.loads(file('SOURCE_VERIFICATION.json').read_text())['files']
select=['ggge1419-sup-0001-readme.txt','ggge1419-sup-0002-ts01.txt','ggge1419-sup-0003-ts02.txt','Geochem Geophys Geosyst - 2008 - Swift - Velocity structure of upper ocean crust at Ocean Drilling Program Site 1256.pdf','101_t5.htm','103_t55.htm','103_6.htm','102_9.htm']+[f'{i}-1256D_{k}.zip' for i in (206,309,312) for k in ('documents','standard')]+[f'{i}-1256D_vsp_ascii.zip' for i in (206,312)]
loc=[]; docs={}; member=[]
for n in select:
 m=[x for x in manifest if Path(x['relative_path']).name==n];assert len(m)==1,n
 b=file(n).read_bytes();assert len(b)==m[0]['size_bytes'] and h(b)==m[0]['sha256'],n
 loc.append({**m[0],'local_filename':n})
 if n.endswith('.zip'):
  with zipfile.ZipFile(file(n)) as z:
   assert z.testzip() is None
   for i in z.infolist():
    if i.is_dir():continue
    b=z.read(i);member.append(dict(archive=n,member=i.filename,bytes=len(b),sha256=h(b)))
    nm=Path(i.filename).name
    if ('info-std' in nm or 'info-vsp' in nm or 'stacks-summary' in nm or 'shots-summary' in nm or ('dsi' in nm and 'misc' not in nm and 'sgt' not in nm and nm.endswith('.dat'))):
     assert nm not in docs;docs[nm]=b
(O/'SOURCE_LOCATORS.json').write_text(json.dumps(loc,indent=2)+'\n')
def write(name,rows):
 with (O/name).open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
write('ZIP_MEMBER_INTEGRITY.csv',member)
# Exact printed-decimal arithmetic; sentinel 99.9999 means no pick.
picks={}; station=[]; pickrows=[]; qa=[]
for tag,fn in [('206',select[1]),('312',select[2])]:
 rows=[]
 for line_no,line in enumerate(file(fn).read_text().splitlines()[1:],2):
  if not line.strip():continue
  q=line.split();assert len(q)==14,(tag,line_no,len(q))
  z,v,mean=map(F,q[:3]);p=[(k,F(x)) for k,x in enumerate(q[3:],1) if x!='99.9999']; assert p
  vals=[x for _,x in p]; n=len(vals);a=sum(vals)/n;span=(max(vals)-min(vals))*1000
  assert abs(a-mean)<=F(1,20000)
  # independent numpy arithmetic
  arr=np.array([float(x) for x in vals]);assert abs(np.mean(arr)-float(a))<1e-12;assert abs(np.ptp(arr)*1000-float(span))<1e-9
  row=dict(campaign=tag,line=line_no,depth_m=float(z),reported_mean_s=float(mean),individual_count=n,missing_slots=11-n,mean_s=float(a),mean_minus_reported_ms=float((a-mean)*1000),range_ms=float(span),minimum_equal_radius_ms=float(span/2),inverted_velocity_km_s=float(v),velocity_missing=v==F('99.999'))
  rows.append(row)
  for slot,x in p:pickrows.append(dict(campaign=tag,depth_m=float(z),source_line=line_no,slot=slot,owt_s=float(x)))
 picks[tag]=rows;station+=rows
write('SWIFT_STATION_SPREAD.csv',station);write('SWIFT_INDIVIDUAL_PICKS.csv',pickrows)
summary={}
for tag,rows in picks.items():
 summary[tag]={'station_rows':len(rows),'individual_picks':sum(x['individual_count'] for x in rows),'missing_slots':sum(x['missing_slots'] for x in rows),'median_range_ms':statistics.median(x['range_ms'] for x in rows),'max_range_ms':max(x['range_ms'] for x in rows),'range_gt_1ms':sum(x['range_ms']>1 for x in rows),'mean_rounding_pass':len(rows)}
# Exact source-table equality, missingness stays missing.
def htmltab(fn):
 s=BeautifulSoup(file(fn).read_bytes(),'html.parser');return [[c.get_text(' ',strip=True) for c in tr.find_all(['td','th'])] for tr in s.find('table').find_all('tr')]
t5,t55=htmltab('101_t5.htm'),htmltab('103_t55.htm');assert t5==t55
write('IODP_T5_T55_IDENTICAL.csv',[dict(station=a[0],depth_mbsf=a[1],twt_ms=a[2],interval_velocity_km_s=a[3]) for a in t5[1:]])
# Documentary join: compare source-declared bottom-felt subtraction (312); 206 is a *post hoc numerical relation only*.
stacks={}
for tag in ('206','312'):
 nm=next(n for n in docs if n.startswith(tag) and 'stacks-summary' in n)
 rows=[]
 for ln,line in enumerate(docs[nm].decode('latin1').splitlines(),1):
  q=line.split()
  if tag=='206' and len(q)==4 and re.match(r'^\d+-\d+-\d+:',q[1]): rows.append((F(q[0]),F(q[3]),ln,q[1],''))
  if tag=='312' and len(q)==6 and re.match(r'^\d+-\d+-\d+:',q[2]): rows.append((F(q[3])-F('3645.4'),F(q[4]),ln,q[2],q[1]))
 stacks[tag]=rows
cross=[]
for tag,rr in picks.items():
 for x in rr:
  z=F(str(x['depth_m'])); mean=F(str(x['reported_mean_s'])); candidates=[r for r in stacks[tag] if (abs(z-r[0])<=F('.05') if tag=='312' else z-r[0]==F('.6'))]
  status='unique_display_match_312' if tag=='312' and len(candidates)==1 else 'unique_posthoc_plus_0.6_206' if tag=='206' and len(candidates)==1 else 'HOLD_no_unique_match'
  r=candidates[0] if len(candidates)==1 else None
  cross.append(dict(campaign=tag,swift_depth_m=float(z),status=status,stack_depth_m=float(r[0]) if r else '',stack_line=r[2] if r else '',record_time=r[3] if r else '',shot_no=r[4] if r else '',depth_difference_m=float(z-r[0]) if r else '',swift_minus_stack_ms=float((mean-r[1])*1000) if r else ''))
write('SWIFT_STACK_CROSSWALK.csv',cross)
# Explicit nominal reoccupation candidates only; no fit or declared same-physical-station pair.
reoc=[]
for a,b in [(609.6,610.6),(699.6,700.7),(729.1,732.7),(729.7,732.7)]:
 x=next(x for x in picks['206'] if x['depth_m']==a);y=next(x for x in picks['312'] if x['depth_m']==b)
 reoc.append(dict(leg206_depth=a,exp312_depth=b,depth_difference_m=round(b-a,4),difference_of_displayed_mean_ms=float((F(str(y['reported_mean_s']))-F(str(x['reported_mean_s'])))*1000),status='HOLD_nonidentical_depth_and_source_configuration'))
write('REOCCUPATION_CANDIDATES.csv',reoc)
# Source-native numerical profile audit (not raw waveform replay). DTCO us/ft; VCO km/s.
profiles={}; inventory=[]; reciprocals=0
for n,b in sorted(docs.items()):
 if not n.endswith('.dat'):continue
 ls=b.decode('ascii').splitlines();cols=ls[4].split();units=ls[5].split();assert cols[:2]==['DEPTH_WMSF','DTCO'] and units[:2]==['m','us/ft'];assert units[cols.index('VCO')]=='km/s'
 a=np.loadtxt(ls[6:]);z=a[:,0];d=a[:,1];v=a[:,cols.index('VCO')];valid=np.isfinite(d)&(d>0)&np.isfinite(v)&(v>0);assert np.all(np.diff(z)>0)
 # rounding compatibility of positive reciprocal quantities (not an independent velocity measurement)
 rp=(304.8/(d[valid]+.00005)<=v[valid]+.00005+1e-12)&(304.8/(d[valid]-.00005)>=v[valid]-.00005-1e-12)
 # contiguous valid support, no extrapolation and no interpolation across invalid rows
 ix=np.flatnonzero(valid);spans=np.split(ix,np.where(np.diff(ix)!=1)[0]+1);assert len(spans)==1
 z,d=z[ix],d[ix];profiles[n]=(z,d);reciprocals+=int(rp.sum());inventory.append(dict(file=n,rows=len(a),valid=int(valid.sum()),invalid=int((~valid).sum()),top_m=float(z[0]),bottom_m=float(z[-1]),min_dtco=float(d.min()),max_dtco=float(d.max()),reciprocal_rounding_compatible=int(rp.sum()),lineage='dependent_reprocessed_control' if 'proc2008' in n else 'named_standard_DSI_pass',sha256=h(b)))
write('SONIC_PROFILE_INVENTORY.csv',inventory)
# Finite catalogue: common nominal depth labels only. Every pair of named passes, 2008 dependent control separated.
# Integral of linear slowness interpolant, evaluated independently with merged trapezoid knots.
def integral(z,d,a,b):
 assert z[0]<=a<=b<=z[-1]
 zz=np.r_[a,z[(z>a)&(z<b)],b];return float(np.trapezoid(np.interp(zz,z,d),zz)/304.8)
def primitive(z,d,x):
 q=np.searchsorted(z,x,side='right')-1;q=min(q,len(z)-2);dx=x-z[q];c=cumulative_trapezoid(d,z,initial=0);return (c[q]+dx*d[q]+.5*dx**2*(d[q+1]-d[q])/(z[q+1]-z[q]))/304.8
pair=[];checks=0
for a,b in itertools.combinations(profiles,2):
 za,da=profiles[a];zb,db=profiles[b];lo=max(269.,za[0],zb[0]);hi=min(za[-1],zb[-1]);
 if lo>=hi:continue
 for tag,rr in picks.items():
  depths=[r['depth_m'] for r in rr if lo<=r['depth_m']<=hi];
  if len(depths)<2:continue
  anchor=depths[0]; dif=[]
  for q in depths:
   p=integral(za,da,anchor,q);s=integral(zb,db,anchor,q);assert abs(p-(primitive(za,da,q)-primitive(za,da,anchor)))<1e-9;assert abs(s-(primitive(zb,db,q)-primitive(zb,db,anchor)))<1e-9;checks+=2;dif.append(p-s)
  pair.append(dict(profile_a=a,profile_b=b,station_catalogue=tag,common_lower_m=lo,common_upper_m=hi,station_count=len(depths),station_depths=';'.join(map(str,depths)),anchor_m=anchor,max_abs_anchored_difference_ms=max(abs(x) for x in dif),difference_range_ms=max(dif)-min(dif),fixed_offset_overlap_E_ms=max(abs(x) for x in dif)/2,free_offset_overlap_E_ms=(max(dif)-min(dif))/4,status='HOLD_dependent_control' if 'proc2008' in a+b else 'HOLD_nominal_coordinates_lineage_geometry'))
write('NOMINAL_PROFILE_PAIR_DIAGNOSTICS.csv',pair)
# 312 three distinct standard pass labels jointly covered on S2
native=[k for k in profiles if k.startswith('312') and 'proc2008' not in k];lo=max(269.,*[profiles[k][0][0] for k in native]);hi=min(profiles[k][0][-1] for k in native);triple=[r['depth_m'] for r in picks['312'] if lo<=r['depth_m']<=hi];
# Exact station-number crosswalk between preliminary HTML and one-way stack records.
# This tests numeric identities, not a physical relabelling of the source table.
sm={r[4]:r for r in stacks['312']};assert len(sm)==len(stacks['312']); tjoins=[]
for station_no,depth,tt,vv in t5[1:]:
 if tt=='—':continue
 r=sm[station_no];q=F(tt);one=r[1]*1000;two=2*one
 tjoins.append(dict(station=station_no,table_depth_m=depth,stack_depth_minus_driller_seafloor_m=float(r[0]),table_label='Two-way traveltime (ms)',table_value_ms=float(q),stack_one_way_ms=float(one),table_minus_owt_ms=float(q-one),table_minus_twice_owt_ms=float(q-two),owt_rounding_match=abs(q-one)<=F('.05'),twt_rounding_match=abs(q-two)<=F('.05'),source_line=r[2]))
write('T5_T55_TIME_SEMANTIC_CROSSWALK.csv',tjoins)
assert len(tjoins)==43 and all(r['owt_rounding_match'] and not r['twt_rounding_match'] for r in tjoins)
# 206 shot-level *depth labels* add an exact numeric mapping for the 13th Swift row,
# but no one-to-one shot correspondence (published slot IDs absent).
ss=docs['206-1256D_wst-shots-summary.txt'].decode('latin1').splitlines();sd={}
for l in ss:
 q=l.split()
 if len(q)==4 and re.match(r'^\d+-\d+-\d+:',q[1]):sd[F(q[0])]=sd.get(F(q[0]),0)+1
sr=[]
for r in picks['206']:
 q=F(str(r['depth_m']))-F('.6');sr.append(dict(swift_depth_m=r['depth_m'],numeric_candidate_shot_depth_m=float(q),field_shot_rows=sd.get(q,0),swift_pick_count=r['individual_count'],status='posthoc_depth_label_relation_only' if q in sd else 'HOLD'))
write('LEG206_SHOT_DEPTH_LABELS.csv',sr)
# Three-way simultaneous overlap of fixed anchored nominal profiles (no assumption
# that pairwise overlap alone establishes joint overlap). Free offsets not required
# for this witness; y at each station is the midpoint of the min/max predictions.
pred=np.array([[integral(*profiles[k],triple[0],q) for q in triple] for k in native]); y=(pred.max(axis=0)+pred.min(axis=0))/2;t=float(np.max(np.ptp(pred,axis=0))/2)
assert np.max(np.abs(pred-y))<=t+1e-10
# Independent minimax LP: variables y_j and t; each residual has both inequalities.
from scipy.optimize import linprog
A=[];B=[]
for k in range(len(native)):
 for j in range(len(triple)):
  r=np.zeros(len(triple)+1);r[j]=1;r[-1]=-1;A.append(r);B.append(pred[k,j]);r=r.copy();r[j]=-1;A.append(r);B.append(-pred[k,j])
lp=linprog([0]*len(triple)+[1],A_ub=A,b_ub=B,bounds=[(None,None)]*len(triple)+[(0,None)],method='highs');assert lp.success and abs(lp.fun-t)<1e-9
write('TRIPLE_FIXED_ANCHOR_OVERLAP_WITNESS.csv',[dict(depth_m=z,**{k:float(pred[i,j]) for i,k in enumerate(native)},common_observation_ms=float(y[j]),max_residual_ms=float(np.max(np.abs(pred[:,j]-y[j])))) for j,z in enumerate(triple)])
summary.update({'T5_T55_OWT_numeric_matches':sum(r['owt_rounding_match'] for r in tjoins),'T5_T55_TWT_numeric_matches':sum(r['twt_rounding_match'] for r in tjoins),'T5_T55_max_abs_OWT_difference_ms':max(abs(r['table_minus_owt_ms']) for r in tjoins),'206_posthoc_shot_depth_label_matches':sum(r['field_shot_rows']>0 for r in sr),'206_field_shot_rows':sum(sd.values()),'312_triple_fixed_anchor_overlap_E_ms':t,'312_triple_independent_LP_E_ms':lp.fun})
summary.update({'source_files_verified':len(loc),'zip_archives_crc_pass':sum(n.endswith('.zip') for n in select),'zip_members_verified':len(member),'t5_t55_rows':len(t5)-1,'t5_finite_twt':sum(r[2]!='—' for r in t5[1:]),'stack_rows':{t:len(r) for t,r in stacks.items()},'unique_crosswalk':{t:sum(r['campaign']==t and r['status'].startswith('unique') for r in cross) for t in picks},'sonic_profiles':len(inventory),'sonic_total_rows':sum(r['rows'] for r in inventory),'sonic_valid_rows':sum(r['valid'] for r in inventory),'sonic_reciprocal_rounding_compatible':reciprocals,'pair_diagnostic_cases':len(pair),'independent_integral_checks':checks,'312_triple_common_range_m':[float(lo),float(hi)],'312_triple_nominal_stations':triple,'admission':'HOLD physical coordinate/time-origin and dependency/rights; no independent field validation or k=2 ranking'})
(O/'SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
