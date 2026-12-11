# T1796 日常战斗与拾取入口离线审计

2026-12-11，基线 `1dc5f096bd1f3801ac7511a0d4fea96c19d4b023`。状态：**D1/D2/D3 已离线修复，待 root 审查集成**。用户恢复工作后按 root 分工执行；最初仅审计，随后root明确追加`web/gameplay-ui.js`与对应JS测试的独占修改权。没有连接 18800、实服、登录、移动、下线、故障注入、服务启动、缓存写入、提交或分支切换。

结论：正常页已有一只怪物的普通攻击、服务器持续接近/战斗、停止、普通物品有界接近拾取、刷新重建。基线发现的三处必要修补已在现有GameplayUI实现：分别清理选中对象与战斗目标；未知攻击保持锁，须正常退出重新登录；等待请求时可取消尚未发送成员。独立“当前目标有界接近”交root后续顺序集成，不通过重复发送攻击或复制验证驱动实现。下文D1/D2/D3保留原复现及审查建议，修后事实以下节为准。

## 修后交接

生产改动只在`web/gameplay-ui.js`。`attackFlight`标记当前逐成员批次，底层`live.post`之前才置`mayHaveSent`，因此本地共享门失败不冒充未知。HTTP明确`serverRejected`仍可重新选择；其它发送后异常或缺少`sent:true`回执保留`attackUncertain`，阻止再次攻击和盲目停止，并锁GameplayUI动作。事件提示、目标重选、phase clear不释放未知。没有新API、协议、队列、定时重复攻击或自动停止。

等待攻击HTTP期间，原停止按钮显示“取消后续攻击”并可用：只取消本地generation，首个已发送请求仍等待，后续成员不再提交。结果已知后恢复“停止攻击”，玩家可显式沿原API停止；结果未知则提示正常退出重新登录，不自动追加stop。

**同步解除规则**：只有**不同epoch的非null权威入图快照**可解除未知；同epoch同步即使发生在fetch落定后也不能解锁。浏览器HTTP已结束不证明旧POST已被网关处理，GET可能先到。正常退出并重新登录取得新epoch后，旧请求退役；不自动发送，也不宣称旧攻击成功。初版曾允许fetch落定后下一次同epoch快照解锁，被root审查否决；原[修后报告](../evidence/t1796-daily-ui-audit/fix-review-rejected.json)保留，现已修正。

`sessionStorage`键`lrmm.attack-pending.1707.v1`只存epoch十进制字符串，实际dispatch前写入。明确`sent:true`或`serverRejected`清同epoch标记；未知保留。新页面初始化读取标记，同epoch硬刷新仍锁，新epoch入图清旧标记；不保存凭据、目标实体、成员列表或可重放请求。旧epoch迟到成功不能删除新epoch标记。存储缺失/抛异常时本页仍锁，并在发送等待与未知提示中写明“刷新前请先正常退出”；此fallback无法把内存跨页保留，不冒称可强制跨刷新保护。

新`tests/js/test_daily_combat_safety.js`24组覆盖D1双向、D2二次点击/事件不解锁/明确拒绝/本地未发/部分成员、D3取消/已发未知、同epoch快照、硬刷新持锁、旧POST迟于GET、缺失回执、存储失败、新epoch与迟到响应。必要原测试更新：攻击HTTP替身补实际协议`sent:true`返回、未知错误断言增加重登文案与锁检查；成员攻击纯逻辑夹具补paint stub；刷新夹具接受既有identity字段。原失败保存在基线报告，未修改历史报告。

[修后验证及源码SHA256](../evidence/t1796-daily-ui-audit/fix-regressions.json)：11个相关JS命令均exit0，其中新24+原攻击40+成员攻击10+成员刷新14+硬刷新19组，另有普通拾取、核心拾取、背包、普通药、延迟药与live-connection。`git diff --check`通过。没有浏览器/实服/完整默认回归通过声明。

Root接近按钮可读`attackFlight`/`attackUncertain`并沿现有`battle-attack.disabled`互斥；使用`v.commandSelected`而非默认全队`v.command`，调用前后保持怪物身份和成员snapshot。建议一次点击只执行一安全段，之后由玩家决定接近或攻击。可选`combatApproachUI.paint()`钩子由root顺序集成，本任务未改index/world-player/live-connection/新接近模块。

## 普通玩家可走的现有路径

|环节|页面控件/动作|已接行为与边界|
|---|---|---|
|选择参战成员|`#member-selection` 的角色/出战槽/全选按钮；相应成员快捷键|正常页已隐藏旧 `owner-attack`/`pets-attack` 复选框，实际攻击采用 `memberSelectionUI.snapshot()` 的当前成员身份。刷新同entry后须重新选成员。|
|选当前怪物|地图左键点怪，或 `#monster-list`“附近怪物”|只选择，不自动攻击；`#target-health` 显示生命。选新目标使尚未发送的旧批次失效。|
|开始战斗|`#battle-attack`“普通攻击”|每个所选成员一次 `/api/attack`，固定怪物 resource/entry_generation。由服务器接近、连续攻击、伤害、死亡；无需浏览器重复轮询发送 7A。|
|接近更远怪物|先点地面移动所选成员，再重新选怪攻击|已有 `commandSelected`→`planSelectedMove`/`planMove`→`trackPartyMove`；没有专门按当前怪物重新观察并有限分段接近的玩家按钮。|
|停止|`#battle-stop`“停止攻击”|当前空闲时调用全队 `/api/stop`；这不是撤回已发送攻击或经济操作。后端可能因移动未确认而拒绝。首个攻击HTTP未返回时存在 D3。|
|拾取|点地面物品或 `#drop-list`，点 `#drop-pickup`“靠近并拾取”|普通掉落要求先停战斗；身份/代次固定，有界接近，真实位置门后单UUID提交。等待背包增量与本人拾取确认，不把地面消失当成功。主人战后位置需resync时只同步，之后重新选掉落。|
|取消拾取接近|`#drop-cancel`“取消选择／接近”|使后续未发送步骤失效；已发移动可能走完当前段，已发拾取仍等结果，不声称撤销。|
|下一只怪物|结算/停止后选下一怪，继续同入口|没有自动换怪或跨怪连刷。普通随机掉落不能保证每次击杀都有，保留手动选取。|
|刷新/恢复|硬刷新或 `#live-refresh`“同步当前连接”|已有sessionStorage意图只恢复当前连接；GET config/state+SSE，不自动登录/重发经济操作。怪物/掉落/宠物旧选择清除，迟到旧响应不覆盖新UI。|

## 已复现缺陷与最小修补

### D1：选中目标与正在战斗的目标混用（必要，已有可审候选）

`web/gameplay-ui.js:106` 仅在 `entity_removed.key === selected` 时一并清 `selected`、`combat.target`、`fighting`。但正在攻击A时玩家可以选B查看，后端6D清除的是A对应战斗状态（`gateway/standalone.py:751`），`world-player.js:348` 只先删实体再交GameplayUI处理。

- A攻击中→选B→A移出视野：前端残留A战斗/参战状态，普通拾取继续提示“请先停止战斗”，与后端已清状态不一致。
- A攻击中→选B→B移出视野：前端错误清除A战斗状态，显示待命并放开普通拾取UI；后端仍有A战斗，将拒绝该拾取。

建议分别比较 `selected` 和 `combat.target`。清选择仍递增generation；只有真实战斗目标移除才清战斗并提示，不把移除当死亡、击杀、掉落或收益。原候选 [entity-removed-candidate.patch](../evidence/t1796-daily-ui-audit/entity-removed-candidate.patch) 仅改这一分支，在基线上`git apply --check`通过；其等价修改现已随root追加授权落入生产。原内存候选证据保留，不在修后源码上重复apply。

### D2：未知攻击结果后可由第二次点击重复提交（优先修补）

`GameplayUI.run` 捕获错误后无条件释放busy；`attack`不保留发送状态/未决门。令真实按钮绑定所调用的模拟post记录一次后抛“HTTP结果未知”，按钮立即重新启用；再点一次产生第二个完全相同的attack请求。不是自动重试，但仍未要求用户先核对已发未知结果。现有40场景只覆盖单次调用不自动重试，未覆盖第二次正常点击。

最小建议（恢复条件已按root审查收紧）：在现有GameplayUI攻击批次增加明确的发送阶段与未决锁，不新增平行驱动。目标/成员/路径等**未派发**校验失败可重选、有限重观测；在调用底层发送之前标记可能已发，非明确拒绝的异常保留“攻击结果待核对”，禁止再次攻击，提示正常退出重新登录。明确HTTP拒绝可释放本次未发成员，但先前已成功发送的成员不能回滚。同epoch同步不解锁，新epoch只退役旧意图，不自动再次攻击、不把新快照补成原请求成功。若批次第一个请求未知，剩余成员不得继续。不要将任何catch一律视为`serverRejected`，也不要靠时间过去自动重发。

需补验：第一次未知后第二次onclick仍只有1次POST；明确拒绝后可重新选择；第一成员成功第二成员未知时不得发第三成员；同步后无自动业务请求；旧HTTP晚到不解锁新会话未决状态。保持原40攻击及10所选成员场景。

### D3：攻击请求等待中，“停止攻击”不能取消剩余成员（必要交互修补）

首个主人请求挂起，`busy=true`使按钮disabled；即便直接调用按钮现有handler也被 `run` 的busy早退拦下，generation不变。恢复首个HTTP后，宠物请求照常发送。普通玩家不能在该等待点表达“不要继续发送”。

最小建议：分离**本地取消后续成员**和**发送全队停止**。当前按钮应能在攻击/接近批次中立即撤销本地generation；不可仅去掉disabled而继续经同一个busy-guarded run。对已经派发的请求显示“已取消后续请求，正在核对已发攻击”，不假称服务器已停。确定首个结果且当前会话仍适用时，用户可显式一次调用已有stop；若未知，沿D2正常退出重新登录，不自动追加/重试attack。任何新stop设计保留共享操作门和后端request_lock，不允许借停止跳过经济/技能锁。

需补验：首个请求挂起→普通按钮取消→HTTP返回只保留首个attack；未知结果不自动追加stop或attack；旧批次finally不清新busy；已有普通停止只发一次；拾取取消不被新攻击取消逻辑破坏。

## 当前目标有界接近的有限产品增量

当前`attack()`没有前端寻路调用；离线将两种nav调用置为抛错后，按钮仍直接提交一次attack。服务器已有接近行为，但正常页没有“在发送攻击前观察当前怪并分段安全接近，失败/过远则停”的控件。这是明确缺少的产品入口，不是本次已经复现服务器接近失败。

建议若本轮实现，只加“接近当前目标”显式动作，绑定当前怪resource/entry_generation及当前所选成员快照，复用`world-player`的command/planSelectedMove/trackPartyMove和LiveConnection移动结果；接近完成让玩家点既有普通攻击。无需把成长脚本的资产checkpoint、ARM或自动召回放入页面。

每次点击固定时间/分段预算，逐段重读同一目标当前位置；空路径仅在预算内且尚未派发相关动作时可再观察。身份替换、消失、死亡、选择变化、map/epoch/stream变化、移动未决立即取消。展示“当前段完成/受阻/超出预算，请重新选择”，不凭sim到达当服务器确认；不自动换怪，不自动拾取，不自动重试7A。具体预算由root在产品实现中明示，不能把验证脚本的8格/16格政策当服务器攻击范围。

## 验证与保留限制

新增 [audit.js](../evidence/t1796-daily-ui-audit/audit.js) 构造DOM与权威事件替身；模拟world-player先删/更新实体再调用GameplayUI的实际顺序。修前直接读取生产源取得下列证据；修后为保留复现能力，读取固定基线提交中的同一源。fetch/EventSource禁用。全部是**合成离线结果，非浏览器手势、非实服、非长期运行验收**。

- [baseline.json](../evidence/t1796-daily-ui-audit/baseline.json)：10组，确认D1双向、D2、D3，另验证拾取不可达/消失/取消、当前目标死亡、sync旧选择与迟到响应。
- [candidate.json](../evidence/t1796-daily-ui-audit/candidate.json)：10组；只有D1候选在内存应用，D2/D3仍标`defectPresent:true`。审计通过表示观测断言符合，不表示所有缺陷已修。
- [regressions.json](../evidence/t1796-daily-ui-audit/regressions.json)：原攻击40、成员攻击10、普通拾取、hard-reload19、live-connection通过。
- 原`test_member_refresh_selection.js`失败保留：期望`{ready:false}`，实际新增`identity:''`。证据内[适配器](../evidence/t1796-daily-ui-audit/check-refresh-fixture.js)对固定基线在内存修正该过期预期后，14组/零HTTP通过，含同entry刷新/断流/死亡/槽替换清选择；[完整输出](../evidence/t1796-daily-ui-audit/refresh-fixture-adjusted.log)。此后root追加授权下已修正当前测试预期并复验14组；原失败不改成通过。

阅读范围：README、ARCHITECTURE、CURRENT、FEATURES C05/E02/I01及D01/D04，CONTRACTS当前索引与历史contract-014/成员移动及硬刷新相关；实现`world-player`、`gameplay-ui`、`live-connection`、成员选择及网关attack/stop/实体移除。T1791未发送候选观察契约仍适用于验证驱动，其实服通过范围未扩大。

本次未做连续实服战斗、随机掉落、实服路径竞态、经济拒绝/部分结果、重登保存、Windows或多人检查；既有HP/MP回退债保持。
