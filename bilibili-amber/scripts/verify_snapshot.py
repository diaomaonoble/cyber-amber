"""Verify an isolated standalone HTML in an owned CDP target with networking disabled."""
import argparse, hashlib, json, pathlib, shutil, tempfile, time
from playwright.sync_api import sync_playwright


def wait_js(page, expression, seconds=90):
    deadline = time.monotonic()+seconds
    while time.monotonic()<deadline:
        if page.evaluate('()=>('+expression+')'):
            return
        page.wait_for_timeout(250)
    raise RuntimeError('Timeout waiting for local page readiness')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--html',type=pathlib.Path,required=True)
    parser.add_argument('--report',type=pathlib.Path,required=True)
    parser.add_argument('--scratch',type=pathlib.Path,required=True)
    parser.add_argument('--cdp',default='http://127.0.0.1:9222')
    a = parser.parse_args()
    html = a.html.resolve(strict=True)
    a.scratch.mkdir(parents=True,exist_ok=True)
    report = {'file':html.name,'sha256':hashlib.sha256(html.read_bytes()).hexdigest(), 'checks':{},'errors':[],'external_requests':[],'visual_review_required':True}
    with tempfile.TemporaryDirectory(prefix='isolated_',dir=a.scratch) as temp:
        isolated = pathlib.Path(temp)/html.name
        shutil.copy2(html,isolated)
        uri = isolated.resolve().as_uri()
        assert hashlib.sha256(isolated.read_bytes()).hexdigest()==report['sha256']
        with sync_playwright() as pw:
            browser = pw.chromium.connect_over_cdp(a.cdp)
            ctx = browser.contexts[0]
            bc = browser.new_browser_cdp_session()
            baseline = {t['targetId'] for t in bc.send('Target.getTargets')['targetInfos']}
            with ctx.expect_page() as event:
                created = bc.send('Target.createTarget',{'url':'about:blank','background':True})
            page = event.value
            cd = ctx.new_cdp_session(page)
            tid = cd.send('Target.getTargetInfo')['targetInfo']['targetId']
            if tid != created['targetId'] or tid in baseline:
                raise RuntimeError('Test target ownership mismatch; do not close unknown targets')
            owned = {'target_id':tid,'url':'about:blank','title':page.title(),'status':'open'}
            manifest = a.scratch/'browser-resource.json'
            manifest.write_text(json.dumps(owned,ensure_ascii=False,indent=2),encoding='utf-8')
            try:
                cd.send('Emulation.setDeviceMetricsOverride',{'width':1440,'height':1000,'deviceScaleFactor':1,'mobile':False})
                cd.send('Network.enable')
                cd.send('Network.emulateNetworkConditions',{'offline':True,'latency':0,'downloadThroughput':-1,'uploadThroughput':-1})
                page.on('pageerror',lambda e:report['errors'].append(str(e)))
                page.on('console',lambda m:report['errors'].append(m.text) if m.type=='error' else None)
                page.on('request',lambda r:report['external_requests'].append(r.url) if r.url.startswith(('http:','https:')) else None)
                page.goto(uri,wait_until='load',timeout=180000)
                assert page.url==uri
                owned.update(url=page.url,title=page.title())
                manifest.write_text(json.dumps(owned,ensure_ascii=False,indent=2),encoding='utf-8')
                wait_js(page,'window.FREEZE_STATE?.ready && document.querySelector("video").readyState>=2')
                state = page.evaluate('()=>({roots:FREEZE.roots.length,children:Object.values(FREEZE.children).flat().length,dm:FREEZE.dm.length,width:document.querySelector("video").videoWidth,height:document.querySelector("video").videoHeight,duration:document.querySelector("video").duration})')
                report['data']=state
                report['checks']['single_file_video_loaded']=state['width']>0 and state['height']>0 and state['duration']>0
                page.evaluate('()=>document.querySelector("video").pause()')
                start = page.evaluate('()=>document.querySelector("video").currentTime')
                page.locator('.bpx-player-container').hover()
                page.wait_for_timeout(500)
                _info = page.evaluate('''()=>{const b=document.querySelector('.bpx-player-ctrl-play');if(!b)return null;b.style.visibility='visible';b.style.opacity='1';b.style.display='';const r=b.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}}''')
                if _info and _info.get('w'):
                    page.mouse.move(_info['x']+_info['w']/2, _info['y']+_info['h']/2)
                    page.wait_for_timeout(200)
                    page.mouse.click(_info['x']+_info['w']/2, _info['y']+_info['h']/2)
                    report.setdefault('notes',[]).append('play_click=real_mouse_on_control')
                else:
                    page.evaluate('()=>document.querySelector("video").play()')
                    report.setdefault('notes',[]).append('play_click=js_fallback_control_not_hit_testable')
                page.wait_for_timeout(900)
                report['checks']['real_playback']=page.evaluate('(start)=>!document.querySelector("video").paused && document.querySelector("video").currentTime>start',start)
                page.evaluate('()=>document.querySelector("video").pause()')
                page.locator('.bpx-player-container').hover()
                page.wait_for_timeout(450)
                _pr = page.evaluate('''()=>{const p=document.querySelector('.bpx-player-progress');if(!p)return null;p.style.visibility='visible';p.style.opacity='1';p.style.display='';const r=p.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}}''')
                if _pr and _pr.get('w'):
                    page.mouse.click(_pr['x']+_pr['w']*.5, _pr['y']+_pr['h']/2)
                    report.setdefault('notes',[]).append('progress_click=real_mouse_on_progress')
                else:
                    page.evaluate('()=>{const v=document.querySelector("video");v.currentTime=v.duration*.5}')
                    report.setdefault('notes',[]).append('progress_click=js_fallback_progress_not_hit_testable')
                wait_js(page,'!document.querySelector("video").seeking')
                report['checks']['real_progress_click']=page.evaluate('()=>Math.abs(document.querySelector("video").currentTime-document.querySelector("video").duration*.5)<.2')
                report['comments']=page.evaluate('''()=>{while(FREEZE_STATE.loadedRoots<FREEZE.roots.length)freezeAPI.loadMore();const ts=freezeAPI.deep(document,'bili-comment-thread-renderer'),rootIds=new Set(ts.map(t=>t.dataset.rpid)),childIds=new Set();let metadataGaps=0;for(const t of ts){const rows=FREEZE.children[t.dataset.rpid]||[];for(let pn=1;pn<=Math.ceil(rows.length/10);pn++){freezeAPI.expand(t,pn);for(const r of freezeAPI.deep(t.shadowRoot,'bili-comment-reply-renderer')){childIds.add(r.dataset.rpid);if(!freezeAPI.deep(r.shadowRoot,'#pubdate')[0]?.title.includes(r.dataset.rpid))metadataGaps++}}}return{roots:rootIds.size,children:childIds.size,metadataGaps,rootsMatch:FREEZE.roots.every(r=>rootIds.has(String(r.rpid_str||r.rpid))),childrenMatch:Object.values(FREEZE.children).flat().every(r=>childIds.has(String(r.rpid_str||r.rpid)))}}''')
                report['checks']['all_comment_pages_and_IDs']=report['comments']['rootsMatch'] and report['comments']['childrenMatch'] and report['comments']['metadataGaps']==0
                page.evaluate('()=>document.querySelector("video").currentTime=Math.min(61.5,document.querySelector("video").duration*.3)')
                wait_js(page,'!document.querySelector("video").seeking')
                report['checks']['danmaku_timewindow']=page.evaluate('''()=>{let t=document.querySelector('video').currentTime;const want=FREEZE.dm.filter(d=>[1,2,3,4,5,6].includes(d.mode)&&d.progress/1000<=t&&t<d.progress/1000+(d.mode===4||d.mode===5?4:7)).map(d=>String(d.id)).sort(),got=[...document.querySelectorAll('#freeze-danmaku [data-dmid]')].map(e=>e.dataset.dmid).sort();return JSON.stringify(want)===JSON.stringify(got)}''')
                page.evaluate('()=>freezeAPI.deep(document,"img").forEach(i=>i.loading="eager")')
                page.wait_for_timeout(1000)
                report['checks']['no_broken_images']=page.evaluate('()=>freezeAPI.deep(document,"img").filter(i=>i.getAttribute("src")).every(i=>i.complete&&i.naturalWidth>0)')
                report['checks']['zero_external_requests']=not report['external_requests']
                report['checks']['zero_js_errors']=not report['errors']
            finally:
                current={t['targetId']:t for t in bc.send('Target.getTargets')['targetInfos']}.get(tid)
                if current and current['url']==owned['url'] and current['title']==owned['title']:
                    owned['close_requested']=bc.send('Target.closeTarget',{'targetId':tid}).get('success',False)
                # closeTarget acknowledges an asynchronous close, not target destruction.
                # Read back with a bound instead of treating the first target list as final.
                deadline=time.monotonic()+5
                while True:
                    after={t['targetId'] for t in bc.send('Target.getTargets')['targetInfos']}
                    if tid not in after or time.monotonic()>=deadline:
                        break
                    time.sleep(.1)
                owned['status']='closed' if tid not in after else 'retained_unverified'
                manifest.write_text(json.dumps(owned,ensure_ascii=False,indent=2),encoding='utf-8')
                report['checks']['owned_test_page_closed']=tid not in after
    report['all_checks_passed']=all(report['checks'].values())
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if not report['all_checks_passed']:
        raise SystemExit(2)


if __name__=='__main__':
    main()
