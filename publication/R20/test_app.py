from pathlib import Path
import json,sys
from playwright.sync_api import sync_playwright
w=Path(__file__).resolve().parent;results=[]; (w/'qa').mkdir(exist_ok=True)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);
 for width,height in [(1440,1000),(390,844)]:
  page=b.new_page(viewport={'width':width,'height':height});err=[];net=[];page.on('pageerror',lambda e:err.append(str(e)));page.on('request',lambda r:net.append(r.url) if r.url.startswith('http') else None)
  page.set_content((w/'index.html').read_text());page.locator('#quickDemo').click();page.locator('#result').wait_for(state='visible');print(width,page.locator('#metrics').inner_text(),page.locator('#selectedSites').inner_text(),page.locator('#outcome').inner_text());out=json.loads(page.locator('#exact').text_content());assert out['selected']['additionalDepthsM']==['200'];assert out['selected']['G']==1;assert float(out['selected']['W_ms'])<=7;assert '1 / 2 named passes survive' in page.locator('#outcome').inner_text();assert not err and not net,(err,net)
  page.locator('#result').screenshot(path=str(w/f'qa/result_{width}.png'));page.locator('#checkTarget').click();assert 'WITHHELD BAND INTERSECTS UNION' in page.locator('#outcome').inner_text();
  page.locator('#budget').select_option('0');page.locator('#calculate').click();assert 'HOLD' in page.locator('#decision').inner_text();
  page.locator('#quickDemo').click();page.locator('#reading-2').fill('1000');page.locator('#evaluate').click();assert 'ALL PASSES REJECTED' in page.locator('#outcome').inner_text();assert 'No realized target width' in page.locator('#outcome').inner_text();
  page.locator('#quickDemo').click();
  with page.expect_download() as d: page.locator('#exportPlan').click()
  path=d.value.path();plan=json.loads(path.read_text());assert plan['selected']==out['selected'];assert plan['mode']=='synthetic_demonstration'
  assert not err and not net;results.append({'viewport':[width,height],'demo':out,'budget_hold':True,'all_pass_review':True,'heldout_check':True,'export':True,'page_errors':err,'external_requests':net});page.close()
 b.close()
(w/'qa/browser_test.json').write_text(json.dumps(results,indent=2));print('PASS both viewports')
