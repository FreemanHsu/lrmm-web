# T073 · 固定自疗表现有限独立审阅

2026-12-07；基线 `715e079693d47b972e2a9cbdacaec545d71b25a1`，审阅 root/T068/T069 已公开的未提交工作树。**有限审阅完成，待主 agent 处置边界；不等同于实服或原 Windows 验收。** 本任务仅写本文件，无提交、浏览器、网络、游戏、SQL、缓存生成或生产修改。

读过 CURRENT、CONTRACTS 末尾、T064 任务及原源研究正文、presentation/world-player/avatar 和指定 Node/Chrome 测试；为判定整合竞态，补读 live-connection/gameplay-ui。以下判断来自源码控制流及独立纯 Node 小探针，不能用现有测试 PASS 替代。

## 具体发现与未测边界

### 1. BFCache 恢复后表现器永久禁用（条件性生命周期缺陷）

位置：`web/world-player.js:13`；`web/selfheal-presentation.js:35–41,112`。

所有 `pagehide` 都调用 `destroy()`，该调用永久置 `destroyed=true`；页面没有 `pageshow` 恢复路径。若浏览器把本页放入 BFCache，再后退恢复原 JS 堆，既有表现器仍是 destroyed，即使后续 snapshot 创建新 context，`reset()` 也只记录 null，任何新 confirmed 永远被拒绝。声音开关不能恢复它。

纯 Node 已核对 destroy→新 context reset→新 request observe 返回 false。没有启动浏览器，故**没有证明当前 Chrome / EventSource 组合必定允许 BFCache**，也未把常规刷新或整页重新加载误归为此问题。现有浏览器测试不覆盖 pagehide/persisted/pageshow。建议由 root 明确页面恢复策略，保留时应能恢复可用表现器；不要仅删除资源清理。

### 2. 当前 context 内迟到音频没有开始时限（可复现差异，策略待定）

位置：`web/selfheal-presentation.js:47–52,96–109`；T064 声音原源 `4218e0/453f60`。

默认每次确认新建 Audio 并立即 play；视觉在 tick83 清 current，但不清 sounds，这对**已经开始播放**的 2.239274 秒声音是正确的。不过若 WAV 加载/播放启动延迟，play Promise 在同 context 内数秒后才完成，sounds 仍包含它，迟到检查不会 pause。纯 Node 用真实 pack、悬挂 play Promise，推进到 5000ms 后 current=null/sounds.size=1；随后 resolve，pause 次数仍为0。

T064 原版资源预载且设备/通道不就绪时可直接不播；此实现可能在施法已结束很久后才发声。现有 Node 测试只检验跨 reset/destroy 的迟到 Promise，Chrome 测试只等到正常 playing，不覆盖同 context 慢加载。此项不影响服务器结果，不建议用“视觉结束就截断所有声音”修复；应区分已启动声音的完整寿命与尚未开始的陈旧声音，或明确将浏览器启动延迟作为保留差异。

### 3. 整合层尚未覆盖的动作取消和异步组合

当前 Chrome 测试覆盖 slot0 update 取消 pose、phase 清实例、snapshot 终态/prior_session 不重播；没有在表现中分别注入 own combat、entity_state 死亡、BD HP0、BC player_stats HP0，也未检查装备加载中收到 phase 或同 epoch stream 重开。源码中前两项和 BD 显式 cancel，BC HP0 由 actorDraw 的 hp===0 取消；取消标志锁存在实例上，所以随后的 idle 不会恢复该动作，特效/声音继续。这些路径目前可由源码解释，**不是已证实回归**，仍需整合边界覆盖。

## 成功触发、重复与快照隔离

- liveEvent 先保存 oldSkill，再投影 gameplay.event；只在 ready、context.world 身份、epoch、generation 都匹配时 observe。固定 kind/skill/level/confirmed、非 prior_session、非空 ID 由模块再检查。满 HP 不被过滤；HTTP 返回本身不触发播放。
- seen 同 token reset 保留、换 token 清空，最多256个请求；重复确认不会重启动作/声音。snapshot hydrate 只 reset，且 healSnapshotTerminal 屏蔽该快照终态 ID 的后续事件。快照 pending 的后续真实 confirmed 可播放，符合契约。
- 非 online、退出、pagehide 清实例/声音；旧 context 严格身份不能观察新实例。audio 旧 callbacks 操作旧 sound 对象，不能移除新对象；reset 后迟到 Promise 会再次 pause。
- 没有发现以上正常路径写 HP/MP、重发请求或把明确拒绝当成功的新增代码。

## phase / hydrate 竞争核对

`hydrateLive` 在 await 地图/头像后检查调用方 valid；`LiveConnection.openEvents` 将普通 SSE 消息放进串行 queue，onopen 的 valid 同时约束 generation、revision、source 身份；onerror 立即递增 revision 并发出 non-online phase。因此图片等待中的旧 hydrate 在 onerror 后不能提交 context/ready。

纯 Node 直接运行实际 LiveConnection：挂起 onState，调用实际 source.onerror，再释放等待；onState 收到的 valid=false，ready 仍 false，也没有 ready 事件。探针使用假的 EventSource 和内存 get，不发生请求。不能仅凭测试接口直接并发调用 sync/event（默认 valid 恒 true）就认定生产 SSE 存在竞态；生产调用栈有额外防护。当前 Chrome 测试仍没有实际制造这一资源加载等待窗口。

## 动作 step、装备与 native timing

- pose 按25ms离散 tick，交替50/25ms推进20步，750ms停止；avatar 使用当前已选择的装备 pack、action3/direction0 和显式 step，未修改 actor.elapsed，也没有替换为裸角色。
- effect 的42 INA 步保留，tick0..79对应图0..19各4tick，80..81为图20，82重置图0，83清理；符合 T064 静态 native 结束/下一tick删除模型，没有误用2100ms整段寿命。
- 每次确认从 now 建立独立起点，不继承装备特效全局相位。仍有已知保留差异：网页在三证 confirmed 后才起播；native 入口是99；native 首帧受引擎tick相位影响，而网页以事件时刻重新起25ms节拍。未采样运行时 speed，也未验证 Windows 最后归零帧实际可见性。
- 移动/死亡/本人 combat 取消的是 pose，继续跟随目标的 effect 与已播放声音独立存活；没有取消后再次恢复同次 pose 的路径。

## 绘制位置与像素

actorDraw 顺序为既有 effects→当前装备 avatar→selfHeal，仍在角色自身 Y 排序项中；后续同列对象、宠物及前景层顺序未被拉成全屏最顶层。selfHeal 以当前位置-camera+原AN anchor绘制，无 es017 的(0,85)偏移。四边裁剪后读取背景再按 marked RGB565 写回，keep30/color0 仍执行清绿低位，非透明跳过。没有发现此处新增的前后绘制位置错误；周边对象遮挡和真实 Canvas 色彩管理/预乘仍非本任务浏览器验收。

## 本次纯 Node 验证

- `node tests/js/test_selfheal_presentation.js`：13组通过。
- `node tests/js/test_avatar.js`：15组通过，包含装备 action3 显式 step 不改变 actor clock。
- 内存脚本三个断言场景通过：同 context 5000ms 迟到音频仍保留；destroy 后新 context 无法复活；真实 openEvents 的 onerror revision 使悬挂 hydrate 失效。
- 未运行指定 Chrome 脚本，root 正持有浏览器验收；仅审其覆盖范围。不声称真人听音、输出设备延迟、实服新施法或 Windows 对照已通过。

## 审阅指纹

以下是审阅结束时的工作树文件 SHA256；不是 HEAD 已提交内容，也不覆盖 root 后续修订。

| 文件 | SHA256 |
|---|---|
| docs/CONTRACTS.md | eef3101a1ef90f5a884df95c96f78f050bc2a226ada9486bf705af89f4d73c01 |
| docs/tasks/T064-selfheal-visual.md | 212824c26ca36dae0126ae38d65a5d0e4b732ae7d9e0560393741d043acffb95 |
| docs/research/selfheal-visual.md | 82f42e3faf9206fc14d4b7f05883e95be46d165265bf90f315ac7b51b93f3c07 |
| web/selfheal-presentation.js | 30ba3262cdce8d19d308996dbe7bafa22ed9af6f5ce740cace0e909c0dfdd899 |
| web/world-player.js | ae0ae1e510273b3279ab986b71e512905c3e0cf31fee700d900890b5c47e7430 |
| web/avatar.js | 6232f03baf47b8386371444de60cbdb2756b71615db02f77cf36a04dbd3f3e37 |
| web/live-connection.js | 52550d82b741d682e771ccf7aceb98ed7025826c5a0eec381934b521dda1f9d3 |
| web/gameplay-ui.js | b35e4ff6f502320363fa6eff4887e30246a3aa15c6dee2f4fa1810dae37d85c9 |
| tests/js/test_selfheal_presentation.js | 616859c156012c228926ac9729c707e83abba64c4c22c868d5c1db91f020cffc |
| tests/js/test_avatar.js | 5d6199a489f55b1d69974ee72b0716b81bebee04a1767f730149f6f8f99cbc53 |
| tests/browser/test_selfheal_presentation_browser.py | a63ce77395a5ffbeb53b7d31033080ff60e6e09f3ef837f33a92629881d05404 |
| web/selfheal/selfheal-assets.js | 3830f4d9d7be6b553be64d33022fac1b903fe1758288f25682240914934755fd |
| web/selfheal/0095.wav | bfda132b4936c6ff754f2eb055ea39f82cc09c12bb7c50bb7c5eabc6713d69c8 |

有限结论：当前实现的固定成功触发、静态时序、装备 step、目标后绘制和跨 context 清理有源码支撑；没有发现新的服务器权威性或生产 SSE hydrate 复活回归。保留上述 BFCache 生命周期条件缺陷、同 context 音频迟到策略及整合取消/加载竞态测试边界，交主 agent 处置；本任务不扩功能、不修改实现。

主 agent 已接收发现并安排：pagehide 改为可恢复的 reset/null context，persisted pageshow 在 liveMode 时仅 refresh 快照/SSE；浏览器补生命周期断言。音频迟到另交 T069 有限处置，要求不截断已经 playing 的声音。**这些是接收时的处置计划，不是 T073 对修改后代码的复验结论；以上指纹仍定位修复前审阅快照。**

## 有限修复复验（同日追加）

root 另行授权复验两项修复，仍仅编辑本任务单；HEAD 仍为 `715e079693d47b972e2a9cbdacaec545d71b25a1`。以下结论覆盖本节指纹的修订内容，前文保留作发现历史。

### 页面恢复修复

`world-player.js:13` 已将 pagehide 的永久 destroy 改为 `selfHeal.reset(null)` 并清 healContext/healSnapshotTerminal；`:107` 的 pageshow 只在 persisted 且 liveMode 时调用 live.refresh。refresh 仍是 close 当前流、发 reconnecting、重新打开 SSE/读取快照，不发送施法或 login 请求。context 直到 hydrate 完成才重建；旧效果不会在 pageshow 直接重播。

纯 Node 从当前 world-player 源文件提取并执行实际两条 addEventListener 注册语句，使用真实 SelfHealPresentation/真实 pack：pagehide 后 current/sounds/context 清空且 destroyed=false；普通 pageshow 不 refresh，persisted 在线 pageshow 恰一次 refresh，离线模式不 refresh；重新 reset 新 context 后新 ID confirmed 返回 true。**原“页面生命周期永久禁用表现器”问题在源码及此探针范围内已解决。** 这不是实际前进/后退 BFCache 命中证明；Chrome 由 root 另跑。

### 迟到音频修复

presentation 现在以 soundStates 将每个声音绑定创建它的 instance/context，pending 声音在 elapsed>=2075ms 或原 instance.tick>=83 时失效。`_tick()` 与下一 observe 都清理过期 pending；onplaying 和 play Promise 成功回调都经过 `_markPlaying` 的身份/时限检查。已经标记 playing 的声音不被效果过期路径清理，仍由 ended、用户静音或 context reset 收尾。新施法不会延长旧 pending 的时限。

重跑原5000ms迟到复现的两路变体：

- 有 pose/tick：到5000ms时 pending已pause且sounds为空；迟到resolve不恢复。
- 完全无 pose/draw：到5000ms尚保留pending；随后resolve经过Promise任务队列后pause并清空。独立只触发late onplaying也会立即pause/清空，无须一次绘制。
- 在时限内先触发playing，再推进至5000ms并resolve，pause仍为0；ended正常清空。已开始声音没有被视觉结束误截断。

**原“同context迟到启动可以持续完整播放”的问题在当前Node事件模型内已解决。** 2075ms是网页pending-start截止策略，不能写成新发现的native声音规则；修复不改变实际播放中的2.239274秒资源寿命。

### 没有绘制、没有后台timer的评价

如果页面完全不draw/pose、没有下一次observe，且play Promise始终悬挂、也没有playing/error/ended事件，pending声音对象不会在后台恰好2075ms被释放。此事实已由无tick探针确认，不应宣称精确后台清理。但一旦真的出现启动信号，onplaying/resolve会按当时绝对elapsed再次拒绝；恢复draw、下一次observe、phase/pagehide/reset也会清理。对当前修复目的，这是可接受的惰性资源清理，不构成重新放行陈旧声音的已知路径，无需仅为这个静止对象另加后台timer。

本任务没有测浏览器任务调度到扬声器输出间的延迟，故不承诺迟到playing事件前绝无短暂音频样本；也不把这一未测硬件边界提升成已复现缺陷。

### 复验结果与最终源码指纹

- `node tests/js/test_selfheal_presentation.js`：16组通过，新增pending临界点/迟到信号、playing完整寿命及新旧声音隔离。
- `node tests/js/test_avatar.js`：15组通过。
- 上述原复现和实际页面handler内存探针通过；Promise采用`setImmediate`等待跨VM Promise队列完成，未进行网络或浏览器操作。
- world-player、presentation及Node测试在本次前后采样SHA一致。live-connection额外diff仅为另项gold事件门禁/分发加入白名单，refresh路径未变。
- Chrome脚本由root同期更新/运行，T073只查看生命周期断言，不主张其SHA跨本次复验稳定，也不将其结果记为本人运行通过。

| 复验文件 | SHA256 |
|---|---|
| web/selfheal-presentation.js | 84cc2c408e32db1a7f9f98987c7fd7a4b5ad89ff992e5f36550a096671b8116c |
| web/world-player.js | a4d17932f64f8a20517897315cbe49db68fd4e0b4a1a3c56f275c20612f6752a |
| tests/js/test_selfheal_presentation.js | b5f62a595795a867a9477a66170854ae7b86ec4e8f329ca05afb7e36c7300f1f |
| web/avatar.js | 6232f03baf47b8386371444de60cbdb2756b71615db02f77cf36a04dbd3f3e37 |
| web/live-connection.js | eb1fc3d79696dc83ebf94d4ae85fffb9c0254a51dc219a80fe8a4961b7d8f6e1 |
| tests/browser/test_selfheal_presentation_browser.py（末次观察，非稳定验收） | f67600257639a7e08c10f912cd15f91df9daa989128d33927f9190e8dea1df86 |

修复后有限结论：两项原发现均已在源码及纯Node范围内关闭；没有新增需阻断本次修复的发现。原Windows/native运行时相位、真正BFCache命中、浏览器输出延迟、整合动作取消覆盖和实服视觉仍按各自证据验收，未由此次有限复验补足。
