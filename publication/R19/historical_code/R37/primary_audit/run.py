"""Replay the original nominal inputs at the frozen station coordinates. No source admission or refit."""
from pathlib import Path
import csv,hashlib,zipfile,json,re
import numpy as np
from collections import defaultdict
R=Path(__file__).resolve().parent; O=R/'results';O.mkdir(exist_ok=True)
zs={}; pref={}
for r in csv.DictReader(open(R/'source_hashes.csv')):
 p=R/'archives'/r['archive']; assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'];zs[r['archive']]=zipfile.ZipFile(p);assert zs[r['archive']].testzip() is None
 pref[r['well']]=r['archive'].split('_')[0]
rows=list(csv.DictReader(open(R/'locked_profiles.csv')));groups=defaultdict(list)
for r in rows:groups[(r['well'],r['group'],r['pass_file'])].append(r)
curves={};stacks={};out=[];summary=defaultdict(list)
for (w,g,p),rr in sorted(groups.items()):
 pre=pref[w];zfile=zs[pre+'_standard.zip'];h=zfile.read(p).decode('latin1').splitlines(); cols=h[4].split(); data=np.array([[float(x) for x in l.split()] for l in h[6:] if l.strip()]); assert len(cols)==data.shape[1]
 assert np.all(np.diff(data[:,0])>0)
 if 'VELP' in cols:
  vv=data[:,cols.index('VELP')];ok=vv>0; sl=1/vv[ok]
 else:
  dt=data[:,cols.index('DTCO')];ok=dt>0
  if w!='1265A':ok &= data[:,cols.index('VCO')]>0
  sl=dt[ok]/304.8
 x=data[ok,0];curves[(w,p)]=(len(data),len(x));
 if w not in stacks:
  vf=zs[pre+'_vsp_ascii.zip'];n=next(n for n in vf.namelist() if 'stacks-summary.txt' in n);txt=vf.read(n).decode('latin1');stacks[w]={}
  for l in txt.splitlines():
   fields=l.split();
   if w in ['1250F','1265A']:
    if len(fields) in [3,4] and re.fullmatch(r'\d{2}-\d{2}-\d{4}:\d{2}:\d{2}:\d{2}',fields[1]):stacks[w][float(fields[0])]=float(fields[-1])*1000
   else:
    if len(fields)==3 and all(re.fullmatch(r'\d+\.\d+',s) for s in fields):stacks[w][float(fields[0])]=float(fields[-1])*1000
 rr=sorted(rr,key=lambda r:float(r['depth_m']));z=np.array([float(r['depth_m']) for r in rr]);assert z[0]>=x[0] and z[-1]<=x[-1];assert np.max(np.diff(x)[(x[:-1]<z[-1])&(x[1:]>z[0])],initial=0)<=1
 # two implementations on source coordinates (clipped integration, antiderivative).
 a=np.r_[0,np.cumsum(np.diff(x)*(sl[:-1]+sl[1:])/2)];ix=np.minimum(np.searchsorted(x,z,side='right')-1,len(x)-2);dx=z-x[ix];v=a[ix]+sl[ix]*dx+(sl[ix+1]-sl[ix])*dx*dx/(2*np.diff(x)[ix]);v-=v[0]
 for i,r in enumerate(rr):
  t=z[i];pts=np.r_[z[0],x[(x>z[0])&(x<t)],t];direct=float(np.trapezoid(np.interp(pts,x,sl),pts));y=stacks[w][t]-stacks[w][z[0]]; ds=abs(v[i]-float(r['relative_sonic_ms'])); dv=abs(y-float(r['relative_vsp_ms']));de=abs(direct-v[i]);
  assert max(ds,dv,de)<1e-8,(w,g,p,t,ds,dv,de)
  out.append(dict(well=w,group=g,pass_file=p,depth_m=t,reconstructed_sonic_ms=f'{v[i]:.12f}',reconstructed_vsp_ms=f'{y:.12f}',sonic_difference_ms=ds,vsp_difference_ms=dv,integration_difference_ms=de));summary[w].append((ds,dv,de))
with open(O/'raw_profile_replay.csv','w',newline='') as f:w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)
ss=[dict(well=w,rows=len(a),max_sonic_difference_ms=max(r[0] for r in a),max_vsp_difference_ms=max(r[1] for r in a),max_integration_difference_ms=max(r[2] for r in a)) for w,a in sorted(summary.items())]
with open(O/'summary.csv','w',newline='') as f:w=csv.DictWriter(f,fieldnames=ss[0]);w.writeheader();w.writerows(ss)
qa=dict(source_inner_archives=len(zs),groups=len({(w,g) for w,g,p in groups}),pass_group_blocks=len(groups),rows=len(out),source_curves=len(curves),curve_rows=sum(t[0] for t in curves.values()),max_sonic_difference_ms=max(x['sonic_difference_ms'] for x in out),max_vsp_difference_ms=max(x['vsp_difference_ms'] for x in out),max_integration_difference_ms=max(x['integration_difference_ms'] for x in out),status='PASS');(O/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))
