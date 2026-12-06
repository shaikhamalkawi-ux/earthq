"""R27 browser stability tests. R26 replay is a comparison on archived synthetic data, not a solver rerun."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from collections import Counter
import argparse, hashlib, json, csv, os, random, sys
from playwright.sync_api import sync_playwright
P=argparse.ArgumentParser();P.add_argument('--reference',type=Path,required=True,help='Pinned R26 public mesh companion');P.add_argument('--out',type=Path,default=Path('qa'));A=P.parse_args();REF=A.reference.resolve();OUT=A.out.resolve();OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(REF));import simulation as sim;import stability as st

def decimal(f):
 f=F(f);d=f.denominator;k=0
 while 10**k%d:
  k+=1
  if k>30:raise ValueError(f)
 x=abs(f.numerator)*(10**k//d);s=str(x).zfill(k+1);return ('-' if f<0 else '')+(s[:-k]+'.'+s[-k:] if k else s)

def full_chain(p,d,e,ids,lo,hi,t):
 # Separate origin, latent adjacent-chain and observation variables. No projected pair formula.
 n=len(p);o=n+len(ids);N=o+1;edges=[]
 for i in range(n-1):
  v=p[i+1]-p[i];edges.extend([(i,i+1,(1+d)*v),(i+1,i,-(1-d)*v)])
 for k,i in enumerate(ids):
  j=n+k;edges.extend([(i,j,e),(j,i,e),(o,j,hi[i]),(j,o,-lo[i])])
 def bf(start=None):
  D=[F(0)]*N if start is None else [None]*N
  if start is not None:D[start]=F(0)
  for _ in range(N):
   changed=False
   for i,j,b in edges:
    if D[i] is not None and (D[j] is None or D[i]+b<D[j]):D[j]=D[i]+b;changed=True
   if not changed:return D
  return None
 return None if bf() is None else (-bf(t)[o],bf(o)[t])

def model(pp,d,e):
 return {'depths':[str(i*100+100) for i in range(len(pp[0]))],'passes':[{'label':str(j),'times':list(map(decimal,p))} for j,p in enumerate(pp)],'delta':decimal(d),'E':decimal(e)}

def call(page,pp,d,e,y,a,t,r):
 return page.evaluate('''v=>{const M=EarthQ.build(v.model);return stabilityDiagnostic(M,v.anchor,v.target,v.observations,v.radius)}''',{'model':model(pp,d,e),'anchor':a,'target':t,'observations':{str(i):decimal(v) for i,v in y.items()},'radius':decimal(r)})

def check(page,pp,d,e,y,a,t,r,counts):
 got=call(page,pp,d,e,y,a,t,r);ids=sorted(y);y={i:v-y[a] for i,v in y.items()};lo={i:v-(r if i!=a else 0) for i,v in y.items()};hi={i:v+(r if i!=a else 0) for i,v in y.items()}
 always=[];possible=[];current=[];iv=[];rr=[]
 for j,p in enumerate(pp):
  l=str(j);c=full_chain(p,d,e,ids,y,y,t);b=full_chain(p,d,e,ids,lo,hi,t);corners=all(full_chain(p,d,e,ids,dict(zip(ids,v)),dict(zip(ids,v)),t) is not None for v in product(*(sorted({lo[i],hi[i]}) for i in ids)))
  if c is not None:current.append(l)
  if b is not None:possible.append(l);iv.append((l,*b))
  if corners:always.append(l)
  U=st.allpair(p,d,e,ids);z=st.limits(U,y,(a,));rr.append(z);pr=got['per_pass'][j]
  assert pr['current']==(c is not None) and pr['possible']==(b is not None) and pr['always']==corners
  assert (None if pr['boundary_radius_ms'] is None else F(pr['boundary_radius_ms']))==z[1] and pr['boundary_stable']==z[2]
  if pr['pair_m'] is not None:
   i,k=[(int(x)-100)//100 for x in pr['pair_m']];s=U[i,k]-y[k]+y[i];assert abs(s)/(int(i!=a)+int(k!=a))==z[1]
  counts['exact_pass_box_and_boundary_checks']+=1
 assert got['current_passes']==current and got['always_passes']==always and got['possible_passes']==possible
 assert [(v['pass'],F(v['lower_ms']),F(v['upper_ms'])) for v in got['outer_target_intervals']]==iv
 assert (None if got['outer_target_hull_ms'] is None else F(got['outer_target_hull_ms']))==(max(x[2] for x in iv)-min(x[1] for x in iv) if iv else None)
 finite=[x[1] for x in rr if x[1] is not None];R=min(finite) if finite else None;closed=all(x[2] for x in rr if x[1]==R)
 assert (None if got['stability_radius_ms'] is None else F(got['stability_radius_ms']))==R and got['boundary_stable']==closed
 assert got['status']==('MEMBERSHIP_SENSITIVE' if always!=possible else 'STABLE_NONEMPTY' if always else 'STABLE_REJECTION')
 counts['exact_box_and_target_checks']+=1;return got,R,closed

def export(p):
 # First check a real browser download. Subsequent rapid exports use a test-only
 # capture of the exact payload, avoiding browser multiple-download throttling.
 if not p.evaluate('Boolean(window.__captureExports)'):
  with p.expect_download() as d:p.locator('#exportOutcome').click()
  result=json.loads(d.value.path().read_text())
  p.evaluate("""()=>{window.__captureExports=true;json=(v,n)=>{window.__exported={v,n}}}""")
 else:
  p.evaluate('window.__exported=null');p.locator('#exportOutcome').click();result=p.evaluate('window.__exported.v')
 return result['outcome']['record_box_stability']

counts=Counter();archive=Counter();views=[];html=(Path(__file__).resolve().parent/'index.html').read_text()
with sync_playwright() as pl:
 exe=os.environ.get('CHROMIUM_EXECUTABLE','/usr/bin/chromium');b=pl.chromium.launch(executable_path=exe if Path(exe).is_file() else None,args=['--no-sandbox'])
 for w,h in [(1440,1000),(768,1000),(390,844)]:
  p=b.new_page(viewport={'width':w,'height':h},accept_downloads=True);err=[];req=[];p.on('pageerror',lambda e:err.append(str(e)));p.on('request',lambda r:req.append(r.url) if r.url.startswith('http') else None);p.set_content(html);p.locator('#quickDemo').click()
  s=export(p);assert s['status']=='STABLE_NONEMPTY' and s['stability_radius_ms']=='2.8' and s['boundary_stable'] and s['outer_target_hull_ms']=='4.4';assert s['always_passes']==['A'] and s['possible_passes']==['A'];p.locator('#stabilityPanel').screenshot(path=str(OUT/f'stable_{w}.png'))
  for r,expected in [('0','STABLE_NONEMPTY'),('2.8','STABLE_NONEMPTY'),('2.800000000000000000000000000001','MEMBERSHIP_SENSITIVE'),('5.04','MEMBERSHIP_SENSITIVE')]:
   p.locator('#perturbation').fill(r);assert export(p) is None;p.locator('#runStability').click();s=export(p);assert s['status']==expected
   if r=='0':assert s['outer_target_intervals']==[{'pass':'A','lower_ms':'58.6','upper_ms':'61.4'}]
   if r=='5.04':assert s['possible_passes']==['A','B'] and not s['always_passes']
  p.locator('#trySensitive').click();assert export(p)['radius_ms']=='3';p.locator('#stabilityPanel').screenshot(path=str(OUT/f'sensitive_{w}.png'))
  p.locator('#perturbation').fill('-1');p.locator('#runStability').click();assert 'Check perturbation input' in p.locator('#stabilityDecision').inner_text() and export(p) is None
  p.locator('#quickDemo').click();p.locator('#reading-2').fill('1000');assert p.locator('#stabilityPanel').is_hidden();p.locator('#evaluate').click();s=export(p);assert s['status']=='STABLE_REJECTION' and s['outer_target_hull_ms'] is None
  p.locator('#stabilityPanel').screenshot(path=str(OUT/f'reject_{w}.png'));assert not err and not req;assert p.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1')
  views.append({'viewport':[w,h],'boundary_export_invalidation_rejection':'PASS','page_errors':err,'external_requests':req});p.close()
 p=b.new_page();p.set_content(html)
 # Explicit entry/exit tie, arbitrary anchor, duplicates and anchor-only invariance.
 for pp,y,a,t,r in [([[F(0),F(10),F(20)],[F(0),F(14),F(24)]],{0:F(0),1:F(10)},0,2,F(2)),([[F(0),F(10),F(20)]]*2,{1:F(17)},1,2,F(100)),([[F(0),F(10),F(20)]],{0:F(5),1:F(19)},0,2,F(2))]:check(p,pp,F(0),F(1),y,a,t,r,counts)
 rng=random.Random(2701)
 for _ in range(120):
  n=rng.randint(2,7);m=rng.randint(1,5);pp=[]
  for j in range(m):
   q=[F(rng.randint(-10,10))]
   for i in range(n-1):q.append(q[-1]+F(rng.randint(1,30),2))
   pp.append(q)
  a=rng.randrange(n);t=rng.choice([i for i in range(n) if i!=a]);c=[i for i in range(n) if i not in (a,t)];S=rng.sample(c,rng.randint(0,min(2,len(c))));y={a:F(rng.randint(-20,20)),**{i:F(rng.randint(-30,60),2) for i in S}};d=F(rng.randint(0,3),10);e=F(rng.randint(0,6),2)
  _,R,closed=check(p,pp,d,e,y,a,t,F(rng.randint(0,12),2),counts)
  if R is not None:
   for r in sorted({max(F(0),R-F(1,1000)),R,R+F(1,1000)}):
    g,_,_=check(p,pp,d,e,y,a,t,r,counts);assert (g['status']!='MEMBERSHIP_SENSITIVE')==(r<R or r==R and closed);counts['random_boundary_neighbourhood_checks']+=1
 # All archived paired 20/10->5 and 10/5->2.5 guard cases, nominal rounded decimal convention.
 vec=json.loads((REF/'data/arrival_vectors.json').read_text());frozen={(x['case'],x['noise'],x['sites_m']):x for x in csv.DictReader((REF/'frozen_5_to_2p5_predictions.csv').open())}
 for c in sim.CASES:
  cid=c['id'];pp=sim.catalogue(c);T={h:list(map(st.q9,vec[cid][h])) for h in ('20','10','5','2.5')};ds,chosen=sim.plan(c)
  for noise,nn in sim.NOISE.items():
   nn=list(map(lambda x:F(str(x)),nn))
   for design in ds:
    ids=(0,)+design['sites'];key=(cid,noise,';'.join(str(int(sim.DEPTHS[i])) for i in design['sites']))
    for h0,h1,tag in [('20','10','retro'),('10','5','frozen')]:
     y0=st.relative(T[h0],ids,nn);y1=st.relative(T[h1],ids,nn);r=max(abs(y0[i]-y1[i]) for i in ids);got,_,_=check(p,pp,sim.DELTA,sim.E,y1,0,sim.TARGET,r,counts);stable=got['status']!='MEMBERSHIP_SENSITIVE';archive[tag+'_rows']+=1;archive[tag+'_stable']+=stable
     if tag=='frozen':
      z=frozen[key];assert r==F(z['guard_exact']) and stable==(z['stable_in_guard']=='True');assert ';'.join(got['always_passes'])==z['guaranteed'] and ';'.join(got['possible_passes'])==z['possible'];assert (None if not z['radius_exact'] else F(z['radius_exact']))==(None if got['stability_radius_ms'] is None else F(got['stability_radius_ms']))
 assert archive=={'retro_rows':435,'retro_stable':412,'frozen_rows':435,'frozen_stable':423},archive
 b.close()
qa={'status':'PASS','browser_workflows':views,'new_exact_checks':dict(counts),'archived_guard_replay':dict(archive),'scope':'Numerical and UI checks against adjacent-chain graphs, corner enumeration and R26 exact reference. No new solver run, new physical calibration or usability study.'}
(OUT/'stability_test.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2))
