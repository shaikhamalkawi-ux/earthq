from pathlib import Path
import argparse, csv, json, hashlib, zipfile, struct, itertools, datetime as dt, re
import numpy as np
from segy_reader import traces

def digest(b):return hashlib.sha256(b).hexdigest()
def write_csv(path, rows):
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def corr(a,b,start,end,maxlag):
 a=a[start:end].astype(float);a-=a.mean();v=np.linalg.norm(a)
 if v<=0:return None,0.
 B=np.stack([b[start+l:end+l] for l in range(-maxlag,maxlag+1)]).astype(float)
 B-=B.mean(axis=1)[:,None];den=np.linalg.norm(B,axis=1)*v
 cc=np.divide(B@a,den,out=np.full(len(den),-np.inf),where=den>0)
 idx=int(np.argmax(cc));c=float(cc[idx]);l=idx-maxlag
 if not np.isfinite(c) or np.sum(np.isclose(cc,c,atol=1e-12,rtol=0))!=1 or abs(l)==maxlag or c<0.8:return None,c
 return l,c

def gate(a,b,center,windows,mlag):
 lags=[];cs=[]
 for l,u in windows:
  st,en=center+l,center+u
  assert st-mlag>=0 and en+mlag<=len(a)==len(b)
  f,c=corr(a,b,st,en,mlag);r,d=corr(b,a,st,en,mlag)
  cs.extend([c,d]);lags.extend([f,None if r is None else -r])
 if any(l is None for l in lags) or max(lags)-min(lags)>1:return None,min(cs)
 return lags[0],min(cs)

def main(root,out):
 out.mkdir(exist_ok=True,parents=True); inv=[];summary=[];pairrows=[]; shotrows=[]; stackrows=[];controls={'archive_hashes':0,'decoded_files':0,'scalar_sample_checks':0,'component_identity_checks':0,'shot_source_matches':0,'stack_component_checks':0,'processed_raw_stack_matches':0,'clock_offset_scan':{},'header_pairing':{},'pair_count':0,'trace_header_checks':0}
 meta=zipfile.ZipFile(root/'114_earthQ_E1_metadata.zip');expected={r['file'].split('\\')[-1]:r['sha256'].lower() for r in csv.DictReader(meta.read('SHA256SUMS.csv').decode().splitlines())}
 for well,pref in [('1247B','204-1247B'),('U1421A','341-U1421A')]:
  path=root/(pref+'_vsp_segy.zip');assert digest(path.read_bytes())==expected[path.name];controls['archive_hashes']+=1
  z=zipfile.ZipFile(path);assert z.testzip() is None
  a_path=root/(pref+'_vsp_ascii.zip');assert digest(a_path.read_bytes())==expected[a_path.name];controls['archive_hashes']+=1
  az=zipfile.ZipFile(a_path);assert az.testzip() is None
  files={}
  for n in z.namelist():
   raw=z.read(n);role='other_product_retained_not_analyzed';num=0;ns=0
   if n.endswith('.segy'):
    H,X=traces(raw);num,ns=X.shape;controls['decoded_files']+=1
    for i in range(num):
     off=3600+i*(240+4*ns);assert struct.unpack_from('>H',raw,off+114)[0]==ns;assert struct.unpack_from('>H',raw,off+116)[0]==1000;controls['trace_header_checks']+=1
    for i in sorted(set([0,num//2,num-1])):
     off=3600+i*(240+4*ns);assert struct.unpack_from('>H',raw,off+114)[0]==ns;assert struct.unpack_from('>H',raw,off+116)[0]==1000
     for k in sorted(set([0,1,ns//2,ns-1])):
      w=int.from_bytes(raw[off+240+k*4:off+244+k*4],'big');v=(-1 if w>>31 else 1)*((w&0xffffff)/16777216)*(16.0**(((w>>24)&127)-64));assert v==X[i,k];controls['scalar_sample_checks']+=1
    files[n]=(H,X)
    if ('vertical-' in n and well=='1247B') or ('raw_' in n and well=='U1421A'):role='matched_analysis_product'
    if 'geo_wavefield_' in n and 'raw_' not in n:role='processed_stack_identity_control'
   inv.append(dict(well=well,member=n,bytes=len(raw),sha256=digest(raw),traces=num,samples=ns,role=role))
  def get(pat):return next(v for n,v in files.items() if pat in n)
  pat='vertical-shots-traces-' if well=='1247B' else 'raw_shot_geo_'
  h,x=get(pat+'x');hy,y=get(pat+'y');hz,zz=get(pat+'z');hs,s=get('vertical-surface' if well=='1247B' else 'raw_shot_s1')
  sp='vertical-stacks-traces-' if well=='1247B' else 'raw_stack_geo_';kx,xx=get(sp+'x');ky,yy=get(sp+'y');k,zs=get(sp+'z')
  ident=lambda a:(a['seq'],a['id'],a['clock'],a['depth'],a['pick'],a['raw'],a['delay'])
  for h0,h1,h2,ss in zip(h,hy,hz,hs,strict=True):
   assert ident(h0)==ident(h1)==ident(h2);controls['component_identity_checks']+=1
   assert (h0['seq'],h0['id'],h0['clock'])==(ss['seq'],ss['id'],ss['clock']);controls['shot_source_matches']+=1
  for a,b,c in zip(kx,ky,k,strict=True):assert ident(a)==ident(b)==ident(c);controls['stack_component_checks']+=1
  if well=='U1421A':
   for ax,base,arr in [('x',kx,xx),('y',ky,yy),('z',k,zs)]:
    ph,px=get('A_geo_wavefield_'+ax);bm={u['depth']:i for i,u in enumerate(base)}
    for u,w in zip(ph,px,strict=True):
     bi=bm[u['depth']];assert u['id']==base[bi]['id'] and u['clock']==base[bi]['clock'];assert u['pick']==base[bi]['pick'];assert np.array_equal(w,arr[bi]);controls['processed_raw_stack_matches']+=1
  # Identity crosswalk: outcome-blind offsets found from depth/clock only, before checking times.
  shname=next(n for n in az.namelist() if 'shots-summary' in n);stname=next(n for n in az.namelist() if 'stacks-summary' in n)
  def date(h,off):
   y0,d,hr,m,s0=h['clock'];return (dt.datetime(y0,1,1)+dt.timedelta(days=d-1,hours=hr+off,minutes=m,seconds=s0)).strftime('%d-%m-%Y:%H:%M:%S')
  if well=='1247B':
   def rows(n):return [(int(d),t,float(v)*1000) for d,t,v in re.findall(r'^(\d+)\s+(\d\d-\d\d-\d{4}:\d\d:\d\d:\d\d)\s+([\d.]+)',az.read(n).decode('latin1'),re.M)]
   rawrows=rows(shname);key={(d,t):v for d,t,v in rawrows};assert len(key)==len(rawrows)
   counts={str(off):sum((r['depth']-846,date(r,off)) in key for r in h) for off in range(-48,49)};controls['clock_offset_scan'][well]=counts;assert max(counts.values())==len(rawrows);assert [a for a,b in counts.items() if b==len(rawrows)]==['25'];off=25
   rawmap={i:key[(r['depth']-846,date(r,off))] for i,r in enumerate(h) if (r['depth']-846,date(r,off)) in key};assert max(abs(h[i]['raw']-v) for i,v in rawmap.items())<=0.5+1e-9
   strows=rows(stname);sk={(d,t):v for d,t,v in strows};assert len(sk)==len(strows)
   stk={i:sk[(r['depth']-846,date(r,off))] for i,r in enumerate(k) if (r['depth']-846,date(r,off)) in sk};assert len(stk)==len(strows);assert max(abs(k[i]['pick']-v) for i,v in stk.items())<=0.5+1e-9
   dep=lambda q:q['depth']-846
  else:
   r=np.loadtxt(az.open(shname),skiprows=1);assert len(r)==len(h);labels={u['depth']:float(d) for u,d in zip(h,r[:,0])};assert all(labels[u['depth']]==d for u,d in zip(h,r[:,0]));assert max(abs(u['depth']/10000-732.5-d) for u,d in zip(h,r[:,0]))<=.0005001
   rawmap={i:float(v*1000) for i,v in enumerate(r[:,1])};assert all(-1.00000001<=h[i]['pick']-v<=1e-8 for i,v in rawmap.items())
   sr=np.loadtxt(az.open(stname),skiprows=1);stk={}
   for d,v,_ in sr:
    ids=[i for i,u in enumerate(k) if abs(u['depth']/10000-732.5-d)<=.0005001];assert len(ids)==1;stk[ids[0]]=v*1000;assert labels[k[ids[0]]['depth']]==d
   assert all(-1.00000001<=k[i]['pick']-v<=1e-8 for i,v in stk.items())
   dep=lambda q:labels[q['depth']]
  controls['header_pairing'][well]={'raw_headers':len(h),'matched_raw_summary':len(rawmap),'unmatched_raw_headers':len(h)-len(rawmap),'stack_headers':len(k),'matched_stack_summary':len(stk),'max_raw_header_discrepancy_ms':max(abs((h[i]['raw'] if well=='1247B' else h[i]['pick'])-v) for i,v in rawmap.items())}
  group={k[i]['depth']:i for i in stk if k[i]['pick']>0 and stk[i]>0};assert len(group)==len(stk)
  for i,r in enumerate(h):shotrows.append(dict(well=well,shot_row=i,shot_id=r['id'],receiver_header=r['depth'],nominal_depth_m=dep(r),matched_ascii_raw_ms=rawmap.get(i,''),raw_pick_header=r['raw'] if well=='1247B' else r['pick'],surface_pick_header=hs[i]['pick'],supported_stack=int(r['depth'] in group),positive_ascii=int(rawmap.get(i,0)>0)))
  for i,r in enumerate(k):stackrows.append(dict(well=well,stack_row=i,receiver_header=r['depth'],nominal_depth_m=dep(r),matched_ascii_ms=stk.get(i,''),header_pick=r['pick'],delay=r['delay'],fold=r['fold'],positive_stack=int(r['depth'] in group)))
  for d,ki in sorted(group.items()):
   ids=[i for i,r in enumerate(h) if r['depth']==d and rawmap.get(i,0)>0];center=k[ki]['pick']-k[ki]['delay'];surface_center=int(np.median([hs[i]['pick'] for i in ids if hs[i]['pick']>0]))
   assert surface_center>=10
   for i,j in itertools.combinations(ids,2):
    lx,cx=gate(x[i],x[j],center,[(-20,60),(-40,80)],20);ly,cy=gate(y[i],y[j],center,[(-20,60),(-40,80)],20);lz,cz=gate(zz[i],zz[j],center,[(-20,60),(-40,80)],20);ls,cs=gate(s[i],s[j],surface_center,[(-5,30),(0,45)],5)
    diff=rawmap[j]-rawmap[i];tdiff=hs[j]['pick']-hs[i]['pick'];three=all(l is not None for l in [lx,ly,lz]) and max(lx,ly,lz)-min(lx,ly,lz)<=1
    pairrows.append(dict(well=well,depth_m=dep(k[ki]),shot_i=i,shot_j=j,raw_pick_diff_ms=round(diff,8),surface_pick_diff_ms=tdiff,lag_x=lx,lag_y=ly,lag_z=lz,lag_surface=ls,correlation_x=round(cx,8),correlation_y=round(cy,8),correlation_z=round(cz,8),correlation_surface=round(cs,8),three_axis_pass=int(three),raw_z_discrepancy_ms=round(abs(diff-lz),8) if lz is not None else None,source_aligned_discrepancy_ms=round(abs((diff-tdiff)-(lz-ls)),8) if lz is not None and ls is not None else None))
  subset=[r for r in pairrows if r['well']==well]
  for lab,rows in [('z_only',[r for r in subset if r['lag_z'] is not None]),('three_axis',[r for r in subset if r['three_axis_pass']]),('z_plus_surface',[r for r in subset if r['lag_z'] is not None and r['lag_surface'] is not None]),('three_axis_plus_surface',[r for r in subset if r['three_axis_pass'] and r['lag_surface'] is not None])]:
   v=[r['raw_z_discrepancy_ms'] for r in rows];a=[r['source_aligned_discrepancy_ms'] for r in rows if r['source_aligned_discrepancy_ms'] is not None]
   summary.append(dict(well=well,gate=lab,all_pairs=len(subset),admitted=len(rows),raw_le2=sum(t<=2 for t in v),raw_gt5=sum(t>5 for t in v),raw_gt100=sum(t>100 for t in v),raw_max=max(v,default=None),aligned_pairs=len(a),aligned_le2=sum(t<=2 for t in a),aligned_gt5=sum(t>5 for t in a),aligned_gt100=sum(t>100 for t in a)))
 controls['pair_count']=len(pairrows)
 for name,rows in [('member_inventory',inv),('shot_crosswalk',shotrows),('stack_crosswalk',stackrows),('waveform_pairs',pairrows),('summary',summary)]:write_csv(out/(name+'.csv'),rows)
 (out/'QA.json').write_text(json.dumps(controls,indent=2)+'\n');print(json.dumps(summary,indent=2));print(json.dumps({k:v for k,v in controls.items() if k!='clock_offset_scan'},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,default=Path('/mnt/data'));p.add_argument('--out',type=Path,default=Path('results'));a=p.parse_args();main(a.inputs,a.out)
