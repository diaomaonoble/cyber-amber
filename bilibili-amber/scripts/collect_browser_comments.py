import os
import json
import collect_all as c
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.connect_over_cdp(os.environ.get('BILI_FREEZE_CDP','http://127.0.0.1:9222'));page=next(x for ct in b.contexts for x in ct.pages if x.url.split('?')[0].rstrip('/')==c.B['url'].split('?')[0].rstrip('/'))
 def get(url):
  j=page.evaluate('''async url=>{const r=await fetch(url,{credentials:'include'});return await r.json()}''',url)
  if j.get('code')!=0:raise RuntimeError(json.dumps({'url':url,'code':j.get('code'),'message':j.get('message')},ensure_ascii=False))
  return j
 c.get=get
 result=c.main_comments();c.dump(c.W/'comments_result.json',result);print(json.dumps(result,ensure_ascii=False,indent=2))
