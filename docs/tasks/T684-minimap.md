# T684 · 当前地图小地图面板

状态：独立模块已实现、离线专项通过；待主 agent 接线与正常浏览器/实服验收。基线 `6a50e29`，工作树 `t684/lrmm-web`，分支 `codex/t684-minimap`。只写本任务的 JS/CSS/测试/记录与私有 var，不改公共 index/play-shell/world-player，不进行联网、实服或浏览器操作。

## 入口与范围依据

已读取 CURRENT、FEATURES、CONTRACTS、T001、feature-audit、现有 play-shell/world-player/navigation/build_world 以及解密原 help/h007/h012/h014/h017/h018。按最新双队列推进：此项交付新增小地图入口，原 Windows 及未证明行为保留欠项，不阻塞其它功能覆盖。

原 `data/script/h007.sct` SHA256 `62e059cb9ccbbf26ce30c7cccdaee454f2655abd2b8b7d8b5177da1317dea59e`：**M 是大地图**，展示全部地图并以箭头表示当前地图；**小地图通过右下方 [小地图] 按钮激活/取消**，显示自身位置的地图名和坐标。因此本项不绑定 M，不冒充世界地图，不添加小地图点击传送、寻路、移动或 NPC 服务语义。h012 的左键移动说明属于正常游戏画面，不能移植成小地图点击规则。帮助文字不等于 Windows 键盘分派实测。

地图使用已导出的 `MAP_WORLDS` 尺寸、ground 数组、当前已加载 ground atlas；不构建新资源。地块顺序沿现有 renderer `ground[x*(height/2)+y]`，源 atlas 每行16格、128×64。原1707 `0x44f205` 的地块投影为 `((tx+ty)*64,(ty-tx)*32-16)`，当前位置沿现有 `WorldNavigation.gridToWorld` 与 `sim.player`。展示的是服务器已确认移动驱动的显示位置（包含既有插值），不把点击目标、离线 spawn 或地图中心当成实际当前位置。单元测试的合成坐标不作为实服证据。

当前采用原地图地面缩略图、地图边界与主人标点；不加入未证的小地图 NPC/出口图例。原 minimap.an/worldmap.an 文件存在不证明其运行语义，本项不声称复刻原窗口像素、装饰、缩放行为或 Windows 时序。地面底图不表示通行性，动态阻挡仍属于既有导航模块。

## 主 agent 接线

加载 `web/minimap-ui.css`、`web/minimap-ui.js`（导航模块之后、world-player 之前）。新文件受 web/* 忽略，本提交强制纳入；主 agent 可补 .gitignore 例外。

右下入口使用正常按钮 `data-panel-target="minimap-panel" aria-controls="minimap-panel" aria-expanded="false"`，按钮文字“小地图”。面板与关闭按钮继续由 play-shell 管理，**不要加入 M 键映射**。所需 HTML：

```html
<section data-shell-panel hidden tabindex="-1" aria-label="小地图" id="minimap-panel" class="play-panel">
  <button type="button" class="panel-fold" data-panel-close="minimap-panel" aria-controls="minimap-panel">收起小地图</button>
  <h2>小地图</h2>
  <p id="minimap-map-name">当前地图</p>
  <p id="minimap-position">坐标：待同步</p>
  <p id="minimap-status" role="status"></p>
  <canvas id="minimap-canvas" width="480" height="280" role="img" aria-label="等待当前地图与位置" hidden></canvas>
  <p id="minimap-legend" hidden>● 自己</p>
</section>
```

实例：`window.minimapUI = new window.MinimapUI({document, navigation:window.WorldNavigation})`。

1. `hydrateLive` 的全部异步 valid 检查已通过、liveWorld 与 sim 新状态赋值后，调用 `window.minimapUI.sync(state, live.generation)`。sync 绑定 state.world 对象身份、map、epoch、generation；只接 ready 快照。调用时 LiveConnection 尚未置 ready=true 是正常的，随后 ready/正常 render 才绘制。
2. 在世界 `render()` 中调用：

```js
window.minimapUI?.paint({data,ground,liveMode,ready:live?.ready,
  epoch:live?.epoch,generation:live?.generation,world:liveWorld,player:sim?.player});
```

3. **所有非 online phase、切图开始、退出及 pagehide** 调用 `clear()`，即时擦除旧画布、名称、坐标与 aria-label。切图成功后必须新 sync 才能显示；失败不回退成仍在线的旧坐标。未就绪或 context 不匹配的 paint 同样隐藏图像、清旧文本。最终销毁可调用 `destroy()`，之后 paint/sync 不再生效。
4. 折叠/打开沿 play-shell 的焦点、aria-expanded 和关闭逻辑；模块不注册键盘或点击监听，不触发请求。render 连续驱动时重新打开显示最新位置；折叠时不构建地形。地形只保留当前 data/ground 的一份缩略缓存，位置不变时不重绘。

## 离线验证与证据

- `node tests/js/test_minimap_ui.js` 通过：原地块索引、矩形地图边界及坐标投影；已确认位置更新而非 command target；折叠/重开；epoch、generation、world 身份、map 和 ready 隔离；断线清除和新快照恢复；同坐标换纹理重画；缺失/非法资源；无网络、命令或键监听；destroy。
- `node tests/js/test_play_shell.js` 原基线通过；此结果不冒充主 agent 接线后的 shell 验证。
- `node --check web/minimap-ui.js`、`git diff --check` 通过。
- 私有 `var/t684/existing-maps-report.json` 与 `manifest.json`：只读主库现有八张057/003/017/023/059/111/112/130地图，逐张256×256、16384原地块索引，核真实 PNG 尺寸及所有绘制源范围，记录16个来源 SHA256；全部通过。使用模拟 canvas 调用，不是像素截图或浏览器验收。清理子树前由 root 归档这两个文件。
- 首次私有报告命令因子树 shell 写权限未创建目录，另有 stdin 顶层 window 词法变量导致 require 导航模块失败；重试使用任务授权的工作树写权限并改名后通过。这是诊断脚本问题，不改生产期望、不作为功能失败或成功证据。

## 验收欠项

主 agent 接线后确认正常右下按钮、关闭/焦点/移动更新；实际断线不留旧图旧坐标、新快照恢复、切图换底图。M 不应激活小地图；输入框、IME 和聊天保持既有快捷键隔离。原 Windows 外观、原小地图独有资源/显示尺度/更多图例、世界地图入口及键处理均未验证。H08只能记有限实现/部分支持，不能标完整验收。无经济操作，不跑全经济验证。

## root接线与有限验收（2026-12-08）
原提交2c11c239→72b0643，root完成index/world-player接线、右下入口、默认专项及忽略例外。工作树指纹见docs/evidence/t684-minimap-offline/browser-05.json，Chrome159.0.8154.58实际离线通过：正常按钮/关闭、移动事件沿现有插值更新、断线即时擦除、新快照恢复、111→057换图、pagehide清除、M不抢用、390px布局无溢出，零API/外网请求。root目视原111缩略地形与自身标点、地图名坐标。八张现有地图索引报告归档，私有manifest及原报告已复制var/milestone-archives/t684/delivery。
首01受sandbox本机绑定权限阻止；02旧fixture缺map_collision，03合成budget0无插值所以坐标断言失败，均为测试假设，报告保留。04通过同图重载，05补不同地图切换；未放宽生产校验。shell显式面板清单加新项并保持全部原交互断言，新增M不得打开小地图断言。相关minimap/shell/live_connection/owner_move_transport通过；无全经济复验。当前仅H08部分支持，实际在线移动/切图恢复结合下次必要实服流程核验，原Windows像素与更多图例仍欠。
