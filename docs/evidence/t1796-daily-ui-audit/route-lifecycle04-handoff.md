# 导航页面生命周期修复：离线交付

基线 `dc76bb03ede68194e3214c81d0f00056d941a339`；输入审查为 `route-timeout-review03.md`。此次不判断 route-timeout03 现场根因已查明，仅修复代码允许的“渲染暂停而导航时限继续消耗”问题及误导性的追赶文案。

## 行为

- 共享 walker 绑定当前取消记录，日常出口与原传送点／海岸入口都使用它。页面隐藏立即标记取消并更新对应状态；下一次循环、到达判断和发前验证都会拒绝未来动作。
- 新增独立的已完成渲染心跳，间隔超过 **1000 ms** 时取消当前计划。timer 先恢复时检查旧心跳；rAF 先恢复时在记录新心跳前保留取消。1000 ms 是本地可观测性的保守产品门槛，不是实服 RTT 标定或新的网络期限。
- 隐藏页不能开始；重新可见后至少完成一个正常渲染帧，再由用户明确重新规划／开始。恢复页面不会自动续发。
- 取消不清 activePartyMove、pending、movingPost、movementUncertain、传输代次或模拟 route/segment；已发送段继续由原来的 HTTP/ACK、SSE 和动画路径处理。原单段 15000 ms、总时限及段数上限不变，没有新增 stop/resync/move 请求。
- 原传送点入口在 walker 返回后再次检查当前尝试、导航代和视图代，防止“到达后 await 续体执行前取消”仍发 NPC 对话。旧尝试的 catch 不覆盖新尝试状态；正常可见到达仍只打开一次原 NPC 对话。
- 文案明确“后续移动计划已取消；已发送的移动段仍由服务器完成”。网络展示分别标注 RTT 和“最近一次画面追赶事件”，不把旧 catchup lateMs 冒充当前网络延迟。

## 文件边界

生产仅 `web/world-player.js`。测试为 `tests/js/test_daily_walk.js`，以及经 root 追加授权的 `tests/js/test_party_navigation.js` 对应抽取夹具：补 document、生产心跳初始化和抽取起点，原断言不变。无 index、其他生产、缓存或原现场证据修改；`web/daily-route.js` 的并行变更属于 supply/root，未触碰。

通过原基线源码对比确认，原 simulation/animation loop 除 `render()` 后增加观察钩子外完全一致；navigation.js 与 live-connection.js 均未修改。不启动 HTTP、浏览器或实服，不刷新 root 的在线页面，不提交。

## 离线验证

`route-lifecycle04-regressions.log` 保留以下命令的原始 stdout/stderr 和退出码，全部 exit 0；对应机器可读记录为 `route-lifecycle04-regressions.json`：

```text
node --check web/world-player.js
node tests/js/test_daily_walk.js
node tests/js/test_party_navigation.js
node tests/js/test_movement_unknown.js
node tests/js/test_live_connection.js
node tests/js/test_daily_combat_safety.js
node tests/js/test_combat_approach.js
node tests/js/test_catchup.js
node tests/js/test_move_ui_notification.js
```

共享 walker 保留原 13 组检查，新增 11 组调度/UI 检查：hidden 发前零发送、已发段/HTTP reservation/unknown 身份不变、timer-first 与 rAF-first 长间断、已 ACK/到达亦不续发、规划期间间断在真正 command 验证边界零发、正常帧下原 15 秒超时、即时日常状态、旧任务不清新生命周期或覆盖状态、旧入口取消不发 NPC（含到达后的微任务窗口）、旧入口状态隔离、生产钩子与文案语义。最后补正常可见到达仍开一次原对话的正向断言后，仅重跑该修改测试，exit 0，原输出在 `route-lifecycle04-final-daily-walk.log`。

首次新增 UI 测试调试时，fixture 缺少 dailyFrame 所需的 nav，导致零发送断言失败；补足该纯夹具依赖后上述全部通过，没有放宽生产门或业务断言。

`git diff --check` 对本次三个源文件通过。所有输入/交付 SHA 见 `route-lifecycle04-manifest.json`。待 root 审查和部署；这些结果只证明合成调度与现有离线回归，不声称现场浏览器验收完成。
