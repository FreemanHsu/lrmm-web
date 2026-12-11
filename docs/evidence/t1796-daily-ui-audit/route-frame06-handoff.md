# 导航渲染门槛可用性调整

基线 `7203b954b4e744938814208cdfd92ca1bb82d16d`。仅修改 `web/world-player.js` 与 `tests/js/test_daily_walk.js`；无 HTTP、浏览器、实服、刷新、缓存或其他生产修改，无提交。

按 root 授权将 WALK_FRAME_LIMIT_MS 从 1000 调整为 **5000 ms**。这是一项可用性策略调整，不声称已证明此前中断由后台标签、工具或并行回归造成。页面隐藏仍立即取消未来段；原 15000 ms 移动结果期限、unknown/pending/HTTP 标记、动画规则与取消后的不续发行为均未改变。

可计算间隔时，取消文案附“距上次画面更新 N ms”（向上取整为整数）；尚无可用帧时不虚构间隔。只显示本地时间差，无标识、凭据或业务数据。

原规划间断测试改为读取真实阈值 +1，明确断言 5000 ms 配置及 5001 ms 拒发。保留 16000 ms timer-first/rAF-first 两种停止顺序及晚回调隔离，并断言实际间隔文案。新增两种顺序的正例：4999 ms 渲染间隔后第一段确认到达，才允许第二段；最终恰好两段，无重发。已有正常帧但无结果时在15100 ms触发原15秒保护的断言仍通过。

`route-frame06-regressions.log` 为以下检查的原始输出，`route-frame06-regressions.json` 记录退出码；全部 exit 0：

```text
node --check web/world-player.js
node tests/js/test_daily_walk.js
node tests/js/test_party_navigation.js
node tests/js/test_movement_unknown.js
node tests/js/test_catchup.js
```

daily_walk 保留原13组共享执行器检查，目前共14组生命周期/UI检查（包括原基线城内补给到达用例和本次新增两组）。git diff --check 对本次两个源文件通过。SHA 清单见 `route-frame06-manifest.json`。以上为离线合成验证，等待 root 正常静止时审查、前端指纹核对与刷新验收。
