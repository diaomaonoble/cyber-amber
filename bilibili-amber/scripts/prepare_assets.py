import html as _html
import os
import json,pathlib,requests,re,hashlib,concurrent.futures,urllib.parse,mimetypes,time
from bs4 import BeautifulSoup
W=pathlib.Path(os.environ['BILI_FREEZE_WORK']);O=pathlib.Path(json.loads((W/'paths.json').read_text(encoding='utf-8'))['out']);E=json.loads((W/'page_export.json').read_text(encoding='utf-8'));R=json.loads((W/'rendered_components.json').read_text(encoding='utf-8'));A=O/'素材';A.mkdir(exist_ok=True)
S=requests.Session();S.trust_env=False;H={'User-Agent':'Mozilla/5.0','Referer':'https://www.bilibili.com/'}
def norm(u,base='https://www.bilibili.com/'):
 u=_html.unescape(u).strip().strip(chr(34)+chr(39))
 if u.startswith(('素材/','./素材/')):return u
 if not u or u.startswith(('data:','blob:','#')):return u
 return urllib.parse.urljoin(base,u).replace('http://','https://',1)
CSSURL=re.compile(r'url\(\s*[\"\']?([^\"\'\)]+)[\"\']?\s*\)',re.I)
assets=set();failures=[]
def css_collect(css,base='https://www.bilibili.com/'):
 def sub(m):
  u=norm(m.group(1),base)
  if u.startswith('https:'):assets.add(u)
  return 'url("'+u+'")'
 return CSSURL.sub(sub,css)

def fixsvg(s):
 for a,b in [('viewbox','viewBox'),('preserveaspectratio','preserveAspectRatio'),('gradientunits','gradientUnits'),('gradienttransform','gradientTransform'),('clippathunits','clipPathUnits')]:s=re.sub(r'\b'+a+'=',b+'=',s)
 return s
soup=BeautifulSoup(E['head']+E['body'],'html.parser')
# Account privacy: retain nav geometry, remove private account panel, badges and viewer avatar.
for x in soup.select('.header-avatar-wrap.right-entry__item'):
 x.clear();x.append(BeautifulSoup('<div style="width:36px;height:36px;border-radius:50%;background:#00aeec;color:white;display:flex;align-items:center;justify-content:center;font-size:12px">离线</div>','html.parser'))
for x in soup.select('.red-point,.red-num,.message-entry .v-popover,.dynamic-entry .v-popover,.favorite-entry .v-popover,.history-entry .v-popover'):x.decompose()
for box in soup.select('bili-comment-box'):
 av=box.select_one('#user-avatar')
 if av:av.clear();av.append(BeautifulSoup('<div style="width:40px;height:40px;border-radius:50%;background:#e3e5e7"></div>','html.parser'))
for x in soup.select('input.nav-search-input'):x['value']='';x['placeholder']='搜索'
for x in soup.select('script,noscript,iframe,base,link:not([rel="stylesheet"]),meta[http-equiv]'):x.decompose()
for x in soup.select('bili-comments template #feed'):
 x.clear() # all roots rebuilt from bank with real native rendered HTML
for x in soup.select('bili-comments template #continuations'):x.clear()
# Reset player's scroll/floating state; preserve native layout.
for x in soup.select('.bpx-player-container'):
 x['class']=['bpx-player-container','bpx-state-paused'];x['data-ctrl-hidden']='false';x['data-screen']='normal';x['style']=''
for x in soup.select('.bpx-player-row-dm-wrap'):x.clear()
for x in soup.select('.bpx-player-video-wrap video'):
 x.attrs={'id':'freeze-video','src':'素材/video.mp4','preload':'metadata','playsinline':''}
for x in soup.select('.bpx-player-context-menu,.bpx-player-mini-warp,.bpx-player-mini-wrap,.bpx-player-mini-mask,.bpx-player-bili-guide-all,.bpx-player-dialog-wrap'):x.decompose()
for x in soup.select('input,textarea'):
 if x.get('type')=='password':x.decompose()
for x in soup.select('[data-ctrl-hidden]'):x['data-ctrl-hidden']='false'
csslinks=[]
for link in soup.select('link[rel="stylesheet"]'):
 u=norm(link.get('href',''));rr=S.get(u,headers=H,timeout=35);rr.raise_for_status();css=css_collect(rr.text,u);style=soup.new_tag('style');style.string=css;link.replace_with(style);csslinks.append(u)

def process_html(text):
 def attr(m):
  key=m.group(1);value=m.group(3)
  if key.lower()=='srcset':
   # keep just the first concrete source; descriptors preserved if supplied
   val=[]
   for part in value.split(','):
    z=part.strip().split()
    if not z:continue
    u=norm(z[0]);
    if u.startswith('https:'):assets.add(u)
    val.append(' '.join([u]+z[1:]))
   value=', '.join(val)
  else:
   value=norm(value)
   if value.startswith('https:'):assets.add(value)
  return key+'='+m.group(2)+value+m.group(2)
 text=re.sub(r'\b(src|srcset|poster)=("|\')(.*?)\2',attr,text,flags=re.I|re.S)
 text=css_collect(text)
 return fixsvg(text)
# Data-src is not loaded; assign only to images whose src is missing.
for im in soup.select('img'):
 if not im.get('src') and im.get('data-src'):im['src']=im['data-src']
 im['loading']='eager'
 for a in ['data-src','data-original','crossorigin']:im.attrs.pop(a,None)
for tag in soup.find_all(True):
 for a in list(tag.attrs):
  if a.startswith('on') or a.startswith('data-user') or a.startswith('data-report') or a.startswith('data-track'):tag.attrs.pop(a,None)
# Store original source links as metadata only; navigation is disabled in runtime.
basehtml=process_html(str(soup))
threads={k:process_html(v) for k,v in R['threads'].items()};replies={k:process_html(v) for k,v in R['replies'].items()};sheets={k:css_collect(v) for k,v in R['sheets'].items()}
# Capture cover too, used as player poster while decoding.
B=json.loads((W/'baseline.json').read_text(encoding='utf-8'));cover=norm(B['video']['pic']);assets.add(cover)
print('asset URLs',len(assets),flush=True)
def download(u):
 name='a_'+hashlib.sha256(u.encode()).hexdigest()[:20];target=None
 r=S.get(u,headers=H,timeout=(15,55));r.raise_for_status();data=r.content;ctype=r.headers.get('content-type','').split(';')[0]
 ext=mimetypes.guess_extension(ctype) or pathlib.Path(urllib.parse.urlsplit(u).path).suffix or '.bin'
 if len(ext)>8:ext='.bin'
 target=A/(name+ext)
 if not data:raise RuntimeError('empty asset '+u)
 target.write_bytes(data);return u,{'path':'素材/'+target.name,'type':ctype,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
assetmap={}
with concurrent.futures.ThreadPoolExecutor(10) as pool:
 future={pool.submit(download,u):u for u in sorted(assets)}
 for f in concurrent.futures.as_completed(future):
  try:u,info=f.result();assetmap[u]=info
  except Exception as ex:failures.append({'url':future[f],'error':str(ex)})
  if len(assetmap)%100==0:print('assets downloaded',len(assetmap),flush=True)
result={'html':basehtml,'threads':threads,'replies':replies,'sheets':sheets,'assets':assetmap,'failures':failures,'cover':cover,'csslinks':csslinks}
(W/'prepared.json').write_text(json.dumps(result,ensure_ascii=False),encoding='utf-8')
(O/'数据/资源清单.json').write_text(json.dumps({'assets':assetmap,'failures':failures},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'downloaded':len(assetmap),'bytes':sum(x['bytes'] for x in assetmap.values()),'failed':failures},ensure_ascii=False,indent=2))
