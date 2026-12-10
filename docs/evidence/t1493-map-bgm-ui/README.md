# T1493 固定057背景音乐 UI 候选

候选仅 var/t1493；未修改公共代码/缓存，没有浏览器、网络、游戏、SQL、VM、音频实际播放或 Windows 验收。10组纯 JS 测试通过，日志 js-02.log；实际原MP3解码和正常页交互留给 root。T1488/T1490 的循环语义未知不变。

## 接口与 DOM

`new window.MapBGMUI({document, assets:window.MAP_BGM_ASSETS, audioFactory, storage})`；提供 `sync(state,generation)`、`clear()`、`destroy()`。默认 factory 为 `()=>new Audio()`，测试注入受控 fake。storage 默认安全读取 localStorage，拒绝访问/写入不会阻断播放；显式 storage:null 可禁持久化。

root 建议结构：

```html
<label><input id="bgm-enabled" type="checkbox">背景音乐</label>
<label>音乐音量 <input id="bgm-volume" type="range" min="0" max="130" step="1" value="65"></label>
<button id="bgm-replay" type="button" disabled>重新播放</button>
<span id="bgm-status" role="status" aria-live="polite"></span>
```

脚本须在 DOM 已有后实例化。只监听自身 checkbox change、volume input/change、replay click；root 接正常state及live.generation、disconnect/mapchange/pagehide清理。`clear()`释放当前Audio、清场景但保留代次水位与用户偏好；root若之后确实重新提供有效当前state，可重新尝试。页面关闭后应停止sync，或销毁实例；`destroy()`另移除所有DOM监听且永不恢复。无需新增游戏/API请求或改技能音效入口。

仅接受当前online/ready/connected、state.map==world.map=='057'、真整数epoch/entry/generation、完整主人name/type/entity（0..8191）与同epoch/entry的owner_motion_eligibility。entry只在同epoch比较；新epoch可重置entry。不依赖位置/移动细节。同track同entry更新仅替换当前快照引用，不重开Audio。旧generation/epoch/entry不能清掉新当前播放；晚回调也会重核当前完整身份。

资源门严格固定profile、唯一057→101、唯一101路径 `map-bgm/101.mp3`、原SHA/1281779字节、原volume130/loop999，不接受任意URL/其它图。浏览器端这些是可信构建manifest字段检查，不宣称重新hash下载音轨。src固定为相对document基址，root按正常页面路径提供资源。

## 首轮、失败与异步边界

初始无偏好时关闭/音量65。`lrmm.bgm.enabled`只接受字符串`true`开启，保存`true`/`false`；`lrmm.bgm.volume`接受0..130整数字符串。音量除130映射Audio.volume 0..1是明确网页适配，不称原Miles响度等价。完全不读写lrmm.sound等技能音效设置。

用户开启触发play；保存enabled可在新有效场景同步时尝试一次。先显示加载中，仅真实playing事件（且未paused/ended）或play成功且Audio真实paused=false/ended=false才显示正在播放；单独resolve且仍paused不冒充播放成功。NotAllowedError提示点击重新播放，其他失败使用固定中文提示，不显示异常正文。失败/拒绝/结束之后同entry反复sync不重试。

Audio.loop始终false。本轮ended释放Audio并显示“本轮音乐已结束，可重新播放”；用户重播新建Audio从头播放。原连续重复仍未完成，既不猜999/1000次，也不接无限loop。按钮只在ended/blocked/error/paused且当前有效/开启时可操作。

旧event绑定旧Audio对象；重播或entry变化后不会更改当前显示。旧play晚resolve会再次pause/清src/load旧对象，不能恢复旧音轨；旧reject不覆盖新状态。关闭/离线/未知地图/clear/destroy先解绑事件并清record，再pause、remove src、load释放。多文件缓存/原曲构建/实际浏览器媒体策略由root另验。

## 验证与交付

`node --test var/t1493/candidate/tests/js/test_map_bgm_ui.js`：10组受控DOM/Promise/Audio测试，覆盖默认关闭/同entry单次、autoplay拒绝及手动重试、晚resolve/reject/旧ended/error、新epoch entry重置、音量独立/拒非法值、未知/离线/身份错误清理、资源源限制、error零自动重试、destroy监听回收、非法当前state不降低水位、mutation后晚play不播放。测试不模拟网络，不用真实音频，因此不声称实际媒体解码、无缝、Windows听感或实服自动播放通过。

首轮9组js-01全部通过；保存ui-draft01/test-draft01后作窄自审收紧（重复enable通知不重开、非法当前entry不降低水位、晚回调前失效上下文即时清理），增加第10组后js-02全部通过。本批没有失败断言，不制造失败日志。

`candidate.patch`只添加web/map-bgm-ui.js和tests/js/test_map_bgm_ui.js，不含公共接线。文件指纹在sha256.json；root负责index/world-player/build静态接线、正常Chrome及最终验收。
