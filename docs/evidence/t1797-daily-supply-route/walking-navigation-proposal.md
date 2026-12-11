# T1797 · 023—057日常步行导航最小页面方案

仅离线建议，基线`ae23e38a2f92dd3774b39321f275ae7ab64642e4`。root独占当前会话；本次只读代码/已有证据并写本目录，没有localhost、浏览器、游戏、SQL、进程或产品修改。root报告主人已22级、023约214,120仅用于理解需求，**不作为候选起点或请求前像**。

建议直接增加正常页面「日常路线」：目的地选「057 城镇补给」或「023 练级区」，显示「当前023，下一段006」，按钮「查看出口」「步行到本图出口」「停止导航」「重新规划」。**单次启动只走当前地图的一条有证边；新图同步后进入待确认，玩家点击下一段才继续。** 不增加认证/游戏driver，不给跨图自动连续发送许可，也不复用NPC旅行来伪装步行。

**优先实现取舍（root追问后的明确结论）**：直接从`world-player.js:517 travelToTeleporter`抽出唯一`walkBoundedDestination`通用runner，原teleporter/coast与新增日常出口全部调用它。下文新模块只负责固定边、纯规划和页面状态，**不得再实现第二个自动步行loop**。这是最快且最少重复的正常产品路径。

建议该闭包函数的最小输入为`{fromMap, chooseNext(frame), validatePlan(plan, frame), reached(frame), maxSegments, timeoutMs, onTransition}`；所有调用仍共用travelGeneration取消、原command、原activePartyMove和moveProgress。旧travel传原固定goal及旧预算，原NPC对话留在其包装函数完成后调用；日常出口传当前门选择器、64段/600秒上限、切图立即结束回调，绝不自动NPC/下一图。`chooseNext`每段fresh运行，不将214,120等历史位置封入配置。纯门mask候选可从既有PLAN提炼，但完整driver和原执行器不入产品依赖。

## 已有公共能力与当前缺口

|现有源|已读事实|本次应复用|
|---|---|---|
|`web/world-player.js:786–825`|左键按住拖动超过6px只改变camera并关闭followCamera；未拖动点击才`commandSelected(worldToGrid(...))`；`#center`恢复跟随。pointerdown递增travelGeneration，已会取消旧自动步行|出口「查看」只定位镜头/画标记，不提交移动；人工地图点击/拖动取消自动导航；保留回中按钮|
|`web/world-map-ui.js`|原800×600世界地图只显示当前地图区域；无旅行/移动请求，标记不是角色坐标|不要把大地图原坐标误用为地图出口或角色目标；M继续纯展示|
|`web/minimap-ui.js`|当前图地形及已确认运动的主人标点，无点击寻路、无出口箭头|第一版无需重做小地图；新路线面板和主画布标记足够|
|`world-player.js:517 travelToTeleporter`|已有同图bounded循环、travelGeneration取消、15秒逐段等待、pending/reached检查；只绑定057/111旧旅行用途|复用其运行结构，但不要调用旧NPC对话末尾；023不满足旧控件地图门，所以禁用是预期|
|`planMove`/`command`/`trackPartyMove`/`moveProgress`|整队当前成员身份、路径缩短、移动发送、pending确认与reached/stalled/invalidated；command会检查现有技能/经济/死亡互斥|新路线仍经这一个正常发送入口，不直接调用`fetch('/api/move')`或复制LiveConnection|
|`web/navigation.js`|`Navigation.find`提供A*规划，`findNative`原版行走；`planPartyMove`检查整队各通道并产出安全下一段；`partyMoveProgress`只对原意图判reached|A*只能选路线候选，每个实际发送段必须重新通过native；不能用A*存在等价原版可走|
|`MapCollision.Store`+`applyMapCollision`|动态全量投影绑定map/epoch/entry_generation/revision/map_sha；nav.flags被替换，meta来自当前投影；范围明确不称全动态碰撞|绑定当前投影，而非缓存JSON或新建第二份权威地图；规划副本可临时屏蔽非目标出口|
|gateway `begin_transition` / 入图末尾|B0/B1进入transitioning、旧world清空、epoch更换；完整入图后在transition记录from/to/cell/epoch/completed_ms，snapshot→online|切图由服务端原消息决定；不要在走到门格时自行switchMap/写新坐标|

`worldPreview`已公开`live/liveWorld/data/sim/nav/planMove/planSelectedMove/moveProgress/command`，但没有公开`activePartyMove`和取消travelGeneration方法。实现需在world-player闭包加很薄的runner桥；不要让新UI自行保存模拟世界或私有移动确认表。

## 候选文件归属与接口

全部由root顺序修改；本提案不占用任何生产文件。

1. **新增 `web/daily-route-ui.js`**：固定六边声明、纯当前边解析/候选规划、页面状态（idle/preview/walking/awaiting-map/stopped）与文字。导出便于离线JS测试；不导入driver、没有HTTP/认证/计时重连。读世界只来自注入frame。
2. **`web/world-player.js`（root独占接线）**：构造UI；注入当前frame、正常command桥、movement handle/progress、取消和镜头定位；在hydrateLive/phase/死亡/人工地图操作/碰撞变更处通知。复用travelGeneration或同一取消计数，不让旧teleporter runner与新runner同时运行。
3. **`web/index.html`**：现旅行区域增加小面板、上述四按钮、目的地select与aria-live状态；引入一个新JS。可用既有panel/controls样式，无需首轮新CSS。
4. **`tests/js/test_daily_route_ui.js`（候选）**：纯/合成正常接线和拒绝边界；现navigation、map-collision、party-navigation检查按影响复用。gateway与cache无改动需求。

建议注入接口（形状是提案，不声称已存在）：

```js
new DailyRouteUI({
  frame: () => ({live, world: liveWorld, data, nav, sim,
                collision: live.collision.current, travelGeneration}),
  preview: edge => planDailyExit(currentFrame(), edge), // 纯，零POST
  sendSegment: checked => commandDailySegment(checked),
  progress: handle => moveProgress(handle),
  cancel: () => cancelDailyWalk(),
  focus: cell => focusDailyExit(cell)
});
```

`sendSegment`在world-player闭包内复核checked.context，调用原`command`并返回该次`activePartyMove`，后续只观察这个handle。**不能拿“当前activePartyMove”替代原handle，否则人工新点击可能被误当旧导航完成。**

为避免preview与command重新计算的plan不同后仍发往未审门，建议给`command`加一个**内部可选、默认空**的`validatePlan(plan)`参数：在原plan生成后、trackPartyMove/live.move之前同步检查本段的出口mask/native路径和绑定；不通过直接返回invalidated。现所有普通调用不变。新路线应只通过此内部闭包guard，不能由HTTP/browser字段指定跳过检查。若root选择无签名改动，也必须在command内部提供等价的checked-plan桥；仅发送后比对已经来不及。

## 六条边、当前地图与碰撞绑定

固定链为`023—006—003—057`。目的地只允许023或057；根据**当次world.map**取链上下一邻接边，不持久化执行游标。任一不在链上地图禁用；不探索002/014/017/059，不自动打开NPC。

|from→to|source attr|source bbox x/y|destination layer与仅校验用arrival bbox|
|---|---:|---|---|
|023→006|104|19..26 / 170..177|101，224..229 / 181..193|
|006→003|103|48..63 / 220..226|102，70..77 / 33..36|
|003→057|103|19..21 / 179..187|101，173..177 / 81..89|
|057→003|101|179..181 / 83..86|103，22..26 / 178..186|
|003→006|102|69..78 / 27..30|103，50..62 / 215..219|
|006→023|101|230..234 / 182..193|104，28..35 / 168..177|

原依据：`docs/research/t924-next-playable-map.md`及`t924-map-frontier/source.json`、`t924-map006-config/root-review.json`四门；057/003见`tests/browser/test_map003_live.py:GATES`和`t560-root-verification.json`。真实有限样本T560、T927、T944 actual01分别覆盖057↔003、003↔006、006→023；023→006仍需root本轮实际核。static bbox不能当整块都可走，arrival bbox只用于确认新66，不能用于生成出生点。

每次frame/preview必须至少绑定：

- live.ready、liveMode、data.map===world.map===collision.projection.map===edge.from；projection.status active、epoch===live.epoch、entry_generation匹配当前owner motion上下文，map_sha256等于`MapCollision.resource(data)`。
- 持有world/nav/sim/flags对象、collision当前对象及revision、live.generation/epoch/entry_generation、owner身份与全部实际移动成员slot/generation的引用或严格快照；发前再次同核。未知/丢失都停止，不回退缓存flags。
- metadata从**当前collision.metadata**读`getUint16(2*(x*256+y),true)`；目标格须值恰等于source attr且在source bbox内，同时nav.walkable(channel0)；所有其他`attr>=100`格作为本次规划禁区。它是已有T944保守出口mask策略，不声称全部>=100必然同一种机制。
- 只在独立flags副本上加mask构造temporary Navigation；**不写live.collision/current flags/nav.flags、sim.cell、motion.cell/target**。正常native复核仍用原current nav，不把人工mask当服务端碰撞。

## 规划与运行的最小算法

直接将`tests/browser/test_map113_live.py:PLAN`中“门mask→出口候选→原planMove/native核”的**纯算法**迁入产品模块，保留原证；不导入或执行其认证/原包/浏览器driver。不要复制whole Flow或创建新parallel automation。

1. 要求整队idle：无live.pending/movingPost，全部当前actor无action/route/segment；无战斗/技能/经济未决，主人存活。日常跨图须包含主人；明确使用原`planMove`整队模式，不在用户仅选宠时悄悄当宠物目标触发过图。现成员状态变化沿原模型停止，可让玩家正常召回后重规划。
2. 从**当前sim.player.cell**向所有合法门格做mask A*，按路径长度选候选；每次最多本图有限数量门格/前8步，调用`planMove(goal,{route:'astar',maxSteps:8,maxNativeSteps:9})`。
3. 对plan每个actor从当前sim.cell和当前`live.motion.get(slot).cell`各跑原`nav.findNative`，身份generation匹配、local≤17点、reported≤49点、全部路径在allowed区域；约束直接复用既有PLAN。旧75的cell可能仍是上段起点，**不能把它写成sim终点**来让路线通过。
4. 若主候选全部失败，仅复用已有最多八邻点、剩余A*成本严格下降的fallback，再受同一native/gate检查。不移植两步假想detour到MVP；失败提示“暂无安全下一段，可重新规划/手动调整位置”，保留实际停止。
5. 一次点击「步行到本图出口」启动单图bounded runner：建议最多64段/600秒；每段最多15秒等原moveProgress(handle)，pending时不发下一段，reached后才按fresh frame重规划。到门边后只有服务器transition才能称离图；最多15秒等切图，无切图停止，不原地不断重发。
6. 同一图发生碰撞revision改变、成员替换、意外地图/会话变化、stalled/rejected、异常/unknown、无进展或预算耗尽，立即停止下一段；不自动resync/retry。碰撞改变导致原handle invalidated即停，不把新规划掩盖为旧确认；等当前正常运动结束后玩家重新规划。

预算是产品导航上限提案，不是原客户端/服务端规则；root可根据现shared planner收紧。初版可以提供「走下一段」手动模式作为兜底，但不必为赶时间绕过native/gate检查。

## 停止、重新规划、跨图与出口提示

- 「停止导航」只取消本runner后续发送，立即递增共享travelGeneration，清未发送预览/目标标记；提示“导航已停止，当前已发送的移动段仍由服务器完成”。**不要把`/api/stop`或本地route=[]当停走ACK**：现`battle-stop`实际是stopAttack，已有T039说明stop不保证新的静止75。玩家如需即时改变方向仍走原正常地图点击。
- 「重新规划」本身零POST：先取消旧计划，等待无在途移动，再重新读取当前frame和门格。预览成功需再次点步行；不自动续接先前未明请求。
- map_leave/phase!=online立即取消，不盲发下一图。hydrateLive得到新完整world/collision后仅显示下一邻边和“已到006，继续前往003”；需显式下一次点击。若transition来自本次有证门，核from/to/previous_epoch、完成epoch及新66真实cell在arrival bbox；不匹配标“到达地图与计划不同，请重新选择”，不会为了对齐而发补移动/回城。
- reload/BFCache只恢复现有LiveConnection GET/SSE，不恢复正在执行的导航。可保留目的地偏好，但不保留armed/running、旧路径或目标坐标。
- 画布中画选定门格/边界与「前往006」标签，颜色区分“已证出口区域”和“当前可走下一段”；不把整个bbox涂为保证可达。优先「查看出口」定位镜头，不加新全图拖动机制；现拖动已够用。只画路由选择结果，不画虚构传送点/NPC。
- 用户文字显示地图名称/下一站/当前状态即可；不要把epoch、83/75或profile术语塞入正常玩家流程。

## 最小验收清单

离线优先6组：六边及目的地解析/越界图拒绝；错误attr/全部阻挡/误穿其它门拒绝；epoch/map/entry/revision/member漂移拒绝；native失败但A*成功不得发送；点击停止/人工点击/phase变更后零后续发送；新图完整hydrate只变待确认、无自动POST。追加短正常DOM测试“选择→预览→单图步行→停止/重规划”与旧导航检查即可，不扩大地图/技能/经济矩阵。

root实际完成标准：玩家不执行控制台driver即可从当前023选择城镇补给，按钮分图走023→006→003→057；每次切图停并可继续，路途中可取消/重规划；正常商店补给后同入口反向回023。实际服务器位置/切图和完整资产保持由root原证记录，不以静态门框或本地reached代替。当前提案本身没有新增可用代码、实走或浏览器通过声明。
