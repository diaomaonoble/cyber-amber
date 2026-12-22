"""Portable orchestration entry point; no external skill or creator-specific paths."""
import argparse, datetime, hashlib, importlib.metadata, json, os, pathlib, shutil, subprocess, sys
from urllib.parse import urlsplit

SCRIPTS = pathlib.Path(__file__).resolve().parent


def doctor(cdp, browser=True):
    result = {'python_ok': sys.version_info >= (3, 11), 'packages': {}, 'programs': {}}
    for dist in ('requests', 'beautifulsoup4', 'playwright'):
        try:
            result['packages'][dist] = importlib.metadata.version(dist)
        except importlib.metadata.PackageNotFoundError:
            result['packages'][dist] = None
    for name in ('ffmpeg', 'ffprobe'):
        result['programs'][name] = bool(shutil.which(name))
    if browser:
        import requests
        session = requests.Session()
        session.trust_env = False
        response = session.get(cdp.rstrip('/')+'/json/version', timeout=10)
        response.raise_for_status()
        result['browser_cdp'] = bool(response.json().get('webSocketDebuggerUrl'))
    result['ok'] = result['python_ok'] and all(result['packages'].values()) and all(result['programs'].values()) and (not browser or result['browser_cdp'])
    return result


def run(name, args, env, work):
    completed = subprocess.run([sys.executable, str(SCRIPTS/name), *map(str,args)], env=env, cwd=work)
    if completed.returncode:
        raise RuntimeError(name+' failed; inspect evidence, fix the cause, then resume deliberately')


def source_comments(work, cdp, restore=False):
    from playwright.sync_api import sync_playwright
    meta = json.loads((work/'baseline.json').read_text(encoding='utf-8'))
    canonical = meta['url'].split('?')[0].rstrip('/')
    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(cdp)
        matches = [x for c in browser.contexts for x in c.pages if x.url.split('?')[0].rstrip('/') == canonical]
        if len(matches) != 1:
            raise RuntimeError('Cannot safely identify the original video page')
        page = matches[0]
        if restore:
            page.evaluate('(y)=>{document.querySelector("#__freeze_stage")?.remove();scrollTo(0,y)}',meta.get('scrollY',0))
            return
        page.locator('bili-comments').scroll_into_view_if_needed(timeout=30000)
        for _ in range(100):
            if page.evaluate('()=>!!document.querySelector("bili-comments")?.shadowRoot?.querySelector("bili-comment-thread-renderer")'):
                return
            page.wait_for_timeout(300)
        raise RuntimeError('Native comment thread not available; inspect login/permissions or unsupported empty/disabled comments')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url')
    parser.add_argument('--work', type=pathlib.Path, default=pathlib.Path('./work'))
    parser.add_argument('--out', type=pathlib.Path)
    parser.add_argument('--cdp', default='http://127.0.0.1:9222')
    parser.add_argument('--doctor', action='store_true')
    parser.add_argument('--skip-browser-check', action='store_true')
    parser.add_argument('--rebuild-only', action='store_true')
    parser.add_argument('--no-verify', action='store_true')
    parser.add_argument('--zip', dest='zip_path', type=pathlib.Path)
    a = parser.parse_args()
    if a.doctor:
        status = doctor(a.cdp, not a.skip_browser_check)
        print(json.dumps(status,ensure_ascii=False,indent=2))
        if not status['ok']:
            raise SystemExit(2)
        return
    status = doctor(a.cdp, not a.no_verify or not a.rebuild_only)
    if not status['ok']:
        raise RuntimeError('Missing prerequisites: '+json.dumps(status))
    work = a.work.resolve()
    work.mkdir(parents=True,exist_ok=True)
    env = dict(os.environ, BILI_FREEZE_WORK=str(work), BILI_FREEZE_CDP=a.cdp, PYTHONDONTWRITEBYTECODE='1')
    if a.rebuild_only:
        paths = json.loads((work/'paths.json').read_text(encoding='utf-8'))
        out = pathlib.Path(paths['out']).resolve()
        if a.out and a.out.resolve() != out:
            raise ValueError('Rebuild requires the assets/data directory already recorded in this capture')
        for f in ('prepared.json','baseline.json'):
            if not (work/f).is_file():
                raise FileNotFoundError(f)
    else:
        if not a.url or not a.out:
            parser.error('New collection requires --url and --out; use a fresh --work')
        out = a.out.resolve()
        if out.exists() and any(out.iterdir()):
            raise FileExistsError('Use a new empty output directory')
        run('capture_page.py',['--url',a.url,'--work',work,'--out',out,'--cdp',a.cdp],env,work)
        try:
            source_comments(work,a.cdp)
            run('collect_browser_comments.py',[],env,work)
            audit = json.loads((out/'数据/采集审计.json').read_text(encoding='utf-8'))
            if audit.get('child_gaps'):
                raise RuntimeError('Comment child-count gaps; do not claim completeness')
            run('collect_media_danmaku.py',[],env,work)
            run('export_native.py',[],env,work)
        finally:
            source_comments(work,a.cdp,restore=True)
        run('prepare_assets.py',[],env,work)
    prepared = json.loads((work/'prepared.json').read_text(encoding='utf-8'))
    if prepared.get('failures'):
        raise RuntimeError('Unresolved assets; inspect prepared.json failures before building')
    run('build_snapshot.py',[],env,work)
    html = out/'完整单文件快照.html'
    if not a.no_verify:
        run('verify_snapshot.py',['--html',html,'--report',out/'断网验收.json','--cdp',a.cdp,'--scratch',work/'verification'],env,work)
    if a.zip_path:
        if a.no_verify:
            raise RuntimeError('Do not auto-publish a ZIP when verification was explicitly skipped')
        digest = hashlib.sha256(html.read_bytes()).hexdigest()
        run('package_snapshot.py',['--html',html,'--zip',a.zip_path.resolve(),'--expected-sha256',digest,'--scratch',work/'scratch'],env,work)
    print(json.dumps({'html':str(html),'offline_check_performed':not a.no_verify,'visual_comparison_still_required':True},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
