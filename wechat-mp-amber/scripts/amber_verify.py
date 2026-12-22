# -*- coding: utf-8 -*-
"""微信公众号琥珀 · 断网验收（必须跑）

用法：python amber_verify.py --file ./out/x.html [--expect-pages 87] [--expect-newest 2026-10-22]
返回：全部检查通过时最后打印 PASS。
"""
import argparse, json, os
from playwright.sync_api import sync_playwright


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--expect-pages", type=int, default=0)
    ap.add_argument("--expect-newest", default="", help="期望排在首条的日期前缀，如 2026-10-22")
    args = ap.parse_args()
    src = "file:///" + os.path.abspath(args.file).replace("\\", "/")

    rep = {}
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, locale="zh-CN")
        net = []
        ctx.route("**/*", lambda r, q: (r.continue_() if q.url.startswith("file://")
                                        else (net.append(q.url[:70]), r.abort())))
        pg = ctx.new_page()
        pg.goto(src, wait_until="load", timeout=180000)
        pg.wait_for_timeout(1500)
        rep["pages"] = pg.evaluate("Object.keys(PAGES).length")
        rep["first"] = pg.evaluate("""(() => { const li = document.querySelector('#amberRoot ul.album__list > li[data-amber-date]');
            return li ? {date: li.getAttribute('data-amber-date'), page: li.getAttribute('data-page')} : null; })()""")
        # 排序开关
        if pg.query_selector("#amberRoot .album-sort__wrp"):
            before = rep["first"]["date"] if rep["first"] else None
            pg.click("#amberRoot .album-sort__wrp"); pg.wait_for_timeout(350)
            after = pg.evaluate("document.querySelector('#amberRoot ul.album__list > li[data-amber-date]').getAttribute('data-amber-date')")
            rep["sort_toggle"] = [before, after]
            pg.click("#amberRoot .album-sort__wrp")
        # 抽样一篇：文末三处 + 悬空检查
        rep["dangling"] = pg.evaluate("""(() => {
            const keys = new Set(Object.keys(PAGES)); const bad = [];
            Object.keys(PAGES).forEach(k => { const d = document.createElement('div'); d.innerHTML = PAGES[k].html;
              d.querySelectorAll('[data-page]').forEach(el => { const v = el.getAttribute('data-page');
                if (v && !keys.has(v)) bad.push([k, v]); }); });
            return {count: bad.length, sample: bad.slice(0,5)}; })()""")
        sample = pg.evaluate("""(() => { const k = Object.keys(PAGES).find(x => x !== 'index' && PAGES[x].html.includes('album_read_nav_prev'));
            return k; })()""")
        if sample:
            pg.goto(src + "#/" + sample, wait_until="load"); pg.wait_for_timeout(900)
            rep["nav"] = pg.evaluate("""(() => {
                const q = s => document.querySelector('#amberRoot ' + s);
                const prev = q('.album_read_nav_prev'), next = q('.album_read_nav_next');
                return {prev: prev && prev.getAttribute('data-page'), next: next && next.getAttribute('data-page'),
                        dir: (q('.js_album_directory__name')||{}).getAttribute ? q('.js_album_directory__name').getAttribute('data-page') : null}; })()""")
            if rep["nav"].get("next"):
                pg.click("#amberRoot .album_read_nav_next"); pg.wait_for_timeout(800)
                rep["next_click"] = pg.evaluate("location.hash")
        rep["network"] = net
        b.close()

    ok = True
    checks = []
    checks.append(("网络请求 0 次", len(rep["network"]) == 0))
    checks.append(("无悬空 data-page", rep["dangling"]["count"] == 0))
    if args.expect_pages:
        checks.append(("页数=%d" % args.expect_pages, rep["pages"] == args.expect_pages))
    if args.expect_newest and rep.get("first"):
        checks.append(("首条为最新", (rep["first"].get("date") or "").startswith(args.expect_newest)))
    for name, good in checks:
        print(("PASS " if good else "FAIL ") + name)
        ok = ok and good
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    print("PASS" if ok else "FAILED")


if __name__ == "__main__":
    main()
