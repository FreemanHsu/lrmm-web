# Route timeout 03：只读离线审查

基线：`dc76bb03ede68194e3214c81d0f00056d941a339`。2026-12-11，仅阅读代码、冻结快照、原始包和已有审计；未运行浏览器、HTTP、实服、测试或进程控制，未编辑生产或共享文件。

## 结论

**存在确定的客户端调度口径缺口，但尚不能把本次超时归因于后台标签。** 导航的 15 秒期限用真实经过时间检查，而“已到达”必须等画面模拟推进。模拟依赖 requestAnimationFrame，丢弃长帧间隔，页面可见性改变还会清空帧累计；导航并不相应停止。若渲染暂停或主线程长时间没有推进模拟，恢复时的定时检查可以先于模拟到达执行，从而在已经收到 75、pending 已清空时仍报“等待移动结果超时”。这是代码允许的调度顺序，非本次实服已经复现的原因证明。

**“迟到 12084 ms”不是当前请求的网络延迟。** 它是 `sim.catchupEvents.at(-1).lateMs`，即最近一次本地预测格段 deadline 相对服务器估计时钟的落后量；它可能属于更早的段。当前网络展示把最近 RTT 和最近表现追赶事件放在一起，缺少事件归属提示。

建议最小修复：页面隐藏或检测到明显渲染中断时，明确停止后续自动导航，保留已发送段和所有未决门；回到可见页面后由用户核对并重新规划。不提高 15 秒期限、不改动画算法、不重发、不自动继续。

## 已有证据能证明什么

- `route-timeout03/state.json`：epoch 1010、online/ready、pending=null；最新主人 motion revision=5，request_id=2244，C=[195,193]、T=[187,193]，RTT=50.24483299255371 ms，delay_ms=0，position_valid=true，position_requires_resync=false。这里只能证明服务器确认及网关状态，不能把 C 偷改为 T 或将 ACK 等同于画面已完成。
- 对应原始最后 75：`75c3c1bbc1808c2122`，received_ms=2408750614.942416。快照 bridge_ms=2408933323.493166，采样比该包晚 **182708.55075 ms**；不是超时瞬间的浏览器快照。
- map-entry clock 到最后 75 的网关时差 68873.68704 ms，服务器 tick 差 68909 ms，相差约 35.31 ms。该区间看不到约 12 秒的网关／服务器时钟偏差；浏览器 offset 本身未保存在此快照中。
- `docs/tasks/T1794-daily-loop.md:72` 记录第五段 15 秒超时、无自动重发，页面随后在 T=[187,193] 且显示段结束，以及网络文案曾出现“迟到12084ms”。这与“超时先发生、画面后完成”相容，但没有 visibility/rAF/SSE 队列时序证明。
- 既有 `route-performance03-audit.json` 中约 90 ms 的离线规划结果不足以解释 12 秒；它也不能排除现场不同负载、渲染、浏览器调度、事件积压或资产等待。

## 代码因果链

1. `web/world-player.js:518` 的共享 runner 在发出一段后立即设 `end=performance.now()+15000`，每 100 ms 检查一次。先检查上下文、guard 和 `moveProgress`，再检查期限。到达已经成立时不会报超时；因此要解释本例，需要知道**期限检查那个时刻**模拟是否仍未到达。
2. `world-player.js:718` 的 `moveProgress` 先要求 HTTP 成功、pending 清空及 projection revision 更新，最后调用 `N.partyMoveProgress`。`web/navigation.js:156` 要求所有成员 action/route/segment 清空且 cell 等于原目标。因此“75 RTT=50ms、pending=0”不保证 progress=reached。
3. `world-player.js:1072` 的 loop 只累计 `Math.min(time-last,200)`，每 25 ms 推进一次 sim；长间隔最多补 200 ms。`world-player.js:870` 的 visibilitychange 将 last=null、accumulator=0，恢复首帧也不推进之前经过的时间。可见性处理没有撤销 walker；其 performance.now 期限仍向前。
4. 假设已 ACK 并应用 update，但 rAF 未继续；到 >15 秒时，timer 回调先恢复，progress 仍 moving，runner 报超时。另一种允许的顺序是 update/SSE 应用本身延迟，timer 先运行，progress=pending。这两种都不需要第二次移动或网络断线。若恢复后模拟先完成，当前 runner 会正常判 reached；不能声称每次后台都会超时。
5. `world-player.js:286` 的 liveUpdate 直接 `sim.applyUpdate`，不按 received_ms 快进。applyUpdate 保留原动画规则和小范围坐标校正；正常移动仍靠后续 tick。只有 hydrate 分支等处另有按 bridge 时间推进的逻辑。
6. `web/navigation.js:245` 对每个本地格段预测 deadline，再计算 `serverClock-clockShift-deadline`；追赶事件记录的是这个值，且会更新共享 clockShift。`world-player.js:651` 每帧展示最近一项，没有 request_id 或“历史表现事件”标签，也不表示从 TCP 接收到 SSE apply 的时间。

## 时间换算和 SSE 队列

- 网关 bridge_ms/received_ms 均基于 monotonic 毫秒；`LiveConnection.get`（`web/live-connection.js:74`）用响应的 bridge_ms 减请求前后 `performance.now()` 中点得到 offset，`bridgeNow=performance.now()+offset`。`serverNow`（283）用 map-entry 或 metric anchor 外推服务器 tick，map-entry 不叠加 RTT/2。直接在同页 performance.now 上算的 15 秒期限不受 offset 直接影响，但追赶预算受 serverNow 影响。
- GET 中点法依赖往返及浏览器回调延迟，代码没有保留采样 RTT/不确定区间。长请求或回调迟执行可能扰动 offset；现证据没有该采样，不能称时钟换算是本次根因。gateway 与 server tick 的约 35 ms 一致性不能证明浏览器 offset 也准确。
- `LiveConnection.enqueue`（147）串行执行；EventSource onopen 入队 GET /api/state、sync，再应用缓冲事件。sync 会 await hydrate；hydrate 可 await 地图图片及 avatar。后续 onmessage 亦串行排队，且 onUpdate/onEvent 的 UI 工作同步执行。积压或长任务在机制上可能延后应用。
- phase/sync 会改变 ready，正常情况下导航会以连接变化结束；不能只凭存在 await hydrate 就认定它造成本例 15 秒超时。普通稳定会话的同步 UI/渲染长任务也缺少现场耗时证据。
- `received[]` 保存 update 的 `applied_bridge_ms`，但 onmessage 实际进入浏览器及队列开始的时间没有记录；applied_bridge_ms 又在同步 onUpdate 之后写入。即使取到差值，它混合传输、队列与回调成本，并依赖 offset，不能独自区分 SSE 传输和主线程堵塞。冻结 state/packets 不含这些浏览器字段。

## 可实施的最小补丁边界

仅需要在 root 所有的 `world-player.js` 共享 runner／生命周期及文案处实施；此次不改文件。

1. 为**当前共享 walker**保存一个轻量取消原因/生命周期记录（绑定当前 token，在 finally 只清自己的记录），覆盖日常出口和原 travelToTeleporter。visibilitychange(hidden) 立即标记“页面已隐藏，后续导航已停止；已发送段仍由服务器完成。返回后核对位置并重新规划”。新入口若 hidden，零发送拒绝。使用已有取消控制，不创建第二个驱动。
2. 增加独立于动画 `last` 的渲染心跳／间断标识。在 rAF 恢复时、覆盖旧心跳**之前**标记明显长间隔；walker 的 timer 检查也比较距最近已完成渲染的间隔，避免 timer 先于 rAF 恢复时漏检。间断门应在 progress/reached/新 command 之前检查，保证暂停后不会自动发下一段或自动 talk。阈值是本地可观测性预算，不是网络超时；可采用独立的保守值（例如 1 秒）并用调度测试明确行为，不能声称该值已由实服标定。不要把已有 200 ms 动画截断阈值直接作为新导航取消阈值。
3. 保持既有 15 秒和总时间/段数上限、运动动画、pending/movingPost、movementUncertain/sessionStorage 及接收更新流程。取消只终止未来动作，不发 stop/resync/move，不将未知改为成功，不清理传输锁。若沿用 travelGeneration，注意它会使 activePartyMove.current=false；不要因此清掉对应 transport pending 或 sim 既有段。
4. 显示取消原因应覆盖 daily-route-status 和旧 travel-status，并在各自 promise catch/finally 中保留，不被通用“已停止”或旧任务回调覆盖。恢复可见只让画面正常继续；必须重新由玩家点击规划/开始，且沿用现有未决门。后续新导航必须建立新的生命周期基准，不能继承旧间断；发送前仍须至少已恢复可观测渲染并复核当前状态。
5. 网络文案改为“请求→角色确认 RTT … · 待确认 … · **最近一次画面追赶事件：落后 … ms，预算 … / 基础 …**”。这只标注已有事件语义，不能暗示当前段 RTT 或当前 SSE 延迟。

## 应补证据和必要测试

先补轻量有界诊断，不为调查自动重试业务动作。记录 walker token/epoch/step/request、开始/期限/退出时的 performance.now、document.visibilityState、最近 rAF 时间和最大间隔、sim.time、owner cell/target/action/route/segment、moveProgress 及 pending/movingPost/uncertain；不存凭据。

SSE 可分别记录 handler entered、queue started、update applied 和 event id/type/epoch、received_ms/delivered_ms/bridge_ms；GET offset 记录采样起止和 RTT。将最近 catchup 事件的 sim.at/slot/deadline/clockShift 单独列为表现信息。需要同一时刻的上述值才能区分页面隐藏、主线程停顿、队列等待和时钟估计，不能由事后 state 单点倒推。

必要离线测试：①隐藏发生在发前零发送；②已发送后隐藏只取消未来段，保留 pending/unknown，晚 ACK 正常应用；③rAF 停顿 >阈值，timer 先恢复及 rAF 先恢复两个顺序均取消，零重发；④隐藏后到达也不自动发下一段/旧入口 talk；⑤新可见帧后用户重规划可用，旧 promise 不覆盖新状态；⑥短正常帧间隔不误取消，真无 ACK 仍有既有 15 秒保护；⑦新epoch/手动stop优先级及各自原因不混淆；⑧迟到标签明确是最近表现事件。现有 test_daily_walk 只用每次增加100ms的假timer和stub progress，未覆盖 rAF/visibility；party_navigation 亦没有独立的浏览器调度间断用例。

## 输入指纹

- world-player.js: `0d499baa28744af2cd13685da9d6d403b87efd7be2f86d969023226c5ef7b35e`
- live-connection.js: `e927c59985f8ed13b93fdfd424c56e54c6aad261336f176bf2a7be4e31897483`
- navigation.js: `b679eddc11368cb43249330d7ece41ebfe430de721e7657cb1781c0d42593030`
- route-timeout03/state.json: `0c18ee867f03b70c20da375e22d27946b9e93713fd11c4de225275e466b83777`
- route-timeout03/packets.ndjson: `830f7feec7fde7fca34961076b1d7bbb2149226df70ce9b34007406f5c574d95`
