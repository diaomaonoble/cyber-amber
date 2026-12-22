# -*- coding: utf-8 -*-
"""微信公众号琥珀 · 打包阶段：把采集到的 87 个页面 挤进一个 HTML（hash 路由）

用法：python amber_build.py --work ./work/amber01 --out ./out/x.html \
        [--album-title 救救孩子] [--nick 滢来鲁迅] [--gh gh_xxx]
"""
import argparse, base64, hashlib, json, mimetypes, os, re, urllib.parse
from bs4 import BeautifulSoup

url_re = re.compile(r"url\(\s*(['\"]?)([^'\")]+)\1\s*\)")


def strip_dark(css):
    out, i = [], 0
    pat = re.compile(r"@media[^{]*prefers-color-scheme\s*:\s*dark[^{]*\{", re.I)
    while True:
        m = pat.search(css, i)
        if not m:
            out.append(css[i:]); break
        out.append(css[i:m.start()])
        depth, j = 1, m.end()
        while depth and j < len(css):
            if css[j] == "{": depth += 1
            elif css[j] == "}": depth -= 1
            j += 1
        i = j
    return "".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--album-title", default="")
    ap.add_argument("--nick", default="")
    ap.add_argument("--gh", default="")
    args = ap.parse_args()

    WORK = args.work
    RAW = os.path.join(WORK, "pages_raw")
    man = json.load(open(os.path.join(WORK, "manifest.json"), encoding="utf-8"))
    IMG, path2id, CSS, css_file2id = {}, {}, {}, {}

    def img_token(asset):
        if not asset:
            return None
        if asset in path2id:
            return path2id[asset]
        p = os.path.join(WORK, asset)
        if not os.path.exists(p):
            return None
        body = open(p, "rb").read()
        tid = hashlib.sha1(body).hexdigest()[:12]
        IMG.setdefault(tid, "data:%s;base64,%s" % (mimetypes.guess_type(p)[0] or "image/jpeg",
                                                  base64.b64encode(body).decode()))
        path2id[asset] = tid
        return tid

    def css_token_file(asset):
        if not asset or asset in css_file2id:
            return css_file2id.get(asset)
        p = os.path.join(WORK, asset)
        if not os.path.exists(p):
            return None
        text = strip_dark(open(p, encoding="utf-8", errors="ignore").read())
        cid = "c" + hashlib.sha1(text.encode()).hexdigest()[:12]
        CSS[cid] = text
        css_file2id[asset] = cid
        return cid

    def css_token_text(text):
        text = strip_dark(text or "")
        if not text.strip():
            return None
        cid = "c" + hashlib.sha1(text.encode()).hexdigest()[:12]
        CSS[cid] = text
        return cid

    by_url = {}
    for k, rec in man["articles"].items():
        q = urllib.parse.parse_qs(urllib.parse.urlparse(rec["url"]).query)
        by_url[(q.get("mid", [""])[0], q.get("idx", ["1"])[0])] = k

    def norm(u):
        return re.sub(r"^https?://", "", (u or "").split("#")[0])

    def build_page(raw_html, page_url, rec_img, rec_css, prev_key=None, next_key=None):
        soup = BeautifulSoup(raw_html, "lxml")
        for t in soup.find_all(["script", "noscript"]):
            t.decompose()

        css_by_norm = {}
        for k2, v in (rec_css or {}).items():
            if v:
                css_by_norm[norm(k2)] = v
                css_by_norm[norm(urllib.parse.urljoin(page_url, k2))] = v
        css_ids = []
        for el in soup.find_all(["link", "style"]):
            if el.name == "style":
                cid = css_token_text(el.get_text() or "")
                if cid: css_ids.append(cid)
                el.decompose(); continue
            if "stylesheet" not in " ".join(el.get("rel") or []):
                el.decompose(); continue
            href = el.get("href", "")
            asset = css_by_norm.get(norm(urllib.parse.urljoin(page_url, href))) or css_by_norm.get(norm(href))
            cid = css_token_file(asset)
            if cid: css_ids.append(cid)
            el.decompose()

        for img in soup.find_all("img"):
            src = img.get("src") or img.get("data-src") or ""
            absu = urllib.parse.urljoin(page_url, src) if src else ""
            tid = img_token(rec_img.get(absu) or rec_img.get(src))
            for a in ("data-src", "data-original", "srcset", "data-srcset", "loading"):
                if img.has_attr(a): del img[a]
            img["src"] = ("@IMG:%s@" % tid) if tid else \
                "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"

        for tag in soup.find_all(style=True):
            def rep(m):
                ref = m.group(2).strip()
                if ref.startswith(("data:", "#")):
                    return m.group(0)
                absu = urllib.parse.urljoin(page_url, ref)
                tid = img_token(rec_img.get(absu) or rec_img.get(ref))
                return ("url(@IMG:%s@)" % tid) if tid else "none"
            tag["style"] = url_re.sub(rep, tag["style"])

        for a in soup.find_all("a", href=True):
            h = a["href"]
            if not h or h.startswith(("#", "javascript:", "mailto:")):
                continue
            absu = urllib.parse.urljoin(page_url, h)
            q = urllib.parse.parse_qs(urllib.parse.urlparse(absu).query)
            key = by_url.get((q.get("mid", [""])[0], q.get("idx", ["1"])[0]))
            if key:
                a["href"] = "#/" + key; a["data-page"] = key
            elif "profile_ext" in absu or "appmsgalbum" in absu:
                a["href"] = "#/index"; a["data-page"] = "index"

        for sel in ("#js_name", "#js_head", ".rich_media_meta_nickname", ".wx_follow_nickname",
                    ".nickNameSpan", ".wx_follow_avatar_pic", ".wx_follow_avatar", ".profile_nickname"):
            for el in soup.select(sel):
                if el.has_attr("data-page") or not el.parent or any(p.has_attr("data-page") for p in el.parents):
                    continue
                if el.name == "a":
                    el["href"] = "#/index"; el["data-page"] = "index"
                else:                      # 不包 <a>，否则会把 flex 排版拓坏
                    el["data-page"] = "index"
                    el["style"] = (el.get("style") or "") + ";cursor:pointer"

        for tag in soup.find_all(True):
            for an in list(tag.attrs):
                v = tag.attrs[an]
                if isinstance(v, str) and v.startswith(("http://", "https://", "//")):
                    if tag.name == "a" and an == "href":
                        continue
                    if an in ("style", "data-link"):
                        continue
                    tag.attrs[an] = "#"

        # 文末：合集目录 / 上一篇 / 下一篇（原页无 href，靠 JS 取数）
        for el in soup.select(".js_album_directory__name"):
            el["data-page"] = "index"
            el["style"] = (el.get("style") or "") + ";cursor:pointer"
        for sel, kk in ((".album_read_nav_prev", prev_key), (".album_read_nav_next", next_key)):
            for el in soup.select(sel):
                if kk and kk in man["articles"]:
                    el["data-page"] = kk
                    el["style"] = (el.get("style") or "") + ";cursor:pointer"
                else:
                    el["style"] = (el.get("style") or "") + ";cursor:default;opacity:.45"

        body = soup.body
        return {"css": css_ids, "html": body.decode_contents() if body else str(soup),
                "bodyClass": " ".join(body.get("class") or []) if body else ""}

    # ---- 时间顺序（上一篇/下一篇 + 列表排序）----
    def norm_date(s):
        m = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日(?:\s*(\d{1,2}):(\d{2}))?", s or "")
        if not m: return ""
        return "%s-%02d-%02d %02d:%02d" % (m.group(1), int(m.group(2)), int(m.group(3)),
                                          int(m.group(4) or 0), int(m.group(5) or 0))
    DATES = {}
    for key in man["articles"]:
        txt = open(os.path.join(RAW, key + ".html"), encoding="utf-8", errors="ignore").read()
        m = re.search(r'id="publish_time"[^>]*>\s*([^<]{4,60})', txt)
        DATES[key] = norm_date(m.group(1) if m else "")
    order = sorted([k for k in man["articles"] if DATES[k]], key=lambda k: DATES[k])
    order += [k for k in man["articles"] if not DATES[k]]

    PAGES = {}
    for key, rec in man["articles"].items():
        i = order.index(key) if key in order else -1
        raw = open(os.path.join(RAW, key + ".html"), encoding="utf-8", errors="ignore").read()
        p = build_page(raw, rec["url"], rec.get("img", {}), rec.get("css", {}),
                       order[i - 1] if i > 0 else None,
                       order[i + 1] if 0 <= i < len(order) - 1 else None)
        p["title"] = rec.get("title") or key
        PAGES[key] = p

    # ---- 作者主页（合集页）----
    hub_key = "index"
    if man.get("album") and os.path.exists(os.path.join(WORK, "album_dom.html")):
        raw = open(os.path.join(WORK, "album_dom.html"), encoding="utf-8", errors="ignore").read()
        idx = build_page(raw, man["album"].get("url", "https://mp.weixin.qq.com/"),
                         man["album"].get("img", {}), man["album"].get("css", {}))
        soup = BeautifulSoup(idx["html"], "lxml")
        for li in soup.select("li.album__list-item[data-link], li.album__item[data-link]"):
            u = (li.get("data-link") or "").replace("&amp;", "&")
            q = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
            key = by_url.get((q.get("mid", [""])[0], q.get("idx", ["1"])[0]))
            if li.has_attr("data-link"): del li["data-link"]
            li["data-amber-date"] = DATES.get(key, "")
            if key:
                li["data-page"] = key
                li["style"] = (li.get("style") or "") + ";cursor:pointer"
        ul = soup.select_one("ul.album__list")
        if ul:
            lis = [x for x in ul.find_all("li", recursive=False) if x.has_attr("data-amber-date")]
            lis.sort(key=lambda x: x.get("data-amber-date") or "", reverse=True)   # 最新在上
            for x in lis:
                ul.append(x.extract())
        sw = soup.select_one(".album-sort__wrp")
        if sw:
            sw["data-amber-sort"] = "desc"
            sw["style"] = (sw.get("style") or "") + ";cursor:pointer"
        idx["html"] = soup.decode_contents() if soup.find("body") is None else soup.body.decode_contents()
        idx["title"] = args.album_title or (man["album"].get("title") or "合集")
        PAGES[hub_key] = idx
    else:
        first = order[-1] if order else next(iter(man["articles"]))
        PAGES[hub_key] = dict(PAGES[first], title="（无合集页，直接展示首篇）")

    bundle = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               "templates", "bundle.html"),
                  encoding="utf-8").read()
    meta = {"nick": args.nick, "gh": args.gh, "album": args.album_title,
            "pages": len(PAGES), "articles": len(PAGES) - 1}
    data = json.dumps({"img": IMG, "css": CSS, "pages": PAGES, "meta": meta},
                      ensure_ascii=False, separators=(",", ":"))
    panel = ("<div style='font-size:14px;font-weight:700;color:#002FA7;margin-bottom:6px'>微信公众号琥珀·作者中心</div>"
             "<div style='color:#666'>%s ｜ %d 篇 ＋ 作者主页，全部内置，断网可读。</div>"
             "<div style='margin-top:8px'>列表点标题→文章；文章里点公众号名/头像→作者主页；文末「合集目录」「上一篇」「下一篇」均可点；"
             "左下「i 档案」开关本说明。</div>"
             "<div style='margin-top:8px;color:#8a8f98'>边界：留言关闭的文章本来无留言区；赞/在看/阅读数需微信登录态，不补数字；"
             "深色模式样式已移除；文末交互按钮样式在、离线不可点。</div>" % (meta["nick"] or "公众号", meta["articles"]))
    out = bundle.replace("__DATA__", data).replace("__PANEL__", panel)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    open(args.out, "w", encoding="utf-8").write(out)
    print("bundle: %s  %.2f MB  pages=%d css=%d img=%d" %
          (args.out, os.path.getsize(args.out) / 1048576.0, len(PAGES), len(CSS), len(IMG)))


if __name__ == "__main__":
    main()
