# -*- coding: utf-8 -*-
"""微信公众号琥珀 · 采集阶段（可断点续跑）

用法：
  python amber_capture.py --biz Mzg5...== --album-id 4152... --work ./work/amber01
  python amber_capture.py --urls urls.txt --work ./work/amber02

产物：<work>/album_dom.html（合集页运行时 DOM，可选）、<work>/pages_raw/<key>.html、
      <work>/assets/{css,img}/、<work>/manifest.json
"""
import argparse, hashlib, json, mimetypes, os, re, urllib.parse
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0")
url_re = re.compile(r"url\(\s*(['\"]?)([^'\")]+)\1\s*\)")


def key_of(url):
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    return "%s_%s" % (q.get("mid", ["0"])[0], q.get("idx", ["1"])[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--biz", help="链接里的 __biz 参数")
    ap.add_argument("--album-id", help="合集/专辑 id（appmsgalbum 的 album_id）")
    ap.add_argument("--urls", help="一行一个文章链接的 txt（无合集时用）")
    ap.add_argument("--work", required=True)
    ap.add_argument("--limit", type=int, default=0, help="只采前 N 篇（调试用）")
    args = ap.parse_args()

    WORK = args.work
    RAW = os.path.join(WORK, "pages_raw"); os.makedirs(RAW, exist_ok=True)
    ASSETS = os.path.join(WORK, "assets")
    os.makedirs(os.path.join(ASSETS, "css"), exist_ok=True)
    os.makedirs(os.path.join(ASSETS, "img"), exist_ok=True)
    MAN = os.path.join(WORK, "manifest.json")
    man = json.load(open(MAN, encoding="utf-8")) if os.path.exists(MAN) else \
        {"articles": {}, "css": {}, "img": {}, "album": None, "errors": []}

    def save():
        json.dump(man, open(MAN, "w", encoding="utf-8"), ensure_ascii=False)

    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)   # headless shell 会 Page crashed
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, user_agent=UA,
                            locale="zh-CN", timezone_id="Asia/Shanghai", color_scheme="light")
        pg = ctx.new_page()

        def fetch(url, referer):
            if not url or not url.startswith("http"):
                return None
            if url in man["img"]:
                return man["img"][url]
            try:
                r = ctx.request.get(url, headers={"Referer": referer, "Accept": "*/*"}, timeout=45000)
                body = r.body(); ct = (r.headers.get("content-type") or "").lower()
            except Exception as e:
                man["errors"].append([url[:120], str(e)[:100]]); return None
            if not body or "text/html" in ct:
                return None
            ext = mimetypes.guess_extension(ct.split(";")[0].strip()) or ".bin"
            if ext in (".jpe", ".jpeg"):
                ext = ".jpg"
            fn = hashlib.sha1(body).hexdigest()[:18] + ext
            open(os.path.join(ASSETS, "img", fn), "wb").write(body)
            man["img"][url] = "assets/img/" + fn
            return man["img"][url]

        def css_local(url, referer):
            if not url or not url.startswith("http"):
                return None
            if url in man["css"]:
                return man["css"][url]
            try:
                css = ctx.request.get(url, headers={"Referer": referer}, timeout=45000).text()
            except Exception as e:
                man["errors"].append([url[:120], str(e)[:100]]); return None

            def rep(m):
                ref = m.group(2).strip()
                if ref.startswith(("data:", "#", "about:")):
                    return m.group(0)
                loc = fetch(urllib.parse.urljoin(url, ref), url)
                return "url(../%s)" % loc[len("assets/"):] if loc else "none"

            css = url_re.sub(rep, css)
            fn = hashlib.sha1(css.encode()).hexdigest()[:14] + ".css"
            open(os.path.join(ASSETS, "css", fn), "w", encoding="utf-8").write(css)
            man["css"][url] = "assets/css/" + fn
            save()
            return man["css"][url]

        items = []
        # ---------- 合集页 ----------
        if args.biz and args.album_id:
            album_url = ("https://mp.weixin.qq.com/mp/appmsgalbum?__biz=%s&action=getalbum&album_id=%s"
                         % (args.biz, args.album_id))
            pg.goto(album_url, wait_until="load", timeout=90000)
            pg.wait_for_timeout(3000)
            last = -1
            for _ in range(50):
                n = pg.evaluate("document.querySelectorAll('li.album__list-item[data-link]').length")
                if n == last and n > 0:
                    break
                last = n
                pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                pg.wait_for_timeout(900)
            pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(600)
            dom = pg.content()
            open(os.path.join(WORK, "album_dom.html"), "w", encoding="utf-8").write(dom)
            soup = BeautifulSoup(dom, "lxml")
            if man["album"] is None:
                cmap, imap = {}, {}
                for link in soup.find_all("link", rel="stylesheet"):
                    u = urllib.parse.urljoin("https://mp.weixin.qq.com/", link.get("href", ""))
                    loc = css_local(u, "https://mp.weixin.qq.com/")
                    if loc: cmap[u] = loc
                for m in re.finditer(r'url\(\s*&quot;([^&]+)&quot;\s*\)', dom):
                    u = m.group(1).replace("&amp;", "&")
                    loc = fetch(u, "https://mp.weixin.qq.com/")
                    if loc: imap[u] = loc
                for img in soup.find_all("img"):
                    u = img.get("src") or img.get("data-src") or ""
                    loc = fetch(u, "https://mp.weixin.qq.com/")
                    if loc: imap[u] = loc
                man["album"] = {"css": cmap, "img": imap, "url": album_url, "title": soup.title.string if soup.title else ""}
                save()
                print("album assets: css=%d img=%d" % (len(cmap), len(imap)), flush=True)
            for li in soup.select("li.album__list-item[data-link], li.album__item[data-link]"):
                u = (li.get("data-link") or "").replace("&amp;", "&")
                txt = li.get_text("\n", strip=True)
                items.append({"key": key_of(u), "url": u, "title": (txt.split("\n") or [""])[0]})
        elif args.urls:
            for line in open(args.urls, encoding="utf-8"):
                u = line.strip()
                if u.startswith("http"):
                    items.append({"key": key_of(u), "url": u, "title": ""})

        todo = [x for x in items if x["key"] not in man["articles"]]
        if args.limit:
            todo = todo[:args.limit]
        print("items=%d todo=%d" % (len(items), len(todo)), flush=True)

        # ---------- 逐篇 ----------
        for i, it in enumerate(todo, 1):
            try:
                pg.goto(it["url"], wait_until="load", timeout=90000)
                pg.wait_for_timeout(2200)
                h = pg.evaluate("Math.max(document.body.scrollHeight, document.documentElement.scrollHeight)")
                y = 0
                while y < h:
                    pg.evaluate("window.scrollTo(0,%d)" % y); pg.wait_for_timeout(120); y += 800
                pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(500)
                dom = pg.content()
                meta = pg.evaluate("""(() => ({
                    title: (document.querySelector('#activity-name')||{}).innerText || document.title,
                    tool: (document.querySelector('.rich_media_tool')||{}).innerText || '',
                    css: [...document.querySelectorAll('link[rel=stylesheet]')].map(l => l.href),
                    imgs: [...new Set([...document.images].map(i => i.currentSrc || i.src)
                             .filter(s => s && s.startsWith('http') && s !== location.href))]
                }))()""")
                cmap = {}
                for u in meta["css"]:
                    loc = css_local(u.replace("http://", "https://"), it["url"])
                    if loc: cmap[u] = loc
                imap = {}
                for u in meta["imgs"]:
                    loc = fetch(u, it["url"])
                    if loc: imap[u] = loc
                open(os.path.join(RAW, it["key"] + ".html"), "w", encoding="utf-8").write(dom)
                man["articles"][it["key"]] = {"title": meta["title"], "tool": meta["tool"], "url": it["url"],
                                               "css": cmap, "img": imap}
                save()
                print("[%d/%d] ok %s %s" % (i, len(todo), it["key"], meta["title"][:20]), flush=True)
            except Exception as e:
                man["errors"].append([it["key"], type(e).__name__ + ": " + str(e)[:100]]); save()
                print("[%d/%d] FAIL %s %s" % (i, len(todo), it["key"], str(e)[:80]), flush=True)
        b.close()

    print("done. articles=%d css=%d img=%d errors=%d" %
          (len(man["articles"]), len(man["css"]), len(man["img"]), len(man["errors"])), flush=True)


if __name__ == "__main__":
    main()
