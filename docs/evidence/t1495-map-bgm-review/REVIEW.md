# T1495 · 固定057背景音乐 UI 有限独审

候选本体未发现阻断：当前记录对象身份、当前generation/epoch/entry与主人身份共同隔离，旧promise与旧媒体回调不会覆盖新一轮；原曲仅首轮，结束/blocked/error/paused均可显式重播，同一有效context重复sync不自动重试。当前公共pagehide集成有一处需要收紧，已直接报告root。

## 确定接线前件：页面退出不能只clear

审查候选 `map-bgm-ui.js:98` 的 clear 是可复用清理，保留 enabled，未来相同有效context的sync会按84–96重新开流。独立合成probe确认 `sync→enable→clear→同代sync` 创建第二Audio。这是方法语义，不是候选声称的终止方法；`destroy():111–114` 才冻结所有后续sync、按钮和迟到promise。

审查期间root接线后的 `web/world-player.js:33` pagehide包含 `mapBGMUI.clear()`。若已排队的SSE/异步hydrate在pagehide之后继续进入sync，单独clear无法保证退出后不启动。建议仅pagehide调用destroy，或显式pagehidden门拒绝所有后续sync。普通disconnect/phase变化使用可复用clear合理；候选不是网络SSE序列权威，同代晚状态的先后仍由现LiveConnection/公共hydrate代次门负责。若需BFCache回到原页继续可用，root应在pageshow明确重建实例，而非取消destroy标记。

`probe01.json`同时证明destroy后同代sync、旧play resolve和保存的旧playing回调均不能复活；没有实际浏览器事件/音频输出验证。不能把本纯复现当用户已发生播放故障。

## 核实的有限行为

- 47–79：record identity + 当前context live校验；release先置record=null再detach/pause/remove src/load，清理过程事件不污染新记录。旧resolve额外dispose旧Audio，旧reject不覆盖新mode。每次重播新Audio，旧ended/error不会终止新一轮。
- 84–96：较旧generation/epoch/同epoch较旧entry忽略；同context新snapshot只刷新显示，不重新play。context被外部改成无效后，晚promise会清理。主页面须传真实连接generation和已同步权威state，不能把静态057预览当online。
- 27–42、61–82、98–109：首轮ended释放音轨并显式按钮，blocked/error不会在重复sync中自动重试。播放失败不输出原exception文本；同步throw与异步NotAllowedError都可由用户重播。pause也有显式重播入口。audio.loop固定false，没有猜999为无限或自动次数。
- 19–23、34–46：初始无偏好默认关，已有用户enabled=true允许一次autoplay尝试且真实拒绝可见；音量真整数0..130映射0..1，仅lrmm.bgm.enabled/volume，不碰游戏音效键。storage不可用时仍可操作；感知响度和原Windows等价不在证明内。
- 5–15、72：固定profile/057→101/原SHA和bytes/原参数；真正src为一个字面量相对路径map-bgm/101.mp3，不从外部assets取任意URL。静态未见fetch/XMLHttpRequest/WebSocket/sendBeacon或游戏请求。音轨媒体加载本身属于本地HTTP资源请求，不应称“零网络请求”；本合同是零游戏POST。
- destroy后监听全部移除；节点缺失属于公共HTML实例顺序前件，候选不自建备用DOM。root须在assets/UI脚本及4控件存在后实例化。

## 有限检查与来源

审查的原候选及测试逐字副本在reviewed/；候选JS SHA `54d6dae924a8dcb56d2cae35148508bbb52a04746c2d3a9f5074fefe7372a620`，测试SHA `46fded53f6cbc2f43c2d71abe49870a8182a6f4193059f331ba19efdca389a15`。

`tests01.log`：Node --no-sparkplug，原10个synthetic DOM/media测试首轮全部通过。`probe.js` / `probe01.json`：4个额外有限检查，包含上述clear/destroy边界、pause重播和固定src/no游戏API静态检查。没有失败被删改，也未扩大到其它技能或经济回归。source-sha256记录审查起点，不把root之后公共接线变动算候选源码漂移。

本交付只读候选/公共文件，全部输出限var/t1495。未改候选、公共源、共享缓存；无浏览器、音频解码/试听、实服、SQL或网络调用。真实MP3可解码、autoplay策略、实际pagehide/BFCache行为、原连续播放999语义、无缝与Windows听感仍归root正常浏览器及后续明确范围。T1491旧stun额外非stub路径由root修正并保留原失败，本轮没有重跑该构建组。
