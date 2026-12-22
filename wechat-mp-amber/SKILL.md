---
name: wechat-mp-amber
description: "Use when 把公众号文章做成可离线点击的赛博琥珀。"
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [wechat, mp, amber, archive, playwright, single-file]
    related_skills: [video-source-analysis]
---

# 微信公众号赛博琥珀

把公众号做成**一枚能双击打开、断网可读、长得跟原页一模一样、还能点来点去**的单文件 HTML。

## 何时用

- 用户说「把这篇公众号做成琥珀」「参考 B 站琥珀做一个」「以作者为中心，能点进主页和其他文章」。
- 思路与踩坑的更多背景见 `video-source-analysis` 的【微信公众号琥珀】节；本技能是可直接跑的脚本。

## 三条铁律

1. **琥珀＝界面定格，不是重排版。** 同一份 DOM、同一套腾讯样式表、图片内联，不自己搭模板。
2. **单文件。** 多文件版会出现「换设备/只拷一个 HTML 就断链」「微信内置浏览器禁 file:// 跳转」；全部页面塞进一个 HTML，用 hash 路由（`#/文章id`）切换。
3. **不编数字。** 阅读/点赞/在看要微信登录态，未登录页面不显示；留言关闭的文章本来就没有留言区。写进档案面板，不补不估。

## 一键流程

```bash
PY="~/AppData/Local/hermes/.venv/Scripts/python.exe"
SK="<profile>/skills/research/wechat-mp-amber/scripts"

# 1) 采集（合集驱动；biz=链接里的 __biz，album_id=合集 id）
"$PY" "$SK/amber_capture.py" --biz Mzg5Njg5MjM2Ng== --album-id 4152183258614218759 \
      --work "./work/amber01" [--limit 5]

# 没有合集：给一个 urls.txt（一行一个 mp.weixin.qq.com/s 链接）
"$PY" "$SK/amber_capture.py" --urls urls.txt --work "./work/amber02"

# 2) 打包成单文件
"$PY" "$SK/amber_build.py" --work "./work/amber01" --out "./out/作者中心琥珀.html" \
      --album-title "救救孩子" --nick "滢来鲁迅" --gh gh_327f1128280a

# 3) 断网验收（必须跑，不跑不算完成）
"$PY" "$SK/amber_verify.py" --file "./out/作者中心琥珀.html"
```

采集可断点续跑：`manifest.json` 记已抓页面，中断后重跑同一条命令补齐。86 篇约 20–25 分钟。

## 脚本干了什么

- `amber_capture.py`：打开**合集页**（`mp/appmsgalbum?action=getalbum`）滚动加载全部条目 → 解析 `li.album__list-item[data-link]`、封面上在 `style` 的 `background-image` → 逐篇打开、滚动触发懒加载、`page.content()` 取运行时 DOM、用 `context.request.get` 取 CSS/图片（按内容哈希去重）→ 写 `pages_raw/`、`assets/`、`manifest.json`。
- `amber_build.py`：删全部脚本（静态化）、CSS/图片换 token、`@media (prefers-color-scheme:dark)` 全删（强制浅色）、内联 `<style>` 外置去重、合集条目/公众号名/头像/文末「目录·上一篇·下一篇」接成 `data-page`、列表按发布时间**最新在上**并接上倒序/正序开关、87 页塞进一个 HTML 挂 hash 路由。
- `amber_verify.py`：断网（拦截 file:// 以外全部请求）打开，查网络请求=0、首条是否最新、深链、文末三处跳转、所有 `data-page` 是否悬空、页面高度。

## 必知的坑（都踩过）

- **headless 崩溃**：`p.chromium.launch(headless=True)` 默认的 headless shell 打开 mp 文章会 `Page crashed`；必须 `channel="msedge"`。
- **关 JS 只剩 33 个字符**：微信靠 JS 放正文，采集必须启用 JS。
- **图片会把整页 HTML 当图存**：`document.images` 里 `src` 为空的 img 会解析成**页面自身 URL**，去 fetch 就是 3.4MB HTML；取资源要过滤 contentType 与自引用。
- **封面是背景图**：合集封面写在 `style` 的 `background-image`，不单独抓就是整列灰块（像素差异 3.1% 的来源）。
- **每页内联 `<style>` 近 950KB 且大量重复**：不外置去重，86 页 ≈ 85MB。
- **包 `<a>` 会破坏排版**：给头像/公众号名套 `<a>` 曾把 32px 头像撑成 272px、元信息行多出一行（页面高 +30px）。正确做法是给原元素加 `data-page`，不动 DOM 结构。
- **文末「上一篇/下一篇」没有 href**：原页靠 JS 取合集数据，静态页必须按 `#publish_time` 排序自己补；「合集目录」补成回作者主页。
- **合集列表里的日期只有 25 条**：时间排序要取每篇页内 `#publish_time`，并做零填充（否则 `2025年9月5日` 与 `2025年09月05日` 混排）。
- **深色系统整页变黑**：删 dark-mode 媒体查询并加 `<meta name="color-scheme" content="light">`，用 `color_scheme="dark"` 上下文截图验亮度。
- **作者主页 ≠ 公众号主页**：`mp/profile_ext` 在浏览器只回「请在微信客户端打开链接」，用**合集页**当作者主页枢纽，并在档案面板写明这是替代品。

## 验收线（达不到就别交付）

- 断网打开网络请求 = 0；
- 所有 `data-page` 无悬空；
- 合集首条是最新一篇；倒序/正序点了真重排；
- 任取一篇：页面高度与在线一致、底部区域像素差异 < 1%；
- 文末「目录」回作者主页、「上一篇/下一篇」进对应本地文章。
