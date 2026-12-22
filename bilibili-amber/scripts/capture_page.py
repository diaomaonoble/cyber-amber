"""Capture the starting metadata of an already-open Bilibili page; never export cookies."""
import argparse, datetime, json, pathlib, re
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--url', required=True)
    p.add_argument('--work', type=pathlib.Path, required=True)
    p.add_argument('--out', type=pathlib.Path, required=True)
    p.add_argument('--cdp', default='http://127.0.0.1:9222')
    a = p.parse_args()
    u = urlsplit(a.url)
    m = re.fullmatch(r'/video/(BV[0-9A-Za-z]{10})/?', u.path)
    if u.scheme not in ('https', 'http') or u.hostname not in ('www.bilibili.com', 'bilibili.com') or not m:
        raise ValueError('Supply the exact normal Bilibili video URL; do not silently repair invalid identifiers')
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    if (work/'baseline.json').exists() or (work/'paths.json').exists():
        raise FileExistsError('Use a fresh work directory; existing captures are not overwritten')
    with sync_playwright() as pw:
        b = pw.chromium.connect_over_cdp(a.cdp)
        matches = [x for c in b.contexts for x in c.pages
                   if urlsplit(x.url).hostname in ('www.bilibili.com', 'bilibili.com')
                   and urlsplit(x.url).path.rstrip('/') == '/video/'+m[1]]
        if len(matches) != 1:
            raise RuntimeError('Need exactly one verified open video tab; found '+str(len(matches)))
        page = matches[0]
        ctx = page.context
        target_id = ctx.new_cdp_session(page).send('Target.getTargetInfo')['targetInfo']['targetId']
        meta = page.evaluate('''()=>({url:location.href,title:document.title,scrollY,viewport:{w:innerWidth,h:innerHeight},time:document.querySelector('video')?.currentTime,paused:document.querySelector('video')?.paused,video:window.__INITIAL_STATE__?.videoData,play:window.__playinfo__})''')
        if not meta.get('video') or not meta.get('play'):
            raise RuntimeError('Video metadata/play info not loaded; inspect the real page instead of guessing')
        if meta['video'].get('bvid') != m[1]:
            raise RuntimeError('URL and page metadata BVID mismatch')
        meta['requested_url'] = a.url
        meta['captured_at'] = datetime.datetime.now().astimezone().isoformat()
        (work/'baseline.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
        (work/'paths.json').write_text(json.dumps({'work':str(work),'out':str(out),'cdp':a.cdp,'target_id':target_id},ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'work':str(work),'out':str(out),'target_id':target_id,'bvid':m[1], 'aid':meta['video']['aid'],'cid':meta['video']['cid']},ensure_ascii=False))


if __name__ == '__main__':
    main()
