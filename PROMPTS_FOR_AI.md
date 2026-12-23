# 给 AI 的精准接手提示词（PROMPTS_FOR_AI）

<!-- DIRECT_DOWNLOAD_START -->
## 📦 官方免 Git 直链下载（国内朋友可直接下载压缩包，带防篡改 SHA-256 校验）

- **Release 发布页**：https://github.com/diaomaonoble/cyber-amber/releases/tag/v1.0.0
- **压缩包直链（63 KB）**：https://github.com/diaomaonoble/cyber-amber/releases/download/v1.0.0/Cyber-Amber-v1.0.0.zip
- **校验文件直链**：https://github.com/diaomaonoble/cyber-amber/releases/download/v1.0.0/CHECKSUMS.sha256
- **整包 SHA-256**：`9C107E37087E99A154C8E3D83972ABD791C149BA9AA8023E75DF5DFF5DAE9343`

> **免折腾提示**：不需要会用 `git`！直接点上方压缩包直链下载（若网络访问 GitHub 较慢，可开代理或用常用下载器拉取），**落盘后先核对 SHA-256 严格等于 `9C107E37087E99A154C8E3D83972ABD791C149BA9AA8023E75DF5DFF5DAE9343`** 再解压；然后把整个解压目录交给你的本机 AI（Claude Code / Antigravity / Cursor / Codex / Hermes / Trae）并复制下方提示词即可全自动跑通！
<!-- DIRECT_DOWNLOAD_END -->


> 适用对象：Claude Code、Antigravity、Hermes、Cursor、Codex 等本机 AI Agent。

---

## 场景一：把一个 B站视频（含弹幕与全量评论区）做成永久离线「赛博琥珀」

```text
请帮我使用开源工具 Cyber Amber（赛博琥珀）把下面这个 B站视频定格成断网可播放的高保真离线 HTML：
- 仓库地址：https://github.com/diaomaonoble/cyber-amber
- 目标 B站视频链接：<填完整 B站 URL>

请严格按 `bilibili-amber/SKILL.md` 执行：
1. 克隆仓库并安装 `bilibili-amber/requirements.txt`，检查 `ffmpeg`/`ffprobe` 是否可用。
2. 检查我本机浏览器 CDP 调试端口（默认 `http://127.0.0.1:9222`）；如果未开启，请帮我用独立用户目录启动一个带调试端口的浏览器窗口，让我本人登录并打开该视频（严禁为了开端口杀掉我现有浏览器）。
3. 先跑 `python bilibili-amber/scripts/run_snapshot.py --doctor --cdp http://127.0.0.1:9222`。
4. 使用全新空目录运行全流程：`--work ./work/run01 --out ./output/run01 --zip ./output/run01_share.zip`。
5. 必须跑完断网验收（播放、进度条、弹幕、主/子评论、零外链请求），并截图对比原页与离线页的外观一致度；交付时只给我最终离线 HTML 和 `run01_share.zip` 路径，不要外发 `work/` 目录。
```

---

## 场景二：把一篇微信公众号文章定格成永久离线「赛博琥珀」

```text
请使用开源工具 Cyber Amber 的 `wechat-mp-amber` 模块，把这篇微信公众号文章定格为永久单文件离线 HTML：
- 仓库地址：https://github.com/diaomaonoble/cyber-amber
- 目标文章链接：<填公众号文章 URL>

请先阅读 `wechat-mp-amber/SKILL.md` 和 `wechat-mp-amber/快速上手.md`：
1. 安装 `wechat-mp-amber/requirements.txt` 依赖。
2. 抓取正文、排版与全部图片并本地化内嵌为单文件 HTML。
3. 运行 `wechat-mp-amber/scripts/amber_verify.py` 验证断网状态下图片完整、无外链依赖、排版无错乱后交付给我。
```

---

## 场景三：按赛博琥珀协议，扩展定格「抖音」或任意其他平台网页/视频

```text
请参考开源项目 Cyber Amber（https://github.com/diaomaonoble/cyber-amber）里已经实战跑通的 `bilibili-amber/` 和 `wechat-mp-amber/`，按照同样的四阶段「赛博琥珀协议」，帮我把下面这个页面（如抖音视频页/长评论帖/任意网页）定格成永久单文件离线 HTML：
- 目标链接：<填抖音或任意平台 URL>

【必须遵守的 4 阶段验收标准】
1. 采集阶段：复用我本人已登录的调试浏览器（CDP 只读采集，不绕过登录墙/付费墙，不点赞关注评论）。
2. 本地化阶段：把正文、评论/子评论、图片或音视频素材全部本地化内嵌，移除我个人账号右上角头像/隐私区域。
3. 构建阶段：输出单个自包含 `.html` 文件，并保持原始阅读/播放体验。
4. 真断网验收：在**完全禁用网络请求**的浏览器环境里打开产物，实测媒体可播放、图片不裂图、评论可翻阅、外链请求为 0，并截图对比原页外观后交付给我。
```

---

> ⭐ **跑通后觉得好用？** 欢迎顺手给仓库 [diaomaonoble/cyber-amber](https://github.com/diaomaonoble/cyber-amber) 点个右上角 **Star** 收藏防走丢，后续发新版也能第一时间找到！
