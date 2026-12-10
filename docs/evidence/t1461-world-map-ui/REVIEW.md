# T1461 大地图 UI 候选交付

只写 `var/t1461`，未修改公共实现、运行浏览器/服务、读凭据或执行游戏请求。候选已冻结供 root 接入，M 键、dialog showModal/close、背景 inert/focus、公共状态接线及最终浏览器验收由 root 完成。

## 接口与显示

`new window.WorldMapUI({document, assets})`，`sync(state, generation)`，`clear()`；另提供 `destroy()` 移除图片事件。DOM 见 `integration.html`。CSS 适配原生 dialog，不强制打开 closed/hidden 面板；800×600 图与百分比标记共用 4:3 容器，窄屏按比例缩放。

只接受 T1460 schema 1 / original1707-world-map-et009-v1 / 800×600 / x_nonzero pack，内嵌 PNG data URL，坐标 0..799 / 0..599。当前区域来自权威 state.map==world.map，不使用角色 cell/target。x=0 与未知地图分别显示明确说明；标记标为网页适配，不冒称缺失的原 frame1 箭头。

online、ready/connected、真实整数 epoch/entry、主人身份与 owner_motion_eligibility 同 entry 才显示。主人实体使用现 gateway/entry.py 与 owner session 的 13bit 0..8191 域；不以 motion confirmed/target/generation 推断地图。旧 generation/epoch 或同 epoch 更旧 entry 直接忽略；新 epoch 允许 entry 计数重置。当前代离线/未就绪清 marker/name。延迟图片 load 只重绘当时的有效 context，clear/destroy/身份对象替换不能恢复旧点。静态底图可保留，不保留离线身份或标记。

## 有限检查

`js-01.log` 原首轮 8/8 保存；根审指出实体域过窄后修为 8191 并删去不必要 motion.generation 门，`js-02.log` 最终 8/8。

命令：

```
WORLD_MAP_UI_SOURCE="$PWD/var/t1461/candidate/web/world-map-ui.js" WORLD_MAP_ASSETS="$PWD/var/t1460/build02/world-map-assets.js" node --test var/t1461/candidate/tests/js/test_world_map_ui.js
```

覆盖区域切换、旧快照不清新点、跨 epoch 计数重置、异步 load/clear/offline/destroy、未知/零坐标、完整身份门、pack 与解码尺寸、纯文本显示、无按键/网络/游戏动作，以及真实 frozen builder 的 212 行 pack。一般图片解码由可控 DOM 合成，未声称浏览器视觉通过。根接入后测试默认从公共 web 读取；真实 pack 组合用上述显式环境变量。

## 范围与来源

来源为 T1457 原图/地图索引审查、T1460 frozen build02 pack、现 minimap/play-shell/world-player 状态约定。没有追加传送、寻路、原版拖动或 ESC 语义。patch 只新增 UI JS/CSS 与窄 JS 测试；integration.html 为 root 接线建议，不代替公共实现。未发现待阻断候选问题；实际浏览器、键盘/focus/遮罩输入隔离、共享缓存发布均留给 root 集成验收。
