# Cyber Amber (赛博琥珀) — Universal Offline Web & Video Capsule Archiver

<!-- DIRECT_DOWNLOAD_START -->
## 📦 官方免 Git 直链下载（国内朋友可直接下载压缩包，带防篡改 SHA-256 校验）

- **Release 发布页**：https://github.com/diaomaonoble/cyber-amber/releases/tag/v1.0.0
- **压缩包直链（63 KB）**：https://github.com/diaomaonoble/cyber-amber/releases/download/v1.0.0/Cyber-Amber-v1.0.0.zip
- **校验文件直链**：https://github.com/diaomaonoble/cyber-amber/releases/download/v1.0.0/CHECKSUMS.sha256
- **整包 SHA-256**：`9C107E37087E99A154C8E3D83972ABD791C149BA9AA8023E75DF5DFF5DAE9343`

> **免折腾提示**：不需要会用 `git`！直接点上方压缩包直链下载（若网络访问 GitHub 较慢，可开代理或用常用下载器拉取），**落盘后先核对 SHA-256 严格等于 `9C107E37087E99A154C8E3D83972ABD791C149BA9AA8023E75DF5DFF5DAE9343`** 再解压；然后把整个解压目录交给你的本机 AI（Claude Code / Antigravity / Cursor / Codex / Hermes / Trae）并复制下方提示词即可全自动跑通！
<!-- DIRECT_DOWNLOAD_END -->


> **Before great content 404s forever — freeze any web page, video, danmaku stream, or comment tree into a permanent, offline-playable single-file HTML capsule.**  
> **在好内容 404 之前把它封进「赛博琥珀」：通用跨平台高保真离线定格协议（B站视频页 & 微信公众号已实战跑通；可扩展定格抖音及任意网页/视频平台），自带真断网自动化验收！**

## Platform Matrix (实战成熟度实话实说)

| Platform | Status | Module / Protocol | What Gets Frozen |
|---|---|---|---|
| **Bilibili (B站)** | ✅ **Battle-Tested in Production** | [`bilibili-amber/`](./bilibili-amber) | HD DASH video+audio mux + real-time danmaku timeline + main & nested sub-comments (`rpid` reconciled) + native Shadow DOM styles → single-file `完整单文件快照.html` |
| **WeChat Official Account (微信公众号)** | ✅ **Battle-Tested in Production** | [`wechat-mp-amber/`](./wechat-mp-amber) | Full article typography + localized high-res images + metadata → single-file offline HTML bundle + zero-external-link verifier |
| **Douyin (抖音) & Any Web/Video Platform** | 🔌 **Extensible Protocol (AI-Adaptable)** | Standard 4-Stage Amber Protocol (see below + `PROMPTS_FOR_AI.md`) | Same 4-stage pipeline (`CDP Capture → Asset/Media Localize → Single-File HTML Capsule → Network-Blocked Verification`) — hand the protocol + `PROMPTS_FOR_AI.md` to your AI to freeze Douyin videos/comments, Zhihu, Xiaohongshu, or any web page |

## The 4-Stage Cyber Amber Protocol (任何平台通用的 4 步定格法)

```text
Stage 1: Logged-in CDP Capture   → Read native DOM, metadata, comments & media from YOUR own browser (never bypasses walls)
Stage 2: Asset Localization      → Mux video/audio locally, inline images/CSS/fonts, strip personal account chrome
Stage 3: Single-File Capsule     → Bundle everything into one portable HTML file that opens directly via file://
Stage 4: Network-Blocked Verify  → Open capsule in a network-disabled browser; verify playback, comments & ZERO external hits
```

## Quick Start

### 1. Bilibili Cyber Amber (`bilibili-amber/` · 已实战)
```bash
cd bilibili-amber
python -m pip install -r requirements.txt
python scripts/run_snapshot.py --doctor --cdp http://127.0.0.1:9222
python scripts/run_snapshot.py --url "<B站视频完整URL>" --work ./work/run01 --out ./output/run01 --zip ./output/run01_share.zip
```

### 2. WeChat Official Account Cyber Amber (`wechat-mp-amber/` · 已实战)
```bash
cd wechat-mp-amber
python -m pip install -r requirements.txt
# Follow wechat-mp-amber/SKILL.md and wechat-mp-amber/快速上手.md
```

### 3. Douyin & Any Other Platform (通用扩展)
See **Scenario 3** in [PROMPTS_FOR_AI.md](./PROMPTS_FOR_AI.md) — give your AI the target URL (Douyin video/comment thread or any web article) and let it build + offline-verify a matching Cyber Amber capsule following the exact same 4-stage contract!

## Honest Boundaries & Privacy
- Only archives content legitimately viewable in your own browser; never bypasses paywalls, login walls, or deleted/hidden comments, and never sends likes/comments/follows.
- **Never share the temporary `work/` folder**; share only the verified final HTML or `*_share.zip` after review.

## ⭐ 支持与交流

如果这个工具帮你省下了时间，欢迎顺手点一下右上角的 **⭐ Star** 收藏防走丢，也让更多有需要的朋友看到！  
遇到问题或有改进想法，欢迎直接提 [Issue](https://github.com/diaomaonoble/cyber-amber/issues) 或 PR。

## License
MIT
