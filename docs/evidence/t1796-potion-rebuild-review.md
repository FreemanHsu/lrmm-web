# T1796 宠物用药后短暂空白界面只读审查

基线 `f39d3b481b155b5bc93dc30fabdb75d24abd0cce`，2026-12-11。仅阅读指定源码和`level08/potions08/state.json`；没有API、journal滚动读取、浏览器、实服、SQL或生产修改，没有提交。未执行新的动态测试。

**结论：现有代码主动重建页面状态可以产生所述暂态；“未连接真实服务器”是过度具体的文案，80个空格也会把未加载误呈现为空背包，应修UI表达。清选择是现有安全设计，不应直接撤销。** 两份结束快照不能证明中间实际断线，也不能单独确定是哪条refresh分支在该次运行触发。

## 源码链

1. `web/quickbar-integration.js:138–166`：F键普通药冻结成员和源，宠物分支最终调用`pet.confirm(check)`。这里不直接重置world或登录；异步结束只释放本地directFlight，不自动发第二次药。
2. `web/pet-stat-item-ui.js:182–185`：收到匹配的`inventory_operation`后，若非confirmed，并且非pending，**或pending已观察到source/stat任一半证**，立即调用`refreshOnce(this.flight)`。所以源85与目标BD分开到达时，尚未等到第二半证也可主动重建。`confirm:170–177`另在HTTP结果先到、尚无完整事件状态或结果未明时触发。`refreshOnce:144–147`按epoch/request_id限一次，要求当前flight归属，调用的是读取状态，不重发用药。
3. 既有`tests/js/test_pet_stat_item_ui.js:39–45`特意对source-first和stat-first断言`refreshes===1`，且半证保持busy；confirmed才解除。因此不能把这种读取重建误当成本次新增快捷栏错误，也不能仅为消除闪烁删掉锁或确认条件。测试是合成stub，本审查只读其契约，未拿它冒充本次实页时序。
4. `web/live-connection.js:371–373`：`refresh()`先`close()`，关闭页面EventSource、generation增加、ready=false、清本地motion/owner/collision，发`phase:reconnecting`，然后`openEvents()`。这里没有`/api/login`、logout或游戏POST。`openEvents:165–188`重新开页面事件流并GET权威state；与实际SSE网络error分支不同。代码中没有名为resetWorld的用药函数，等效的**页面world清空**发生在下述GameplayUI链，不是直接把网关world置空。
5. `web/world-player.js:365`把phase转交GameplayUI；`web/gameplay-ui.js:89`非online phase→`clear:86`→`sync(null):85`，清目标、背包选择、战斗呈现并paint。`paint:450`只看`this.world`为空便写“未连接真实服务器”；`:456`把缺少inventory替为`{}`再渲染80格。因此主动同步也会出现断线文案和空格。它们不是服务器资产清空证据。
6. `LiveConnection.sync:125–144`在hydrate期间保持ready=false；`world-player.hydrateLive:84–104`等待资源/外观后用当前snapshot恢复sim和各UI，再ready=true。`member-selection-ui.js:140–154`在!ready时清选中成员；同epoch/同entry恢复不会自动改回原single，因此需要用户重选。world-player.render也会调用memberSelectionUI.sync（约776行）。用药面板自己的resetChoice和Quickbar.clear同样避免旧源、旧成员继续发送。

## 冻结状态能证明的范围

level08与potions08均epoch1041、entry_generation41、ready/connected=true、phaseonline；transport同为两个zone连接、同一既有handoff和last_close1036，没有快照层面的新增游戏会话证据。但这不排除快照之间短暂页面事件流重建或其它网络情况。

level08宠208 `0:0/generation10`为HP97/226、MP27/64；potions08同目标为HP226/226、MP64/64。HP3704槽19从2到1，MP3705槽13从1到消失；potions08累计发送84为2（level08无该键），pending均null。potions08保留的最新operation是MP use_pet_stat confirmed，源/属性双观察true，beforeMP61、observed64；这说明两快照之间还有属性变化，不能把27→64全部归因MP药。

root已报告F1/F2原包双证成功且无重发，本审查未读取原包，**不重新宣布独立完成HP双证或按键接收时间验收**。两份快照不含DOM暂态、页面generation、refresh触发栈或事件时序；主动refresh链是代码上充分解释，不是本次实际事件顺序的录制。

## 最小建议及阶段判断

- **可用状态字段要区分层次**：`LiveConnection.refresh()`实际发给页面的事件是`{type:'phase',phase:'reconnecting'}`，没有epoch/id/state；此时现成`live.ready===false`、`live.generation`已增加，`live.epoch`仍保留1041。`close()`没有把epoch改成offline，也没有可据此认定游戏连接状态的`live.connected`字段。随后`sync`发出的phase事件带`state`，可读`e.state.phase/ready/connected/epoch/entry_generation`；最终`{type:'ready'}`时`live.ready=true`。两份冻结资料的`connected=true`是服务器快照字段，不能与页面ready=false混为一谈。当前GameplayUI没有保存phase的专用展示字段，若小修应在现有phase/ready处理里记录一个**仅展示用途**的同步标记，不能凭`world===null`或ready=false直接宣布断线，也不要读取/解析network-status文案推状态。
- 最小UI修正：区分“正在同步当前连接/背包等待同步”与已确认offline/failed。同步期间继续禁用动作，显示加载占位或明确标为旧快照的只读视图；不要把未知库存渲染成当前0件/空背包。无需保留可操作旧world。
- 对应现有DOM的最小文案：同步标记有效时`actor-health`写“正在同步角色与宠物状态，请稍候。”；`bag-count`写“背包正在同步，数量待确认”，面板标题可仍为“背包”。`bag-grid`在world缺失且同步中用一个不可操作的“正在读取背包，当前内容尚未确认”占位替代80个空格；若沿用空格渲染，至少显式遮罩并标为加载占位，不能显示`背包0/80`。完成ready后恢复实际库存计数和格子；offline可写“当前未连接”，failed写“状态同步失败，请核对连接”。这些改动只影响展示，不以暂态旧内容授权操作。
- 保留清选择与代次校验；恢复后明确提示“状态已同步，请重新选择用药成员”。不要自动恢复可发送的F键目标，也不在恢复时重发药或自动接续动作。
- 是否减少正常半证情况下的全量refresh属于另一个时序行为修改；若要改，必须覆盖85先/BD先、HTTP先/后、失证、unknown、跨stream与迟到响应。当前最小工作不应直接取消恢复机制或把HTTP/属性数值单独当成功。
- **不阻塞本次已双证成功、恢复后显式重选的限定日常循环验收**，但应记录一项重复操作体验缺口：用药可触发全页面暂态/清选择，且文案误导为断线。不能因此宣称长期连续快捷操作完全无中断，也不能把它写成实际游戏服务器断线。若后续发生无法恢复、锁被错误释放或自动重发，则需另作功能阻断处理；本次只读输入未提供这些证据。

## 只读指纹（SHA256）

| 文件 | SHA256 |
| --- | --- |
| web/pet-stat-item-ui.js | `b8e659988e2c6c3760159b4f6629f30ed77bae4e0812ceebe6fe033c6fa23fb` |
| web/quickbar-integration.js | `71c2f25cc29334c72bac01a10f682d12210b9bb63c469f00512f8f65ca34cde8` |
| web/live-connection.js | `e927c59985f8ed13b93fdfd424c56e54c6aad261336f176bf2a7be4e31897483` |
| web/world-player.js | `c844248358522c587fec83f19bae7c145f0bee2dff699630922295b78980677d` |
| web/gameplay-ui.js | `89817e09c08070ce9f7e6f5011e43d092c32f6c6889a27b443443d945e5b7252` |
| web/member-selection-ui.js | `db94d14998637271eda55ae6e818840c7e8841c00905fe8646010d6224776cda` |
| tests/js/test_pet_stat_item_ui.js | `9646287c9cee9d4b7b6226aaf4e38d867579a2de7c763f90c880de75dbffda5d` |
| var/daily-loop/level08/state.json | `4fea4e19ab11333acdacfd49307c3459d896278f9e4bb66092dac9c472988364` |
| var/daily-loop/potions08/state.json | `64b00f9254195aa5c474f85ae47712dd742beb0ff2335d0f31b07a12de7b86ef` |

仅新增本报告，交还后停止写入。
