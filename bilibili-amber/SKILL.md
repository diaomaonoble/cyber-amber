---
name: bilibili-offline-snapshot
description: "Use when freezing Bilibili pages for offline playback."
version: 1.2.0
metadata:
  hermes:
    tags: [bilibili, offline, snapshot, comments, danmaku]
---

# B站视频页原貌离线快照

## When to Use

用户说“B站定格”“冻结这个B站视频页”“本地复刻视频/弹幕/评论/楼中楼”“给这个B站视频做可转发离线网页”时加载。本技能保存了可执行脚本；首次使用先读 `README.md` 和 `快速上手.md`，脚本细节见 `references/scripts-and-reuse.md`。统一入口为 `scripts/run_snapshot.py`；不要求接收方安装任何其他技能。默认交付独立HTML；用户要转发时再用 `scripts/package_snapshot.py`生成ZIP+打开说明，并实解压对比哈希。

## 范围与前置

用于已打开的B站视频页定格：视频、弹幕、全部可访问评论/楼中楼、时间和ID。不是视频转录分析，不扩展下载推荐视频。本包自带所需脚本，无需额外技能；浏览器控制使用Playwright连接接收方自己的CDP。异常优先查宿主经验库（若提供），否则先取证再修复。复用现有浏览器正常会话读取公开业务数据，不导出Cookie、账号面板、消息、历史；不越付费/权限墙。

保存真实路径、原URL/BVID/aid/cid、标题/作者/发布时间、采集窗口、播放时刻和视口。登记原target基线与自有target，修改原页模拟视口/滚动后恢复，只关闭核实归属的临时页。

## 采集与对账

1. 从核对过的原页读取`__INITIAL_STATE__.videoData`、`__playinfo__`、video时间、原生DOM。记录多视口全貌和评论截图、关键rect。
2. DASH下载独立video/audio后ffmpeg `-c copy -movflags +faststart`合并。ffprobe核轨道/尺寸/时长，最终ffmpeg全段解码至null。
3. 评论oid=aid。`x/v2/reply/main?type=1&oid={aid}&mode=2&next={cursor}&ps=20`按cursor.next至is_end，再mode=3保留热榜。逐页保存原响应和all_count，只按rpid去重，不按正文。
4. 每个rcount>0的根，用`x/v2/reply/reply?type=1&oid={aid}&root={rpid}&ps=20&pn=N`采全子回复，逐楼与接口count对账；预览不等于全部。
5. 匿名-352时停止匿名重试；确认用户正常页面可读后，在该页`fetch(url,{credentials:'include'})`获取公开数据，不保存会话值。
6. 主/子/总数分列，记录变化的all_count及采集窗口。不能补造已删/隐藏内容，也不能把数分钟采集说成单一瞬间原子快照。
7. 弹幕oid=cid。分段protobuf `x/v2/dm/web/seg.so?type=1&oid={cid}&segment_index=N`与旧XML `x/v1/dm/list.so?oid={cid}`、`comment.bilibili.com/{cid}.xml`交叉取并集，先看实际内容类型。按字符串ID合并，保留progress毫秒/mode/fontsize/color/ctime/pool/midHash/id/正文及原响应；大整数勿转JS Number。

## 原生外观

- B站Lit评论有多级Shadow DOM和adoptedStyleSheets，普通outerHTML/MHTML会缺内容。递归序列化DOM、shadowRoot、cssRules，为样式表分配ID。保存每条原生thread/main/reply渲染模板，按rpid绑定。
- Lit renderRoot/renderOptions.host有循环引用，只导出真正data/__data业务字段。预览子评论另存原replies的ID顺序，不能靠正文猜ID。
- 恢复时先将模板adopt到当前document，或使用div.innerHTML，再attachShadow及赋主document构造的CSSStyleSheet；template.content的inert document会造成跨文档NotAllowedError。
- 内联CSS，递归本地化图片、头像、表情、评论图片、装饰、封面、字体、Shadow CSS。url()先解HTML实体并清引号；已有素材/video.mp4不能再urljoin成站点URL。恢复被解析器小写化的SVG viewBox等属性。
- 去源站JS、事件、外部iframe、统计/预连接和私有账号区，保留公开评论作者和ID。保留源链接但本地点击禁止外跳。
- 原Vue会动态注入左右栏宽、播放器高和margin；须测多个视口并在本地计算，不能固定抓取时窄窗口的668px。

## 离线交互

- 原生控件接本地video：播放/暂停/进度拖动/静音音量/倍速/全屏。外层control-wrap可见但control-top可能仍visibility:hidden、opacity0，用elementFromPoint和computedStyle定位，hover时恢复子区域，再真鼠标点击验证seek。
- 弹幕按真实progress重放、列表保ID和日期、双击跳转。除rAF外监听seeked/timeupdate，防后台页停帧。排轨是本地重建，不声称与原播放器逐像素相同。
- 后台CSS高度transition可能停在0，展开面板可禁用该过渡；检查祖先display:none及真实rect。后台requestFullscreen可能Document not active，捕获拒绝回退网页全屏，不为测试抢用户焦点；报告实际验证的是哪一种。
- 根评论按需加载全部、热/时间排序；子评论展开分页收起，跨Shadow DOM用composedPath。点击时间/更多显示精确中国时区日期、Unix时间戳、rpid/mid/root/parent、点赞属地和原始全文。
- 点赞/投币/关注/回复/发送弹幕保持只读，不伪造线上成功。推荐只保封面文字，不声称保存其他视频。

## 单文件与验收

用户要独立一份网页时，必须是真自包含HTML：图片字体data URI，原生模板/业务数据可gzip+base64内嵌，用DecompressionStream解包。大MP4分块base64作为非执行script，解码Uint8Array数组创建MP4 Blob URL；不依赖fetch file://、HTTP服务器、npm或CDP。可另留目录版入口+素材，但说明入口不能单独搬走。

使用CSP connect-src none，仅允许必要data/blob/file资源和内联脚本样式，不开unsafe-eval。Playwright wait_for_function受CSP eval限制时，改page.evaluate有界轮询，不削弱CSP。视频快照可超普通手机文档40MB建议，不为减体积删视频/拆散单页；说明桌面实测及首开内存成本，不保证手机。

把**最终HTML单独**复制到空目录，在自有target禁网后file://重开，监听HTTP(S)、console、pageerror。最终字节SHA256要与被测文件一致。

验收至少包括：视频真控件play/pause、进度条真点击、后段seek解码、静音倍速、全段媒体解码；当前弹幕时间窗口预期ID集合=实际DOM集合；开关/面板/双击seek；所有根及全部子页rpid集合/正文/时间ID；递归Shadow图片无损坏；外联0、JS异常0；同视口同播放/滚动截图对照。评论截图要实际看得到正文，不能只有底部标题。

原始URL在原生富文本中常显示视频标题，比较正文时须识别这种原生转换，不能误判丢字，但原始URL和全文仍须能查看。seek取消旧Blob range的ERR_ABORTED可以是正常取消，保留日志并结合video.error/实际解码判断，不抹去原记录。

保存采集审计、原始测试JSON、数据JSON/XML、资源与最终文件SHA256；中文说明写打开方式、单文件/目录版区别、窗口/数量、只读边界及动态效果差异。交付真实HTML附件，不能只给路径或以脚本exit0代替验收；复用原生样式不等于已证明100%逐像素一致。
