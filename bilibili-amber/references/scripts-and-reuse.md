# 包内脚本与阶段说明

无需其他技能或特定Agent品牌。优先使用`python scripts/run_snapshot.py`，它按`__file__`定位同目录脚本，不依赖系统安装位置。所有work/out参数均由接收方提供；运行时转为接收方本机的绝对路径，仅为保证跨平台传参正确，不包含打包者路径。

## 脚本清单

| 包内路径 | 作用 |
|---|---|
| `scripts/run_snapshot.py` | 统一入口、环境检查、阶段串联、恢复源页滚动、验收及打包 |
| `scripts/capture_page.py` | 核对已打开的视频URL/BVID，保存起始元数据；不创建或关闭用户页面 |
| `scripts/collect_all.py` | 主/子评论、protobuf弹幕和音视频下载的共享实现 |
| `scripts/collect_browser_comments.py` | 在正常浏览器页内fetch公开评论，不导出登录凭据 |
| `scripts/collect_media_danmaku.py` | 合并视频/音频，合并分段弹幕与XML |
| `scripts/export_native.py` | 原生评论模板、Shadow DOM和构造样式表导出 |
| `scripts/prepare_assets.py` | CSS/头像/表情/评论图片/字体等本地化 |
| `scripts/build_snapshot.py` | 根据本次已采集数据生成单文件及目录版 |
| `scripts/offline_runtime.js` | 本地播放、弹幕、评论展开/排序/分页与元数据查看 |
| `scripts/verify_snapshot.py` | 复制单文件到空目录后禁网实测，只关闭自己创建的测试页 |
| `scripts/package_snapshot.py` | 打分享ZIP、CRC校验、实际解压及网页哈希核对 |

`collect_all.py`等阶段模块会在加载时读取本次baseline/paths，这是阶段前置条件，不是额外的机器依赖。不要在没有采集上下文时随意import它们。统一入口会设置环境并按序执行。

## 参数与阶段上下文

统一入口的`--work`定位本次工作目录；`--out`定位本次交付目录；`--cdp`定位自己的浏览器。`BILI_FREEZE_WORK`、`BILI_FREEZE_CDP`由统一入口自动设置，用户不必手动设置。CLI工作目录可含空格或中文。

单独调试阶段脚本时，让AI先设置上述环境变量，且确认work内`paths.json`、`baseline.json`对应**当前视频**。路径来自本次捕获，不来自技能目录或历史任务。

## 仅重新构建已采集数据

```sh
python scripts/run_snapshot.py --rebuild-only --work ./work/run01 --cdp http://127.0.0.1:9222
```

需要本次work里的prepared/baseline，以及paths记录的output中的数据和素材；它们是使用者自己的输入，不包含在技能ZIP中。`--rebuild-only`不重新采集网络数据，但默认仍会用本机浏览器做输出的断网验收。不能把某个人的prepared文件直接套到另一视频。

## 单独验证已生成网页

```sh
python scripts/verify_snapshot.py --html ./output/run01/完整单文件快照.html --report ./output/run01/断网验收.json --scratch ./work/verify --cdp http://127.0.0.1:9222
```

验收页会创建在后台、记录归属、禁网加载，最后核对ID/URL/title并关闭。不会关闭用户原有页面或浏览器进程。

## 单独打分享包

```sh
python scripts/package_snapshot.py --html ./output/run01/完整单文件快照.html --zip ./output/run01_share.zip --scratch ./work/package
```

如已有明确通过验收的网页SHA256，再加`--expected-sha256`传入该值，可防止打错版本。输出ZIP若已存在则拒绝覆盖，改用新文件名。

## 验证口径

本包的功能验收不是逐像素证明。人工/AI仍要做源页与快照的同视口截图对照。不同视频的评论数、弹幕数、尺寸、时长均从本次数据取，不固定套用任何案例。

可移植打包测试使用已有的真实采集数据做搬家重建、断网播放及ZIP校验；未使用朋友的账户，也未声称重新采集了第二个BVID。公开平台实时变化或页面结构变化需重新核验。
