import os
import json,pathlib,time
from playwright.sync_api import sync_playwright
W=pathlib.Path(os.environ['BILI_FREEZE_WORK']);P=json.loads((W/'paths.json').read_text(encoding='utf-8'));O=pathlib.Path(P['out']);roots=json.loads((O/'数据/主评论.json').read_text(encoding='utf-8'));children=json.loads((O/'数据/子评论.json').read_text(encoding='utf-8'))
with sync_playwright() as p:
 b=p.chromium.connect_over_cdp(os.environ.get('BILI_FREEZE_CDP','http://127.0.0.1:9222'));page=next(x for c in b.contexts for x in c.pages if x.url.split('?')[0].rstrip('/')==json.loads((W/'baseline.json').read_text(encoding='utf-8'))['url'].split('?')[0].rstrip('/'))
 init=page.evaluate('''()=>{window.__freezeSheets={};window.__freezeSheetIds=new Map();window.__freezeSer=function(n){if(n.nodeType===8)return '';if(n.nodeType!==1)return n.nodeType===3?n.textContent.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'):'';if(['SCRIPT','NOSCRIPT','IFRAME'].includes(n.tagName))return '';let c=n.cloneNode(false);for(const a of [...c.attributes])if(a.name.startsWith('on')||a.name.startsWith('data-user-profile')||a.name.includes('track'))c.removeAttribute(a.name);if(n.shadowRoot){let keys=n.shadowRoot.adoptedStyleSheets.map(s=>{if(!window.__freezeSheetIds.has(s)){const key='s'+window.__freezeSheetIds.size;window.__freezeSheetIds.set(s,key);window.__freezeSheets[key]=[...s.cssRules].map(r=>r.cssText).join('\\n')}return window.__freezeSheetIds.get(s)});let t=document.createElement('template');t.setAttribute('shadowrootmode','open');t.setAttribute('data-freeze-sheets',keys.join(' '));t.innerHTML=[...n.shadowRoot.childNodes].map(window.__freezeSer).join('');c.append(t)}if(n.tagName==='CANVAS'){let i=document.createElement('img');try{i.src=n.toDataURL()}catch{}i.style.cssText=n.style.cssText;i.width=n.width;i.height=n.height;return i.outerHTML}for(const child of n.childNodes)c.insertAdjacentHTML('beforeend',window.__freezeSer(child));return c.outerHTML};let stage=document.createElement('div');stage.id='__freeze_stage';stage.style.cssText='position:fixed;left:-20000px;top:0;width:668px;visibility:hidden;pointer-events:none;';document.body.append(stage);let sample=document.querySelector('bili-comments').shadowRoot.querySelector('bili-comment-thread-renderer');window.__freezeSample=sample;return {title:document.title,aid:window.__INITIAL_STATE__.aid}}''')
 # Capture actual page with loaded comments, before adding staging content.
 export=page.evaluate('''()=>{const stage=document.querySelector('#__freeze_stage');stage.remove();const result={head:__freezeSer(document.head),body:__freezeSer(document.body),sheets:window.__freezeSheets,cssLinks:[...document.querySelectorAll('link[rel="stylesheet"]')].map(e=>e.href),playerCss:[...document.querySelectorAll('style')].map(e=>e.textContent),originalThreads:[...document.querySelector('bili-comments').shadowRoot.querySelectorAll('bili-comment-thread-renderer')].map(t=>({id:String(t.data.rpid_str||t.data.rpid),html:__freezeSer(t)}))};document.body.append(stage);return result}''')
 (W/'page_export.json').write_text(json.dumps(export,ensure_ascii=False),encoding='utf-8')
 print('page exported, initial threads',len(export['originalThreads']),flush=True)
 thread_out={};reply_out={}
 for offset in range(0,len(roots),30):
  batch=roots[offset:offset+30]
  page.evaluate('''rs=>{const stage=document.querySelector('#__freeze_stage');stage.replaceChildren();for(const r of rs){let t=document.createElement('bili-comment-thread-renderer');for(const k of ['oid','type','mode','upMid','theme','contentFeatures','actionConfig','enableSiteIdentityBadge'])t[k]=window.__freezeSample[k];t.data=r;t.visible=true;t.setAttribute('data-freeze-root',String(r.rpid_str||r.rpid));stage.append(t)}}''',batch)
  page.wait_for_timeout(150)
  res=page.evaluate('''()=>[...document.querySelector('#__freeze_stage').children].map(t=>({id:t.getAttribute('data-freeze-root'),html:__freezeSer(t),text:t.shadowRoot.querySelector('bili-comment-renderer')?.shadowRoot.querySelector('bili-rich-text')?.shadowRoot?.textContent}))''')
  for x in res:thread_out[x['id']]=x['html']
  print('threads rendered',len(thread_out),flush=True)
 allsubs=[r for rs in children.values() for r in rs]
 for offset in range(0,len(allsubs),40):
  batch=allsubs[offset:offset+40]
  page.evaluate('''rs=>{const stage=document.querySelector('#__freeze_stage');stage.replaceChildren();for(const r of rs){let t=document.createElement('bili-comment-reply-renderer');for(const k of ['oid','type','mode','upMid','theme','contentFeatures','actionConfig','enableSiteIdentityBadge'])t[k]=window.__freezeSample[k];t.data=r;t.setAttribute('data-freeze-reply',String(r.rpid_str||r.rpid));stage.append(t)}}''',batch)
  page.wait_for_timeout(150)
  res=page.evaluate('''()=>[...document.querySelector('#__freeze_stage').children].map(t=>({id:t.getAttribute('data-freeze-reply'),html:__freezeSer(t),hasContent:!!t.shadowRoot?.querySelector('bili-rich-text')}))''')
  for x in res:
   if not x['hasContent']:raise RuntimeError('reply not rendered '+x['id'])
   reply_out[x['id']]=x['html']
  print('children rendered',len(reply_out),flush=True)
 result=page.evaluate('''()=>{document.querySelector('#__freeze_stage')?.remove();return {sheets:window.__freezeSheets,sampleThread:__freezeSer(window.__freezeSample)}}''')
 (W/'rendered_components.json').write_text(json.dumps({'threads':thread_out,'replies':reply_out,'sheets':result['sheets']},ensure_ascii=False),encoding='utf-8')
 print(json.dumps({'threads':len(thread_out),'replies':len(reply_out),'sheets':len(result['sheets']),'export_bytes':(W/'page_export.json').stat().st_size,'component_bytes':(W/'rendered_components.json').stat().st_size},ensure_ascii=False))
