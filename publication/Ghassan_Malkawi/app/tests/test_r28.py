from pathlib import Path
from fractions import Fraction as F
import json,random,sys,hashlib,itertools,os,argparse
from playwright.sync_api import sync_playwright, expect
parser=argparse.ArgumentParser(description='R28 browser checks against published exact references')
parser.add_argument('--out',type=Path,default=Path('qa_run'))
args=parser.parse_args()
release=Path(__file__).resolve().parent.parent;qa=args.out.resolve();qa.mkdir(parents=True,exist_ok=True)
ref=Path(__file__).resolve().parent/'reference'
sys.path.insert(0,str(ref));import exact_review,benchmark

def down(p,selector):
 with p.expect_download(timeout=10000) as d:p.locator(selector).click()
 return d.value.path().read_bytes()
report={}; rng=random.Random(2816)
with sync_playwright() as pl:
 exe=os.environ.get('CHROMIUM_EXECUTABLE')
 browser=pl.chromium.launch(executable_path=exe,args=['--no-sandbox']) if exe else pl.chromium.launch()
 # Each file download occurs in a user gesture and fresh browser context if necessary.
 for width,height in [(1440,1000),(390,844),(768,1000)]:
  page=browser.new_page(viewport={'width':width,'height':height},accept_downloads=True);errors=[];requests=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url) if r.url.startswith(('http:','https:')) else None)
  page.set_content((release/'index.html').read_text());page.locator('#results').wait_for(state='visible',timeout=8000)
  plan=page.evaluate('planJSON(last)');assert plan['selected']=={'depths_m':['200'],'G':1,'W_ms':'2.8'},plan
  assert page.evaluate('out.r.width===2800000000000000000000000000000n')
  assert page.evaluate('stabilityState.stability_radius_ms')=='2.8'
  page.screenshot(path=str(qa/f'planning_{width}.png'),full_page=True)
  page.locator('#runStrategies').click();page.locator('#strategyContent').wait_for(state='visible',timeout=8000);assert 'Comparison complete' in page.locator('#strategyStatus').inner_text();assert page.evaluate('strategyState.S.joint.G')==1
  page.locator('#firstRelative').fill('20');page.locator('#nextAdaptive').click();assert 'Conditional second site' in page.locator('#adaptiveNext').inner_text()
  page.locator('#firstRelative').fill('1000');page.locator('#nextAdaptive').click();assert 'REVIEW' in page.locator('#adaptiveNext').inner_text()
  page.locator('#E').fill('2');assert page.locator('#strategyContent').is_hidden() and page.locator('#results').is_hidden();page.locator('#quickDemo').click()
  page.locator('#tabRepeat').click();page.locator('#repeatDemo').click();page.locator('#repeatResults').wait_for(state='visible',timeout=8000)
  s=page.evaluate('repeatedState.R.summary');assert s['mean_compatible'] and not s['all_readings_compatible'] and s['local_infeasible_depths_m']==['200'] and s['min_stations_to_withhold']==1 and s['protected_feasible'] and s['protected_min_stations_to_withhold']==1,s
  assert s['all_readings_required_E_exact_ms']=='3',s
  page.screenshot(path=str(qa/f'repeat_{width}.png'),full_page=True)
  assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1')
  # Workbook exported directly (not a URL to a network dependency).
  b=down(page,'#getWorkbook');assert b==(release/'earthQ_Example.xlsx').read_bytes()
  # Use the exact downloaded workbook on both tools.
  page.locator('#repeatFile').set_input_files({'name':'earthQ_Example.xlsx','mimeType':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','buffer':b});expect(page.locator('#repeatFileStatus')).to_contain_text('File loaded',timeout=8000)
  assert page.locator('#repeatAck').is_checked()==False;page.locator('#repeatAck').check();page.locator('#runRepeat').click();assert page.evaluate('repeatedState.R.summary')==s
  page.locator('#repeatInput').fill('depth_m,profile_ms,reading_ms,protected\n100,0,0,1\n100,0,10,1\n150,20,20,1');page.locator('#runRepeat').click();assert not page.evaluate('repeatedState.R.summary.protected_feasible')
  page.locator('#useFile').click();page.locator('#planningFile').set_input_files({'name':'earthQ_Example.xlsx','mimeType':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','buffer':b});expect(page.locator('#planFileStatus')).to_contain_text('File loaded',timeout=8000);assert page.locator('#grid').input_value()=='depth_m,A,B\n100,0,0\n150,20,20\n200,40,48\n250,60,68';page.locator('#ack').check();page.locator('#loadGrid').click();page.locator('#anchorTime').fill('0');page.locator('#calculate').click();assert page.evaluate('planJSON(last).selected.W_ms')=='2.8'
  assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1'),page.evaluate('document.documentElement.scrollWidth')
  assert not errors and not requests,(errors,requests);report[str(width)]={'standalone_HTML_content':'PASS','automatic_example':'PASS','inherited_stability':'PASS','adaptive_review':'PASS','repeat_mean_vs_all':'PASS','protected_conflict':'PASS','xlsx_download_and_both_imports':'PASS','no_external_requests':'PASS','no_page_errors':'PASS','no_horizontal_overflow':'PASS'};page.close()
 page=browser.new_page();page.set_content((release/'index.html').read_text());fixed=0;adaptive=0;review=0;protected=0
 # Independently check the finite-event browser algorithm against the deposited subset oracle.
 for k in range(81):
  if k==0:
   S=[[0,14,25,26,40],[0,11,20,29,32],[0,12,18,32,46]];E=F(5,2);d=F(0)
  else:
   P=2+k%5;N=2+k%5;S=[]
   for p in range(P):
    a=[0];
    for i in range(N):a.append(a[-1]+rng.randint(1,25))
    S.append(a)
   d=F(k%4,10);E=F(k%7,2)
  P=len(S);N=len(S[0])-1;scale=10
  # reference integers; use exact 1/10 ms ticks
  B=[[[int(scale*(F(s[j+1]-s[i+1])+d*abs(s[j+1]-s[i+1])+2*E)) if i!=j else 0 for j in range(N)]for i in range(N)] for s in S]
  L=[[int(scale*(s[i+1]-d*abs(s[i+1])-2*E))for i in range(N)] for s in S];H=[[int(scale*(s[i+1]+d*abs(s[i+1])+2*E))for i in range(N)] for s in S]
  expected,_=benchmark.solve((L,H,B),benchmark.subset_pair)
  payload={'depths':[str(100+i*50)for i in range(N+1)],'passes':[{'label':str(i),'times':list(map(str,s))}for i,s in enumerate(S)],'delta':str(float(d)),'E':str(float(E))}
  got=page.evaluate('p=>{const M=EarthQ.build(p),r=R28.eventCompare(M,0,M.I.slice(1));return {fixed:r.rows.flatMap(x=>x.fixed.map(t=>[x.j-1,t.k-1,M.P.length-t.G])),adaptive:r.rows.map(x=>M.P.length-x.adaptive_G)}}',payload)
  assert [list(x) for x in expected['fixed']]==got['fixed'],(k,expected,got);assert expected['adaptive']==got['adaptive'],(k,expected,got);fixed+=len(got['fixed']);adaptive+=len(got['adaptive'])
 for k in range(200):
  n=rng.randint(2,8);s=[0]
  for i in range(n-1):s.append(s[-1]+rng.randint(1,12))
  vals=[[x+rng.randint(-6,6) for _ in range(rng.randint(1,4))]for x in s];a=list(map(min,vals));b=list(map(max,vals));m=[F(sum(v),len(v))for v in vals];d=F(k%4,10);E=F(k%5,2);P={i for i in range(n)if rng.random()<.25}
  rows=[[str(i*10),str(s[i]),str(y),str(int(i in P))]for i,v in enumerate(vals)for y in v];rs=page.evaluate('x=>R28.repeated(x.rows,x.delta,x.E).summary',{'rows':rows,'delta':str(float(d)),'E':str(float(E))});A,chains,local,forced,order,pp=exact_review.review(list(map(F,s)),list(map(F,a)),list(map(F,b)),d,E)
  assert F(rs['all_readings_required_E_exact_ms'])==exact_review.threshold(list(map(F,s)),list(map(F,a)),list(map(F,b)),d)
  assert F(rs['mean_required_E_exact_ms'])==exact_review.threshold(list(map(F,s)),m,m,d)
  assert rs['min_stations_to_withhold']==n-len(A) and rs['local_infeasible_depths_m']==[str(i*10)for i in sorted(local)] and rs['forced_withheld_depths_m']==[str(i*10)for i in sorted(forced)],(k,rs)
  # brute force independent protected cohort optimum at these bounded sizes.
  feasible=[]
  for mask in range(1<<n):
   I={i for i in range(n)if mask>>i&1}
   if not P<=I or local&I:continue
   if all(not(order[i]&I)for i in I):feasible.append(len(I))
  assert rs['protected_feasible']==bool(feasible) and rs['protected_min_stations_to_withhold']==(n-max(feasible)if feasible else None),(k,rs,feasible);review+=1;protected+=1
 report['reference_comparisons']={'constructed_two_query_instances':81,'fixed_ordered_pair_scores':fixed,'adaptive_first_site_scores':adaptive,'repeated_reading_cases':review,'protected_bruteforce_cases':protected}
 page.close();browser.close()
(qa/'R28_QA.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
