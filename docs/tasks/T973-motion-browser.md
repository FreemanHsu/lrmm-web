# T973 · 正常 Chrome 移动后 4/9/10 离线验收

T970 隔离树内有限验收，未改产品、未提交 Git。新增 `tests/browser/test_owner_motion_cast_offline.py` 与本文；产物位于 `var/t973-motion-browser-01`、`02`、`03`。

## 方法与边界

正常 `web/index.html`，真实 Chrome 159.0.8154.58 的新临时隔离 profile/context，随机 loopback 静态端口（拒绝 18800）。复用 `offline_page.GUARD`、`test_hair_avatar_offline.request_kind` 和既有 fireball 合成快照；当前工作树源码优先，缺失导出资产只从固定 `/Users/jun/Repos/lrmm-web/web` 只读 fallback。未复制配置、凭据或资产，未连接实服、账号、SQL，未重启网关。

正常 `worldPreview.command()` 与 `LiveConnection.move()` 生成移动请求；只在 post 传输边界捕获请求并模拟成功，保留 `beforePost` 正常门。模拟权威 `update`（75）与 `owner_motion_eligibility` 事件通过正常 `live.event()`；正常 simulation tick 到 `moveProgress() === 'reached'`，但 wire C/T 始终不等。没有替换 `ownerMotionEnvelope` callback、没有强制启用按钮、没有手动调用技能面板 paint 绕过生产集成。

刷新调用真实 `LiveConnection.refresh()`，仅将网络 openEvents 替换为计数，再注入新快照。新快照保留非静止 C/T 与当前资格，验证缺少当前本地移动计划时不能恢复授权。纯离线 UI 结果不证明真实移动、98 发送、MP 扣费、施法成功、效果持续、持久化或原版 Windows 表现。

## 检查结果

[run03 原始报告](../../var/t973-motion-browser-03/report.json)：**passed，27 项检查，8.451 秒**。每个技能 4、9、10 都验证：

- 普通 command + 模拟 75 完成本地 reached，wire C≠T；生产私有范围计算接受当前资格、碰撞与剩余几何。
- 普通点击预览为零技能 POST；取消为零技能 POST。
- 当前资格 command generation 改变即撤销预览。
- 当前资格 motion revision 改变即撤销预览，并禁止重新选择。
- 恢复当前 revision 后普通点击确认，只捕获该技能的一次 POST。
- 真实 refresh + 新快照不能恢复历史 local reached，零技能 POST。
- C 与当前静止怪物相距 9 格，而 T 就在怪物格，即使本地 reached 仍拒绝，零技能 POST。

206 次请求全部为 allowlist 静态 GET，其中 135 次缺失资产使用固定主库 web fallback；无 blocked 请求、无 forbidden fetch/XHR/WebSocket/EventSource/sendBeacon、无浏览器错误。源码开始/结束 hash 稳定，浏览器、Playwright、静态服务器均已关闭。报告逐一保留静态文件实际来源与 SHA256。

## 原始失败与修复

[run01 原始报告](../../var/t973-motion-browser-01/report.json)、[原始失败截图](../../var/t973-motion-browser-01/failure.png)：前两项通过，`monsterStunUI.gate()` 已为空，但按钮依然禁用，正常点击超时。根因是资格 SSE 到达时本地还在 moving，面板据此禁用；随后本地 reached 没有触发技能 UI paint。已报告 root，由 root 在 `reportMoveProgress()` 首次 terminal 时触发现有 actionPaints 联动，未由本任务修改产品。

[run02 原始报告](../../var/t973-motion-browser-02/report.json) 验证 root 修复后技能 4 的前七项全部通过；随后仅因测试误用不存在的 `#monster-stun-panel` 截图选择器超时。测试改为按钮最近的正常 section；没有产品绕过。run03 全部通过。原日志保留，不覆盖失败。

## 截图与复跑

run03 的每个技能各保留 `skill{4,9,10}-single-intent.png`、`skill{4,9,10}-refresh-denied.png`、`skill{4,9,10}-far-c-denied.png` 共九张；已查看技能10单次请求与技能4远C拒绝截图。

- [技能10 单次请求](../../var/t973-motion-browser-03/skill10-single-intent.png)
- [技能4 刷新拒绝](../../var/t973-motion-browser-03/skill4-refresh-denied.png)
- [技能4 远 C 拒绝](../../var/t973-motion-browser-03/skill4-far-c-denied.png)

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python tests/browser/test_owner_motion_cast_offline.py --output var/t973-motion-browser-FRESH
```

输出目录必须不存在；运行最多允许 700 个静态请求且网络许可窗口为 120 秒，单次 Playwright 操作超时 10 秒。需正常 Chrome/loopback sandbox 权限，仍只允许本地静态访问。工作树处于未提交集成状态，因此报告中的基线 commit 必须与已记录的实际源码 SHA256 一并解释。
