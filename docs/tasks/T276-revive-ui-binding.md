# T276 — 复活服务前端准备阶段离线调查

2026-12-07。分派基线 `34850b6`；仅写本记录与 `var/t276-work/`，未修改生产文件、当前 T266 harness、CURRENT/CONTRACTS，未运行 Git 或提交。读取了 CURRENT/CONTRACTS 复活约定、T266/T269/T272 和归档 `docs/evidence/t266-pet-revive-read-02/report.json`。没有访问18800、实际网关、游戏、账号、SQL、console、秘密、运行journal或公共缓存，没有登录或实服移动、服务操作，没有处理既有进程。

## 结论与实际02定位边界

找到并在正常生产页面中离线复现一个确定的生产缺陷：**移动 ACK 清除 `live.pending` 后不通知业务 UI 重画；列表可停留在 `disabled=true`，即使实时 `externalBusy()` 已为 false。** 当移动 pending 期间收到 entity 等正常事件，PetReviveUI.paint 会禁用下拉框；随后仅收到移动 ACK 时，这个 DOM 状态不再更新。原第624行的 world/epoch/resource 谓词可以全部成立，但第625行 Playwright `select_option` 因 disabled 超时。

这不是对实际02根因的确定追认。归档只保存 `before_open_public`/range、`failed_stage=walk`、TimeoutError，`safe_error` 把本地调用行覆盖为 `.venv/.../zones.py:58`。624 wait 与625 select 都可能超时，实际报告没有当刻 UI 字段；不能只凭保存顺序定位624。实际02仍只证明前端准备阶段失败、未 open/9B/9F、正常关闭和原奖励不变。

## 生产路径与候选修复

- `world-player.js:49–67` 的 hydrateLive 直接把同一个 state.world 赋给 liveWorld、gameplay 和 PetReviveUI；`liveEvent` 的 entity 更新也作用于共享对象。本轮正常 snapshot、延迟 NPC、三条 ACK、online phase、旧 epoch phase 合成检查没有发现 world 绑定差异。
- `live-connection.js:159–165` 的有效 update 分支先更新 motion/targets、调用 onUpdate，再删除 pending、保存 received；旧实现到此停止。`world-player.js:69–78` 的 liveUpdate 只处理模拟运动与状态文本，不重画服务控件。
- 最小候选 `var/t276-work/live-connection.patch` 仅在上述有效 update 分支最后加 `this.onEvent(e)`。既有 world-player.liveEvent 正常分派给 UI，在 pending 删除后读取最新共享锁并重画。没有新增请求、游戏包、选择、状态快照或重试；原 epoch/generation/revision/readiness 门禁不变。无效更新不会进入通知路径。
- 当前 StarterRewardUI 的 paint 包装已在 ready 事件间接重画复活 UI；最初怀疑 ready 缺 epoch 是解锁原因，被完整浏览器检查否定，最终候选不修改 ready。
- 此通知会令其他现有 UI 同时重画并使 InventoryTransferUI 正常推进其事件游标；没有复制 ACK 到业务资产状态。需要 root 集成时保留现有回归检查，不能把单行变化当作零回归风险。

## 离线验证

`var/t276-work/check_binding.py` 使用真实 Chrome `159.0.8154.58`、正常 index 和所有生产组件。页面请求在路由层全部由本地静态字节 `route.fulfill` 响应；无监听服务器、无实际HTTP发送。fetch/XHR/WebSocket/EventSource/sendBeacon 原始网络入口禁用，合成 transport 仅在内存响应；测试的 `/api/move` 记录明确 synthetic，没有实际API调用。只关闭自身新建浏览器。最初沙箱启动被终止，随后独立离线启动获自动审核通过；未操作其他进程。

最终两次真实浏览器运行：

```text
.venv/bin/python -B var/t276-work/check_binding.py
.venv/bin/python -B var/t276-work/check_binding.py --candidate
```

两者都按各自预期通过，分别写 `binding-results.json` / `binding-candidate-results.json`（各含实际加载静态字节SHA）：

|状态|原生产|单行候选|
|---|---|---|
|snapshot ready 后列表|enabled|enabled|
|合成move pending + entity事件|pending1 / disabled|pending1 / disabled|
|同代有效ACK后|pending0 / externalBusy=false / disabled|pending0 / externalBusy=false / enabled|
|原624 wait_for_function|通过|通过|
|正常625 select_option，300ms有限窗口|TimeoutError|通过|

两者三world引用均相同、NPC资源28有效；无 pageerror、无被漏出的网络请求、无 open/close/9F。先前纯 snapshot/延迟NPC用例复用了T232的seed/helper，它会显式paint，故不能发现 ACK 缺通知；新增回归直接调用真实 live.sync/move/event，不在关键 ACK 后手动paint。

另已代入候选运行现有 `tests/js/test_live_connection.js`，全部通过（sparse owner roster、旧代/旧revision、取消、重连、hydration race、legacy等）。新增 `var/t276-work/test_update_notification.js` 专门检查通知发生在pending删除后，旧epoch、错generation、旧revision及关闭连接均不通知。所有数据合成。

## 有限诊断候选

`var/t276-work/binding-diagnostic.patch` 仅供root审查集成，未修改当前harness：

1. 把624之前阶段设 `ui_bind_wait`、625之前设 `ui_select`，保留原严格等待谓词、原select、原open步骤。正常路线最多4条观察；任一失败只记录对应一次失败观察然后原样抛出，不重试选择/open。
2. 保存前后有限只读UI字段：三world是否存在与是否同一对象、live/bound/expected epoch、ready/stream、固定目标entity的规范数值、list.disabled/选项值/选中值、各busy来源布尔值。选项最多65条、key严格5:0..63，未知文字为null；不取标签、名称、状态文本、其它实体、截图或资产副本。辅助函数为 `ui-binding-observation.js`。
3. safe_error源码定位只接受仓库 `tests/` 或 `tools/` 下调用帧，排除 `.venv`，保留本地调用行，不输出异常正文。

已在实际离线页面运行诊断函数，健康、错epoch、目标缺失可分别区分；完整诊断patch已做Python语法编译检查。它不是批准再执行实服工具；如root后续获得授权，应使用新字段明确实际失败位置，不因本轮修复候选成功就直接断言实际02命中了同一缺陷。

## 交付文件与指纹

生产源未写，观察SHA256：live-connection.js `f7a56d16db0cd284895052eb0bb3a24c4416e1c37d509ff5864e474e976646aa`；world-player.js `9d297d196e117c43c2ffca8585b12157fa1e7e368042a5618b43457b500da19d`；pet-revive-ui.js `66d697c8d74e9299f3b00f021f1480461206096496a678f4bcfeb310a15966af`。

候选补丁：`live-connection.patch` SHA256 `a55972ef694f4d72756e834554d1328dfec965afbd0fb4db607377f327865eb1`；`binding-diagnostic.patch` SHA256 `f50e330b5bd9facee8dba79c728979d73e0314a3b2648421ca3020323a5d6ee0`。完整候选源码另存 `live-connection.candidate.js`，不代替主库文件。交付后停止写入，由root集成与决定进一步验证；未提供消费、复活、税率或实服UI验收结论。

root集成：有效update末尾通知及有限诊断已进入正式源码；回归脚本提升为tests/browser/test_move_ui_notification_offline.py与tests/js/test_move_ui_notification.js，不依赖var候选。root实际离线Chrome159复跑通过，53服务响应字节SHA均与磁盘相同，正常select_option通过，evidence/t276-root-browser-01.json。原基线/候选报告保留；实际02具体调用点仍不追认。
