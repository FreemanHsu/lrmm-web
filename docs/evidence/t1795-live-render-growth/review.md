# live/SSE/UI 增长与重复绘制：有限离线审查

**确证的是重复调用与分配，尚未证明秒级卡顿的原因。** 一条普通实体事件，在只保留三个真实UI事件处理器的保守合成条件下，仍触发4轮×39面板＝156次原始paint；其中真实装备面板重复创建96个option、replaceChildren 8次。源码另有无背压的SSE缓冲/Promise队列，以及按操作ID保留、跨epoch不清空的技能retired集合。前者实际积压、后者真实规模、浏览器堆与DOM耗时均未测。

任务声明基线4307c9b7，实际读取文件SHA在 `pins.json`。只读web源码、gateway消息投影、已有postcombat06b冻结文件、T1797离线报告；未读取后续实时会话。只运行本目录一个纯合成探针 `fanout-probe.js`，没有浏览器、网络、登录、游戏操作或进程/RSS调查，未改公共代码、服务或缓存，未提交。**未知4.6GB Renderer没有归属证据，本报告不把它称作游戏RSS。** DOM读取2–8秒、帧间隔5–13秒、同标签刷新后0.3秒是任务给定观察，不是本探针测量。

## 1. 已复现的 paint 放大路径

`web/world-player.js:1080` 构造39个action UI，`:1105`保存原始paint绑定，`:1111–1116`将**每个**UI的paint替换为遍历全体actionPaints，再刷新quickbar、拖放和标题的包装器。`actionPainting`只阻止同一轮内部递归调用；一轮结束立即false，不能合并同一事件中后续串行paint。

普通 `entity` 经过 `LiveConnection.event` → `world-player.liveEvent`：

1. `world-player.js:347` 先upsertRemote；`:362`调用GameplayUI.event。
2. `gameplay-ui.js:87–165` 对已绑定world的普通entity没有相关早退，末尾paint，触发第一轮全39面板。
3. `world-player.js:464` 调用NpcUI.event；`npc-ui.js:76–84`普通entity也走末尾paint，触发另一轮。
4. 同一行调用EquipmentUI.event；`equipment-ui.js:124–130`在world/stream有效时无条件paint，再一轮。
5. 同一行最后 `window.gameplay?.paint()` 又一轮。

其余UI也收到同一事件，部分会paint；探针将它们event设为空，故上述为**明确条件下的下界**，不是完整生产计数。普通entity不需要背包、装备或技能发生变化。

`fanout-probe.js`直接从现有文件截取liveEvent与action包装器，加载真实GameplayUI/NpcUI/EquipmentUI的原型事件方法。面板paint以计数器替代，唯独EquipmentUI.paint使用真实函数；其DOM是普通对象，inspect/gate为无副作用桩。库存取冻结postcombat06b，所有输入都有SHA。没有构造游戏UI、EventSource、fetch或计时器，也没有执行发送路径。

| 合成输入 | 全39面板轮数 | 原paint调用数 | 装备option分配 | 装备replaceChildren |
|---|---:|---:|---:|---:|
| 1个entity | 4 | 156 | 96 | 8 |
| 100个entity | 400 | 15600 | 9600 | 800 |

结果在 `fanout-result.json`；首次运行通过，stderr为空。未测真实DOM布局/绘制、GPU、GC、总frame耗时，不能把156次调用直接换算为秒级停顿或内存泄漏。探针亦没有证明旧页面比新页面的每事件工作量更大。

## 2. 重建大对象/DOM的具体路径

- **每轮装备DOM重建已确认：** `equipment-ui.js:139–150`每次扫描背包/装备、创建option并两次replaceChildren，未比较选项列表是否变化。即使面板收起，方法没有hidden早退。旧节点被替换，不是append永久堆积；浏览器何时回收未测。
- **已有缓存也仍有重复计算：** `gameplay-ui.js:441–457`每轮Object.values筛选/排序全部怪物、构造描述数组、序列化inventory与六宠完整对象（包括origin120B等）。列表、背包和宠格的签名相等时避免replaceChildren，但签名构造、排序以及多处textContent/disabled赋值已经执行。`SkillPanel.paint`也先写HUD再比较skills签名，签名后才避免列表重建（`skill-ui.js:29–53`）。因此不能说所有面板每次都重建DOM，也不能说签名消除了全部成本。
- **每轮quickbar遍历：** `quickbar-integration.js:269–284`刷新来源并查询技能/背包节点、逐项设置draggable；`quickbar-ui.js:144–164`有来源签名和部分文本相等检查，但其它属性仍逐次设置。全量paint包装器每轮都会调用它。
- **每条远端实体更新重建模拟：** `world-player.js:317–332`的upsertRemote先逐字段JSON.stringify比较；非仅观察字段变化时新建 `N.Simulation`，有target且budget>0就调用plan，再按接收时间追赶（上限300000ms，循环步25ms，受route长度限制）。同一incarnation虽复用actor/player附着对象，仍先创建新的Simulation和路径。`navigation.js:174–190`展示新数组和默认native planner；**不能把该路径误称为每次运行A***。单次路径与追赶耗时未测。
- **高频输入路径有源码依据：** `gateway/standalone.py:726–729`收到78后对已知实体更新并emit entity。已有1031冻结包内2573条78是接收记录，不是浏览器SSE实际处理计数，更不是排队长度。它说明可测试这条路径，不能证明浏览器处理了同样数量/节奏。
- **没有发现每个SSE都深拷贝整个world：** live-connection只在sync/owner_pets等边界复制宠/运动数据；普通entity走对象替换、UI投影和上述paint。drag/preview时复制背包/宠物是选择上下文，不应归为每事件全world复制。

## 3. 生命周期与增长边界

| 项目 | 源码可证实内容 | 限制 |
|---|---|---|
| UI/监听器实例 | LiveConnection、GameplayUI、主要UI在world-player顶层只构造一次（477、915起、951等）；切图sync/clear复用。SkillPanel的document keydown仅构造时绑定。InventoryDrag/Pet pocket drag/MemberSelection等有destroy移除；Gameplay消费延迟pagehide安装还有实例内防重。 | 本路径未发现每切图重复new或反复addEventListener。部分页级匿名监听没有destroy，但页面生命周期固定；不能据此声称长会话监听器累加，也不是全项目堆泄漏排除。 |
| EventSource | live-connection.js:167新建，close():373附近关闭旧source、取消重试timer、更新generation并重置queue；回调检查generation/source身份。初始化失败关闭后重试，最多5次。 | 没有证明多个活跃流累加；浏览器实现和已挂起任务的回收未观测。 |
| SSE初始化buffer | openEvents的局部buffer在未initialized时每消息push，无数量/字节上限；onopen/onerror/失败清空，成功sync后顺序重放。 | 当状态/图片同步慢且消息持续进入时，可形成临时积压；当前冻结文件没有buffer长度，不能宣称已经发生。 |
| Promise事件队列 | enqueue():144以this.queue.then串行串接，每消息闭包持有value；未限制队列长度或对entity合并。snapshot/onState含await，可能阻塞后续消费。 | 同步paint慢或snapshot慢时可能积压；没有队列深度、延迟、heap证据，不能称永久泄漏。不能随意丢弃资产/事务事件。 |
| 技能retired | self-evasion-ui.js:37构造Set；85/100/119等把epoch:request_id加入。clear():45只清界面，sync新上下文清refreshed但不清retired。OwnerCleanse/Fireball/MonsterStun/Area等类有同模式。 | 是按历史操作数、跨epoch保留的代码路径，非每entity增长；刷新重建实例会清。它用于拒绝旧结果，不能随意截断活动epoch记录。现有快照不含前端Set，真实大小与内存占比未知。普通切图本身不保证增加新ID。 |
| 运动目标去重 | motionTargetsSeen每次snapshot重建，owner update加目标字符串；同snapshot内无条数阈值，但合法网格坐标空间有限，作用于避开不确定旧目标。 | 不跨正常snapshot无界累计，不宜为性能任意清空恢复保护。 |
| 攻击动画表 | Gameplay.attacks按source键set，实体移除通常不删此键；sync/死亡时clear、召回删自有宠键。 | 同地图可积累攻击来源ID，但键空间有限且map sync清，非每次攻击无限增长；hits上限30并在overlay剔除>1200ms。 |
| 日志/历史 | Gameplay log仅8行，hits30，LiveConnection metrics40、received200；NPC receipts256；chat读取尾128且replaceChildren；navigation events/catchupEvents限制200。 | 未发现战斗日志DOM按事件无限追加。bounded数组仍会分配，不代表零成本。 |
| 地图/资源缓存 | 与T1797一致：UI实例复用、remoteActors切图clear/移除delete；图片/固定资源常驻与每帧扫描已另查。 | 不把固定首屏资源或未知Renderer尺寸作为这次增长归因。 |

## 4. 有证据支持的最小修改方向（本轮未改）

**最小且可局部验证：** EquipmentUI.paint仍同步执行choiceValid/inspect/gate与按钮状态更新，但给来源/已穿装备列表增加稳定内容签名；列表不变时复用option节点，不再次replaceChildren。它直接消除本探针证实的重复DOM分配，不改变请求、前像或权威投影。验证应覆盖列表不变、物品/限制变化、选项被撤销、断线及待确认状态；不能仅断言少创建节点而漏掉失效选择。

**更大的候选：** 给一个liveEvent的DOM渲染设置批次边界，在完成全部状态reducer后只flush一次或标脏到帧；但现有paint里包含失效预览清理和gate重算，confirm也会先paint再检查。不能简单把所有paint替换成异步RAF，否则可能推迟安全校验。先分离同步状态校验与DOM写入，再保留每个发送点的同步guard，才适合减少全39面板重复遍历。本报告不给未经测试的补丁。

对于retired集合，只有证明旧epoch消息已被现有epoch/generation守卫拒绝，才能按epoch退休旧集合；同epoch的晚到receipt去重必须保留。当前仅证实保留路径，未证明它是性能瓶颈，故不提出无条件删除或粗暴LRU替换。

要建立秒级停顿因果，仍缺同一游戏标签的页内liveEvent/panel paint/upsertRemote耗时、队列延迟、long task/GC和堆保留路径，并需与刷新前后在相同实体数量/事件负载下比较。刷新后快只能说明页面状态被重建后观测改善，不能单独区分DOM重复、队列积压、图片/GC、工具调度或其他因素。本轮不建议重启共享服务，也没有扩大执行上述观测。

本轮完成后停写，待根agent验收。输入SHA与探针输出SHA在本目录 `pins.json`、`SHA256.json`；`node docs/evidence/t1795-live-render-growth/fanout-probe.js`可纯离线重现调用计数。
