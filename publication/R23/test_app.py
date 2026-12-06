"""Browser regression: synthetic only. Usage: python test_app.py [--reference PATH]."""
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations
import json, os, sys, random, argparse, hashlib
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('--reference',type=Path,default=None,help='R19 reference root containing src/graph_reference.py');p.add_argument('--out',type=Path,default=Path('qa'));args=p.parse_args()
w=Path(__file__).resolve().parent;outdir=args.out.resolve();outdir.mkdir(exist_ok=True,parents=True)
if args.reference:
 sys.path.insert(0,str(args.reference.resolve()/'src'))
 from graph_reference import target_diameter,worst_survivors,review_frontier

def download(page,selector):
 with page.expect_download() as d:page.locator(selector).click()
 return d.value.path().read_text()

def assert_fraction(a,b):assert F(a)==F(b),(a,b)

res=[]
with sync_playwright() as pl:
 exe=os.environ.get('CHROMIUM_EXECUTABLE','/usr/bin/chromium');browser=pl.chromium.launch(executable_path=exe if Path(exe).is_file() else None,args=['--no-sandbox']);
 for width,height in [(1440,1000),(390,844),(768,1000)]:
  page=browser.new_page(viewport={'width':width,'height':height},accept_downloads=True);errors=[];requests=[]
  page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url) if r.url.startswith('http') else None)
  page.set_content((w/'index.html').read_text());page.locator('#quickDemo').click();page.locator('#results').wait_for(state='visible');
  plan=json.loads(download(page,'#exportPlan'));out=json.loads(download(page,'#exportOutcome'))
  assert plan['selected']=={'depths_m':['200'],'G':1,'W_ms':'2.8'},plan
  assert plan['baseline']=={'G':0,'W_ms':'12.56'}
  expected={():('12.56',0),('150',):('11.76',0),('200',):('2.8',1),('150','200'):('2.8',1)}
  assert {tuple(x['depths_m']):(x['W_ms'],x['G']) for x in plan['designs']}==expected
  assert out['outcome']['intervals']==[{'pass':'A','lower_ms':'58.6','upper_ms':'61.4'}];assert out['outcome']['realized_full_diameter_ms']=='2.8';assert out['outcome']['pair_witnesses'][1]['max_deficit_ms']=='5.04'
  assert page.locator('#profileChart svg').count()==1 and page.locator('#widthChart svg').count()==1 and page.locator('#intervalChart svg').count()==1
  assert len(download(page,'#exportDesigns').splitlines())==5
  assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1'), (width,page.evaluate('document.documentElement.scrollWidth'))
  page.screenshot(path=str(outdir/f'full_{width}.png'),full_page=True)
  page.locator('#results').screenshot(path=str(outdir/f'plan_{width}.png'));page.locator('#outcomePanel').screenshot(path=str(outdir/f'outcome_{width}.png'))
  page.locator('#checkTarget').click();assert 'WITHHELD BAND INTERSECTS UNION' in page.locator('#outcome').inner_text()
  page.locator('#sensDetails summary').click();page.locator('#runSensitivity').click();page.locator('#sensitivityTable').wait_for(state='visible');sens=json.loads(download(page,'#exportPlan'))['allowance_sensitivity'];assert len(sens)==5 and next(x for x in sens if x['E_ms']=='1')['selected_sites_m']==['200'];page.locator('#sensDetails summary').click()
  page.locator('#budget').select_option('0');page.locator('#calculate').click();assert 'HOLD' in page.locator('#decision').inner_text();assert page.locator('#outcomePanel').is_hidden()
  page.locator('#quickDemo').click();page.locator('#limit').fill('2.8');page.locator('#calculate').click();assert 'OBJECTIVES MET' in page.locator('#decision').inner_text();page.locator('#limit').fill('2.799999999999999999999999999999');page.locator('#calculate').click();assert 'HOLD' in page.locator('#decision').inner_text()
  page.locator('#quickDemo').click();page.locator('#reading-2').fill('1000');page.locator('#evaluate').click();assert 'ALL PASSES REJECTED' in page.locator('#outcome').inner_text();o=json.loads(download(page,'#exportOutcome'))['outcome'];assert o['realized_full_diameter_ms'] is None and o['intervals']==[];assert o['hypothetical_review_frontier'][0]['cap_ms'] is None;assert_fraction(o['hypothetical_review_frontier'][1]['cap_ms'],'949.04');page.locator('#outcomePanel').screenshot(path=str(outdir/f'review_{width}.png'))
  page.locator('#quickDemo').click();page.locator('#noSites').click();page.locator('#calculate').click();assert 'HOLD' in page.locator('#decision').inner_text()
  page.locator('#mode').select_option('custom');page.locator('#loadGrid').click();assert 'acknowledge' in page.locator('#error').inner_text().lower();page.locator('#ack').check();page.locator('#loadGrid').click();page.locator('#anchorTime').fill('0');page.locator('#calculate').click();assert json.loads(download(page,'#exportPlan'))['selected']['W_ms']=='2.8';assert page.locator('#reveal').is_hidden();page.locator('#grid').fill('depth_m,A\n100,0\n250,20');assert page.locator('#results').is_hidden();page.locator('#loadGrid').click();page.locator('#anchorTime').fill('0');page.locator('#g').fill('0');page.locator('#E').fill('0');page.locator('#delta').fill('0');page.locator('#limit').fill('0');page.locator('#calculate').click();q=json.loads(download(page,'#exportPlan'));assert q['selected']=={'depths_m':[],'G':0,'W_ms':'0'};z=json.loads(download(page,'#exportOutcome'));assert z['outcome']['realized_full_diameter_ms']=='0'
  assert not errors and not requests,(errors,requests);res.append({'viewport':[width,height],'demo_four_designs':'PASS','recorded_intervals_and_deficits':'PASS','charts_and_no_horizontal_overflow':'PASS','json_csv_exports':'PASS','allowance_sensitivity':'PASS','budget_and_site_hold':'PASS','closed_boundary':'PASS','all_pass_review':'PASS','custom_gate_and_zero_width':'PASS','page_errors':errors,'external_requests':requests});page.close()
 # Compare actual BigInt engine and new review wrapper with exact Python references
 if args.reference:
  page=browser.new_page();page.set_content((w/'index.html').read_text());rng=random.Random(2301);planchecks=0;reviewchecks=0;compatchecks=0
  for trial in range(100):
   n=rng.randint(3,6);m=rng.randint(1,4);profiles=[]
   for j in range(m):
    a=[0]
    for i in range(n-1):a.append(a[-1]+rng.randint(1,15))
    profiles.append(a)
   delta=F(rng.randint(0,3),10);e=F(rng.randint(0,6),2);anchor=rng.randrange(n);target=rng.choice([i for i in range(n) if i!=anchor]);cand=[i for i in range(n) if i not in (anchor,target)];d={'depths':[str(i*50+100) for i in range(n)],'passes':[{'label':str(j),'times':list(map(str,a))} for j,a in enumerate(profiles)],'delta':str(float(delta)),'E':str(float(e))};payload={'model':d,'anchor':anchor,'target':target,'candidates':cand,'budget':2}
   js=page.evaluate('''p=>{const M=EarthQ.build(p.model),R=EarthQ.plan(M,p);return R.O.map(v=>({sites:v.c,G:v.G,W:EarthQ.dec(v.W)}));}''',payload)
   for v in js:
    S=v['sites'];assert_fraction(v['W'],target_diameter(profiles,[delta]*m,e,{anchor:0},S,target));assert v['G']==m-worst_survivors(profiles,[delta]*m,e,{anchor:0},S);planchecks+=1
   # Synthetic arbitrary selected observations, including conflicting ones; anchor protected for review only
   S=cand[:2];y={anchor:'0',**{i:str(rng.randint(-10,70)) for i in S}};payload['y']={str(k):v for k,v in y.items()}
   js=page.evaluate('''p=>{const M=EarthQ.build(p.model),L={M,a:p.anchor,grid:{depths:p.model.depths}},W=pairWitnesses(L,p.y),r=EarthQ.evaluate(M,{anchor:p.anchor,target:p.target,observations:p.y});return {frontier:reviewFrontier(L,W,Object.keys(p.y).map(Number)),survivors:r.survivors,witnesses:W.map(p=>!p.worst)};}''',payload)
   ref=review_frontier(profiles,[delta]*m,e,y,[anchor]);assert len(js['frontier'])==len(ref)
   for x,z in zip(js['frontier'],ref):
    if z is None:assert x['cap_ms'] is None
    else:assert_fraction(x['cap_ms'],z[0])
    reviewchecks+=1
   assert js['survivors']==[i for i,v in enumerate(js['witnesses']) if v];compatchecks+=m
  res.append({'random_synthetic_catalogues':100,'exact_python_design_checks':planchecks,'protected_anchor_review_cap_checks':reviewchecks,'pass_witness_consistency_checks':compatchecks});page.close()
 browser.close()
(outdir/'browser_test.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
