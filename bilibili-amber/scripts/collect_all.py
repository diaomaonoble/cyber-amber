import os
import json,pathlib,time,datetime,requests,concurrent.futures,subprocess,math
W=pathlib.Path(os.environ['BILI_FREEZE_WORK']); B=json.loads((W/'baseline.json').read_text(encoding='utf-8')); O=pathlib.Path(json.loads((W/'paths.json').read_text(encoding='utf-8'))['out']); D=O/'数据';D.mkdir(exist_ok=True); (O/'素材').mkdir(exist_ok=True)
S=requests.Session();S.trust_env=False;H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/153.0.0.0 Safari/537.36','Referer':B['url']}
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def get(u):
 r=S.get(u,headers=H,timeout=35);r.raise_for_status();j=r.json()
 if j.get('code')!=0:raise RuntimeError(str({'url':u,'code':j.get('code'),'message':j.get('message')}))
 return j
A=B['video']['aid'];C=B['video']['cid'];start=datetime.datetime.now().astimezone().isoformat();trace=[]
def main_comments():
 roots={}; hot=[]; counts=[]
 for mode in [2,3]:
  n=0;seen=set()
  for page in range(250):
   j=get(f'https://api.bilibili.com/x/v2/reply/main?type=1&oid={A}&mode={mode}&next={n}&ps=20');d=j['data']; dump(W/f'main_{mode}_{page:03}.json',j)
   top=(d.get('top_replies') or [])+list((d.get('top') or {}).values());items=[r for r in top+(d.get('replies') or []) if isinstance(r,dict) and r.get('rpid')]
   for r in items:
    key=str(r.get('rpid_str') or r['rpid']);roots[key]=r
    if mode==3 and key not in hot:hot.append(key)
   cur=d['cursor'];counts.append(cur.get('all_count'));trace.append({'mode':mode,'page':page,'cursor':n,'received':len(items),'unique_roots':len(roots),'all_count':cur.get('all_count'),'is_end':cur.get('is_end')})
   print(f'roots mode={mode} page={page} roots={len(roots)} count={cur.get("all_count")}',flush=True)
   nxt=cur.get('next',0)
   if cur.get('is_end') or nxt==0 or not items:break
   if nxt in seen:raise RuntimeError('Repeated main comment cursor '+str(nxt))
   seen.add(nxt);n=nxt;time.sleep(0.85)
  else:raise RuntimeError('Comment page safety limit')
 dump(D/'主评论.json',list(roots.values()));dump(D/'热门顺序.json',hot)
 children={}; gaps=[]
 for i,(key,r) in enumerate(roots.items()):
  if not r.get('rcount'):continue
  acc={};expected=0
  for pn in range(1,500):
   j=get(f'https://api.bilibili.com/x/v2/reply/reply?type=1&oid={A}&root={key}&ps=20&pn={pn}');d=j['data'];dump(W/f'sub_{key}_{pn:03}.json',j)
   expected=d['page']['count'];items=d.get('replies') or []
   for v in items:acc[str(v.get('rpid_str') or v['rpid'])]=v
   if pn*20>=expected or not items:break
   time.sleep(0.85)
  children[key]=list(acc.values())
  if len(acc)!=expected:gaps.append({'root':key,'page_count':expected,'captured':len(acc),'rcount':r['rcount']})
  if i%10==0:print(f'sub roots_processed={i} children={sum(map(len,children.values()))}',flush=True)
  dump(D/'子评论.json',children);time.sleep(0.85)
 end=datetime.datetime.now().astimezone().isoformat()
 summary={'start':start,'end':end,'page_counts':sorted(set(x for x in counts if x is not None)),'roots':len(roots),'children':sum(map(len,children.values())),'total':len(roots)+sum(map(len,children.values())),'child_gaps':gaps,'trace':trace,'root_rcount_sum':sum(r.get('rcount',0) for r in roots.values())}
 dump(D/'采集审计.json',summary);return summary

def varint(b,i):
 v=0;s=0
 while True:
  a=b[i];i+=1;v|=(a&127)<<s
  if not a&128:return v,i
  s+=7

def fields(b):
 i=0;out=[]
 while i<len(b):
  t,i=varint(b,i);n=t>>3;w=t&7
  if w==0:v,i=varint(b,i)
  elif w==2:l,i=varint(b,i);v=b[i:i+l];i+=l
  elif w==1:v=b[i:i+8];i+=8
  elif w==5:v=b[i:i+4];i+=4
  else:raise RuntimeError('Unsupported protobuf wire '+str(w))
  out.append((n,v))
 return out

def danmaku():
 rows=[]
 for seg in range(1,math.ceil(B['video']['duration']/360)+1):
  r=S.get(f'https://api.bilibili.com/x/v2/dm/web/seg.so?type=1&oid={C}&segment_index={seg}',headers=H,timeout=35);r.raise_for_status();(D/f'弹幕分段_{seg}.protobuf').write_bytes(r.content)
  for n,raw in fields(r.content):
   if n!=1 or not isinstance(raw,bytes):continue
   obj={}
   names={1:'id',2:'progress',3:'mode',4:'fontsize',5:'color',6:'midHash',7:'content',8:'ctime',9:'weight',10:'action',11:'pool',12:'idStr',13:'attr',14:'animation'}
   for k,v in fields(raw):
    if isinstance(v,bytes):v=v.decode('utf-8',errors='replace')
    if k in (1,8):v=str(v)
    obj[names.get(k,str(k))]=v
   obj['id']=obj.get('idStr') or obj.get('id');rows.append(obj)
 dump(D/'弹幕.json',rows);return {'danmaku':len(rows)}

def dl(url,path,backups=None):
 urls=[url]+[u for u in (backups or []) if u]
 last=None
 for u in urls:
  for attempt in range(3):
   try:
    with S.get(u,headers=H,timeout=(20,90),stream=True) as r:
     r.raise_for_status()
     with path.open('wb') as f:
      for c in r.iter_content(1024*1024):f.write(c)
    return path.stat().st_size
   except Exception as e:
    last=e;time.sleep(1.5*(attempt+1))
 raise last

def fresh_play(qn=64):
 bv=B['video']['bvid']
 try:
  return get(f'https://api.bilibili.com/x/player/playurl?bvid={bv}&cid={C}&qn={qn}&fnval=4048&fourk=0')['data']
 except Exception:
  return get(f'https://api.bilibili.com/x/player/playurl?bvid={bv}&cid={C}&qn=32&fnval=4048&fourk=0')['data']

def media():
 dash=fresh_play()['dash'];v=max((v for v in dash['video'] if v['codecs'].startswith('avc1')),key=lambda x:(x['height'],x['bandwidth']));a=max(dash['audio'],key=lambda x:x['bandwidth'])
 tmpv=W/'video.m4s';tmpa=W/'audio.m4s';vp=O/'素材'/'video.mp4'
 with concurrent.futures.ThreadPoolExecutor(2) as pool:
  vf=pool.submit(dl,v.get('baseUrl') or v['base_url'],tmpv,v.get('backupUrl') or v.get('backup_url'));af=pool.submit(dl,a.get('baseUrl') or a['base_url'],tmpa,a.get('backupUrl') or a.get('backup_url'));vs=vf.result();asz=af.result()
 subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(tmpv),'-i',str(tmpa),'-c','copy','-movflags','+faststart',str(vp)],check=True)
 r=subprocess.run(['ffprobe','-v','quiet','-show_format','-show_streams','-of','json',str(vp)],capture_output=True,text=True,check=True);probe=json.loads(r.stdout);dump(D/'视频校验.json',probe)
 return {'video_bytes':vp.stat().st_size,'resolution':[v['width'],v['height']],'duration':probe['format']['duration'],'streams':[{k:x.get(k) for k in ['codec_name','codec_type','width','height']} for x in probe['streams']]}

if __name__=='__main__':
 dump(D/'视频元数据.json',B['video'])
 with concurrent.futures.ThreadPoolExecutor(3) as ex:
  fs={k:ex.submit(f) for k,f in [('comments',main_comments),('danmaku',danmaku),('media',media)]}
  results={k:f.result() for k,f in fs.items()}
 dump(W/'collection_result.json',results);print(json.dumps(results,ensure_ascii=False,indent=2),flush=True)
