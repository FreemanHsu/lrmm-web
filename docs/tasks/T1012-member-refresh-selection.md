# T1012 · 刷新后的成员选择撤销（离线调查）

2026-12-09，基线 `55234258`，独立分支 `codex/t1012-member-refresh-selection`。读取 CURRENT、CONTRACTS 当前 T987 补充、T987/T988 任务及选择/世界/连接公共源码；工作树及祖先无非空适用 AGENTS。只增加有限测试与本报告，没有产品修复。主 agent 是唯一现场执行者；本任务不访问实服、网络、账号、配置、共享缓存或现场 Chrome。

## 结论与原现象

root 报告技能25施放后截图中成员选择为 none，原推测是 live.ready 瞬时 false 使 sync 丢选择。该现场因果没有本任务的新时间线佐证，不能仅凭截图认定触发原因。离线使用真实公共 LiveConnection.refresh/openEvents/sync、从 world-player 逐字取出的 memberContext/commandSelected 与真实 MemberSelectionUI，已复现同 epoch、同 entry、同 slot/generation 恢复后为 none。

这符合 T988 已明示合同：“ready=false 强制 none……同 entry 恢复保持 none，显式选择仍可恢复”。当前 T987 亦规定失效后 none、不能 fallback72。原“恢复后应自动全选/恢复旧单选”的预期不属于当前合同；本次没有修前失败/修后通过的产品修复，不把调查通过改述为修复成功。

## 可证路径

1. 正常选中 slot1/generation11，epoch5/entry7；选择 snapshot 为 single。
2. 真实 refresh 调用 close，增加本地 stream generation，清 motion/ownerPets/collision、ready=false，再打开新的合成 EventSource；memberContext 精确返回 `{ready:false}`，选择变 none/actors空，按钮禁用，正常 commandSelected 返回 invalid-selection。
3. 合成 `/api/state` 重新给出相同 epoch/entry/身份。真实 sync 在调用 onState 之前将 ready=false，等待 onState 完成后才置 true。
4. 正常 hydrateLive 源码末尾主动 render，render 内调用 memberSelectionUI.sync。因此即使没有额外 RAF 或中间 snapshot，正常 hydration 本身就会观察到未就绪；这不是只能偶发碰上的帧间竞争。Node 通过合成 hydration 回调中的该同步点验证真实 sync 的时序；未声称整段真实 hydrateLive/页面在 Node 执行。
5. ready 恢复后，UI 保存的 `_entry` 仍为相同 epoch/entry，故不走新 entry 的默认 all；none 保留直到用户显式选择。新 epoch/entry 仍按现合同默认 all，这不是恢复旧 single 或旧业务意图。

owner-cleanse-ui 的 refreshOnce 在符合未决/部分结果条件时会调用公共 refresh；这提供技能25之后出现该路径的源码可能性，不能替代现场调用证据。

## 为什么不能仅改选择 UI 恢复

memberContext 将正常 refresh、EventSource.onerror、主人 HP0/status1、缺失/不一致 roster、碰撞代际不符等情况都压缩成同一个 `{ready:false}`。UI 无原因、未就绪期间身份、连接连续性或权威撤销 token。即使后来的 epoch/entry/slot/generation 相同，也不能证明期间没有死亡、状态失效或真正断线。

盲目保存 single/all 再恢复、ready 再次 true 时默认 all、或以短延迟/相同身份推断 refresh，都会绕过明示撤销合同。故不修改 member-selection-ui，不改 world-player/live-connection 或公共合同。测试覆盖主人死亡后同代复活、宠死亡后同代恢复、slot换代、roster缺失、真正 SSE 错误及新 entry，防止用恢复体验回退这些边界。

若另行批准产品改动，最小所需接口不是一个 UI 猜测标志：公共层须给明确的暂停原因及不可复用的连续性/撤销代次，在开始、期间错误/死亡/换代与恢复完成时更新，只有已验证同一连续性的普通读取暂停可保留本地选择偏好；期间 public snapshot 仍 none/不可发送，新 entry 不恢复旧意图。原因文案可作为后续独立体验改进，但当前仅 ready 布尔无法诚实写成“仅刷新”。本任务不扩接口。

## 有限验证与证据

- `node tests/js/test_member_refresh_selection.js`：14组，实际公共连接与选择代码；零网络/POST/登录/回退命令调用。原前后 snapshot 与 hydration 的 ready=false 保留于 `var/t1012/refresh-selection.log`。
- 既有 `test_member_selection_ui.js` 14组、`test_member_selection_attack.js` 7组、`test_selected_member_movement.js`、`test_live_connection.js` 均 exit0，分别保留日志。
- 正常页 `tests/browser/test_member_selection_offline.py` 新增实际 prototype.refresh（只替换 openEvents 阻断连接）、完整正常 sync/hydration、期间禁用、恢复 none、移动/普通攻击零业务请求、显式重新选择零请求检查。Python AST 通过；隔离树缺38个生成脚本，**正常页 Chrome 未运行**。详见 `browser-preflight.json`；未重建或复制共享缓存，缺资源不是产品回归。由 root 在已有完整缓存离线树执行正常用例后才可接受此层结果。
- 合成 DOM/碰撞/SSE/状态不冒充实际服务器、正常页浏览器或完整原版验收。没有新增整套驱动或扩大技能/编组。

代码 SHA-256、基线和四份生产源逐字相同证据见 `var/t1012/report.json`。只交付相关测试、任务记录及独占证据，提交后停止。

## Root审查修正

原新增浏览器用例在正常 hydration 后直接调用 gameplay.attack；但 gameplay.sync 已清除 selected，会先触发“请选择存活的怪物”，尚未到成员 none 守卫。修正为通过正常 `#monster-list` 下拉重新选择当前合成存活目标 `4:23`，显式核对 kind4/HP正/status非死亡且成员仍 none，再调用真实 attack；不捕获或吞掉缺少目标异常。最终同时核对成员选择提示、none、零请求和移动拒绝。此修正仅测试与记录；Python AST及既有选成员攻击7组复核通过，完整正常页浏览器仍因隔离资源缺失未运行，原未运行结论不变。
