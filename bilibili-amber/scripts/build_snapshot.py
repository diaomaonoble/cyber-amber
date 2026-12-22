import os
import pathlib,json,re,gzip,base64,mimetypes,datetime
W=pathlib.Path(os.environ['BILI_FREEZE_WORK']);O=pathlib.Path(json.loads((W/'paths.json').read_text(encoding='utf-8'))['out']);P=json.loads((W/'prepared.json').read_text(encoding='utf-8'));B=json.loads((W/'baseline.json').read_text(encoding='utf-8'));D=O/'数据'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
roots=load(D/'主评论.json');children=load(D/'子评论.json');hot=load(D/'热门顺序.json');audit=load(D/'采集审计.json');dm=load(D/'弹幕.json')
# Strip transport/session tracking fields; only public content is included.
def public(r):
 return {k:v for k,v in r.items() if k not in ['track_info','dynamic_id_str','note_cvid_str','replies','action']}
previews={}
for rawpath in sorted(W.glob('main_[23]_*.json')):
 raw=load(rawpath).get('data') or {}
 for r in (raw.get('top_replies') or [])+(raw.get('replies') or []):
  previews[str(r.get('rpid_str') or r['rpid'])]=[str(c.get('rpid_str') or c['rpid']) for c in (r.get('replies') or [])]
basebank={'previews':previews,'roots':[public(r) for r in roots],'children':{k:[public(r) for r in rs] for k,rs in children.items()},'hot':hot,'meta':B['video'],'audit':audit,'dm':dm,'startTime':B['time'],'initialReplyCount':B['video']['stat']['reply']}
css='''
html,body{scroll-behavior:auto!important}.bpx-player-container{cursor:default!important}.bpx-player-container[data-ctrl-hidden="false"] .bpx-player-control-wrap{opacity:1!important;visibility:visible!important;transform:none!important}.bpx-player-container[data-ctrl-hidden="false"] .bpx-player-control-top{visibility:visible!important;opacity:1!important}.bpx-player-video-wrap video{object-fit:contain!important;width:100%!important;height:100%!important}.bpx-player-container.freeze-webscreen,.bpx-player-container:fullscreen{position:fixed!important;inset:0!important;width:100vw!important;height:100vh!important;z-index:100000!important;background:#000}.bpx-player-mini-warp,.bpx-player-mini-wrap{display:none!important}#freeze-danmaku{position:absolute;inset:0;overflow:hidden;pointer-events:none;z-index:12}#freeze-info{position:fixed;bottom:12px;left:12px;z-index:9999;border:1px solid #e3e5e7;border-radius:16px;background:#ffffffed;color:#9499a0;font:12px 'Microsoft YaHei',sans-serif;padding:5px 12px;cursor:pointer}#freeze-toast{position:fixed;left:50%;bottom:60px;transform:translate(-50%,20px);opacity:0;transition:.18s;background:#18191ced;color:#fff;padding:12px 20px;border-radius:8px;font:14px 'Microsoft YaHei',sans-serif;z-index:200000;pointer-events:none}#freeze-toast.show{opacity:1;transform:translate(-50%,0)}#freeze-dialog{max-width:min(720px,90vw);max-height:84vh;overflow:auto;border:1px solid #e3e5e7;border-radius:12px;padding:28px;background:white;color:#18191c;box-shadow:0 12px 60px #0003;font:14px/1.8 'Microsoft YaHei',sans-serif}#freeze-dialog::backdrop{background:#0008}#freeze-dialog h2{font-size:20px;margin:0 40px 20px 0}#freeze-dialog dt{color:#9499a0;font-size:12px}#freeze-dialog dd{margin:0 0 10px;word-break:break-all}#freeze-dialog .freeze-close{position:absolute;right:12px;top:8px;font-size:25px;background:none;border:0;cursor:pointer}.freeze-original{white-space:pre-wrap;border-top:1px solid #e3e5e7;padding-top:16px}.freeze-dm-table{font-size:12px;color:#61666d;max-height:380px;overflow:auto}.freeze-dm-head,.freeze-dm-row{display:grid;grid-template-columns:44px 1fr 80px;gap:8px;padding:6px 10px;line-height:20px}.freeze-dm-row{cursor:pointer}.freeze-dm-row:hover{background:#f1f2f3}.freeze-dm-row span:nth-child(2){overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.freeze-dm-head{background:#f1f2f3;position:sticky;top:0}
'''
runtime=(pathlib.Path(__file__).parent/'offline_runtime.js').read_text(encoding='utf-8')
# Native shadow CSS needs a small local button style for offline paging.
P['sheets']['s0']+='\n#freeze-more-comments{display:block;margin:24px auto;background:#f1f2f3;color:var(--text2);border:0;border-radius:6px;padding:12px 24px;font:13px var(--bili-font-family);cursor:pointer}#freeze-more-comments:disabled{background:transparent;color:var(--text3)}'
asset_data={u:'data:'+x['type']+';base64,'+base64.b64encode((O/x['path']).read_bytes()).decode() for u,x in P['assets'].items()}
pattern=re.compile('|'.join(re.escape(u) for u in sorted(P['assets'],key=len,reverse=True)))
def replace_assets(text,single):
 return pattern.sub(lambda m:asset_data[m.group(0)] if single else P['assets'][m.group(0)]['path'],text).replace(' shadowrootmode="open"','')
def build(single):
 bank={**basebank,'sheets':{k:replace_assets(v,single) for k,v in P['sheets'].items()},'threads':{k:replace_assets(v,single) for k,v in P['threads'].items()},'replies':{k:replace_assets(v,single) for k,v in P['replies'].items()}}
 data=base64.b64encode(gzip.compress(json.dumps(bank,ensure_ascii=False,separators=(',',':')).encode(),compresslevel=8)).decode()
 html=replace_assets(P['html'],single)
 html=html.replace('<head>','<head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data: blob: file:; media-src data: blob: file:; font-src data: blob: file:; style-src \'unsafe-inline\' data: file:; script-src \'unsafe-inline\'; connect-src \'none\'; object-src \'none\'; base-uri \'none\'; form-action \'none\'"><meta name="referrer" content="no-referrer">',1)
 html=html.replace('</head>','<style>'+css+'</style></head>',1)
 html=html.replace('src="素材/video.mp4"','src=""' if single else 'src="素材/video.mp4"')
 video_data=''
 if single:
  vp=O/'素材/video.mp4';chunks=[]
  with vp.open('rb') as f:
   while buf:=f.read(3*1024*1024):chunks.append('<script type="application/octet-stream">'+base64.b64encode(buf).decode()+'</script>')
  video_data='<div id="freeze-video-b64" hidden>'+''.join(chunks)+'</div>'
 html=html.replace('</body>',video_data+'<script id="freeze-bank" type="application/octet-stream">'+data+'</script><script>'+runtime.replace('</script','<\\/script')+'</script></body>',1)
 # Preserve source root language, then add ordinary HTML root.
 html='<!DOCTYPE html><html lang="zh-Hans">'+html+'</html>'
 name='完整单文件快照.html' if single else '打开快照.html';path=O/name;path.write_text(html,encoding='utf-8');print(json.dumps({'file':str(path),'bytes':path.stat().st_size,'compressed_bank_chars':len(data)},ensure_ascii=False),flush=True)
 return path
paths=[build(False),build(True)]
(W/'built.json').write_text(json.dumps([str(x) for x in paths],ensure_ascii=False),encoding='utf-8')
# Remove browser transport fields from the human-readable data exports too.
(D/'主评论.json').write_text(json.dumps([public(r) for r in roots],ensure_ascii=False,indent=2),encoding='utf-8');(D/'子评论.json').write_text(json.dumps({k:[public(r) for r in rs] for k,rs in children.items()},ensure_ascii=False,indent=2),encoding='utf-8')
