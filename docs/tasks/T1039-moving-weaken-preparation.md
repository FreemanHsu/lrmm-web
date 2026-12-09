# T1039 · 角色9移动怪唯一施放准备（只读建议）

本次只读当前 `tests/browser/test_owner_weaken_live.py`、资产守卫、T1034合同及归档证据；没有修改源码或tests，没有访问网关、实服、数据库或运行浏览器。只写本文。不把主库正在运行的T1038回归结果计为本次验证。

## 最小复用结论

沿用现有 `OwnedSession`、`Flow`、正常虚弱术UI、`Flow.once`、`cast_receipt`、资产checker和恢复观察；不另造运行器、sender、API。新增一个明确的 `--moving-target-prepared` 模式即可：要求 `--prepared-cast --skill 9 --stop-after cast`，与 `--moving-prepared`、`--stationary-only` 互斥。原 `--moving-prepared` 是“主人移动、怪物静止”，必须保留原语义，不能把新模式混入该分支。

新模式从本次slot0完整fresh入场建立Flow前像，主人权威静止；只有限观察当前移动怪，普通技能页取消预览零POST，再从当前前态建立一次最终预览、最多一次确认。没有安全当前候选、预览撤销、拒绝或未知均停止，不通过移动、pre-cast resync、重学、分配、回城、复活或补发创造条件。两端距主人<=8仅作保守样本筛选，不写成原服务规则，也不保证执行成功。

## 有限函数修改点（建议，未实施）

|位置|最小变化与边界|
|---|---|
|`main/validate_mode/run/Flow.__init__`|透传一个target-moving布尔值；严格9/prepared/cast独占。正常选择slot0 arlen1707，fresh完整技能/profile/MP、生命、八宠和资产检查照旧。不要走学习或移动准备分支。|
|`cast_intent`|新增独立 `moving_target=False` 选择分支，复用当前skill9 profile/level1/allocated5/MP>=40检查。保持旧静止选择及主人运动分支。新分支要求当前kind4存活、key/id/resource/entry_generation一致，C/T严格两个0..255的非bool整数，C!=T，revision严格int 0..2^53−1；deadline有无不能替代合法T。主人用原 `owner_motion(s)` 检查唯一slot0、有效且无需resync、C=T；正常后端仍核motion_proof与tainted等完整资格。|
|新有限 `prepare_moving_target_observation`|只读当前快照，至多30秒一个观察窗口；每次poll调用Flow资产/预算，当前owner C=T，候选C/T两端均在8格作为本次保守筛选。有候选返回；超时零98退出。绝不复用会approach/walk的 `prepare_moving_target` 或 `prepare_cast_target`。没有候选不触发新登录/恢复。|
|`cast_and_recover`|新模式选择上述分支；保留正常monster-list、select/cancel与零POST截图。取消不是目标预约，之后可从fresh快照重新建立最终预览，但不得沿用旧revision；共享一个总观察截止，不叠加多个30秒。确认前核完整target三字段、epoch、MP、冻结revision、owner前态及当前UI `previewValid()`；C/T或revision同值ABA变化均零发送停止，不在确认时补新revision。|
|`Flow.budget/once`|新模式预施放业务只允许本技能cast，普通move计数必须0，98<=1，返回/学习/分配/攻击/经济/宠操作均0。不要沿用旧owner-moving的140移动/1800秒预算。`once`在动作前预约attempted，不因HTTP错误或未知清除。|
|结果收集|`terminal`已能观察confirmed/rejected/unconfirmed/conflict；`cast_receipt`仅接受confirmed。先独立保存实际终态、原98/99/MP/目标运动/死亡/资产报告；confirmed才跑原双证函数。其他结果记录一次真实尝试并停止业务，不把已拒绝施放当脚本可重试故障，不声称成功。|
|恢复|仅在当前归属仍是本次world/epoch、无pending且资产已审查时使用现有正常resync/退出/重登入场核对。未知自有恢复与跨代次不能盲目再resync；正常收尾可以完成，但不能采纳未知新world继续业务。|

当前root已在 `cast_intent` 为9严格核motion_revision并发送 `expected.target_motion_revision`，不要重复另加协议字段。receipt仍target三字段，不能把revision加入写后终态匹配；发送后78/6E合法变化不应撤销原MP/99结果。驱动需保存选取及确认时实体全前像用于根审，不上传新的proof。

正常UI当前最终资格可以早于Python最后快照失效；零POST/零98是合法保守停止。对移动怪无需反复追逐直到某次成功。取消演示之后的最终预览只确认一次，最终预览失效不再开第二个发送机会。

## slot0已有准备和证据入口

这些是历史证据入口，**不是新前像或当前状态断言**：

- `docs/FEATURES.md` T937 actual02及 `docs/evidence/t937-weaken-actual02/`：NPC256高级学习唯一70000GP、9lv0，再正常5SP到lv1；无需再学习/分点。
- `docs/evidence/t937-weaken-actual07/report.json.gz` 的fresh_entry/before_cast：epoch570，arlen1707 Lv200，9lv1/allocated_sp5，MP915；唯一施放到875，原99(1)与同目标死亡。其 `root-review.json` 明确原driver因XP守卫停止，接受的是有限真实施放及后续所选加载，不能称原脚本全通过。
- `docs/evidence/t974-moving-actual02/report.json.gz` 实际epoch605（对应旧运行var/t937-weaken-actual09）：fresh/before_cast仍9lv1/5、MP915；cast_result MP897不是“未扣40”，原BD先915→875后恢复。`root-review-script.py` 第11–36行提供原B6、BD按快照截止核对的直接先例。只能阅读其中证据逻辑；该归档脚本后半有网络/lease写，不应整体复跑。
- 后续 `docs/evidence/t1007-cleanse-actual02/report.json.gz`：fresh_cleanse_entry epoch650仍9lv1/5、MP899；cleanse_before_close MP861、XP1965490030346500。`root-review-script.py`/root-review保留六份保护资产检查及跨次加载限制。这里只确认已有更新证据入口，未声称它是slot0最后一次在线状态。
- 上述fresh八宠一致：active0=543、active1=2035、active2=2034；pocket1/2=543、3/4=419、5=1318。当前 `owner_weaken_assets._scope` 正是此固定八宠/Lv200范围；新fresh若不吻合应停止，不能移动宠或恢复历史布局来适配脚本。

本次新入场必须重新取得完整原66/67、技能46/47、当前14项owner/pet stats、全部包/装/技能/SP/GP/任务/合成等保护字段、唯一当前motion roster和碰撞entry。MP只取fresh actual，固定本驱动1级cost40，不硬编码915/899/861。历史XP、宠原始记录或旧epoch的收据不能作为本次基线。旧效果结束可按当前原66/45观察，不强留历史效果。

资产checker当前prepared仍保留旧学习流的8593slot1、GP>=70000、SP>=5与前置技能要求；它们不是本次唯一施放的产品条件。最小初版可以保留更窄scope，缺条件零业务停并标为驱动范围不满足；不能为通过这些检查回城/补点，也不能误报技能9产品缺陷。若root要去除此旧驱动前件，应是有定向纯测试的局部prepared逻辑调整，而非本次静默豁免。

## 死亡结算和资产审查：现成观察器与缺口

### 可直接复用

1. `cast_receipt`按本次epoch/request/目标、原99及相邻MP更新核唯一40MP，已经支持扣费后的MP回升；必须把输入RX限制到对应快照 `received_ms <= s.bridge_ms`，并从本次capture/入场开始，避免晚到包倒灌前像。原99没有可借用的技能5伤害证明；9不能复制snatcher HP第三证或伪造伤害值。
2. `Flow.check`/`owner_weaken_assets.check`保留fresh initial与previous，保护全部普通资产和八宠原始来源；已存在库存持续时间、active543的三3709跨entry计时和cast40MP的窄审查入口。`reviewed_assets`只承认这些现有窄理由，不能靠把新快照改成initial掩盖差异。
3. T974归档根审脚本已有“原B6按actor和时间更新、每一快照经验必须精确等于当前接收值、对深拷贝归一化后运行原资产守卫”的有限审查方式。可复用这个方式写一个9本次结果的纯核对函数/独立根审；保留原报告与原值。不得复制那次actor集合恰为{1,2,3}、固定+300、旧XP、GP/SP常量为新规则。
4. `test_pet_leaf_collection_live.growth_raw_proof`的原66+B6/B8/BC/BD/BE/6E owner字段折叠、原46/SP、PetLifecycle完整记录回放可作为较宽成长证据的参考；它整体绑定宠actor0场景，有额外scope，不能直接宣布可运行于本9流程。

### 必须明确的缺口

- 现checker对experience变化虽记入 `experience` 诊断，仍留在protected_differences，因此合法死亡结算也会safe=False。T937 epoch570、T974 epoch605均实际出现；这是已知驱动审查边界，不足以诊断产品回归。
- 最小方案把“施放终态”和“资产/结算审查状态”分开保存。若本次只有可逐包证明的B6经验更新，在纯审查副本中按fresh各actor及原时序处理该字段，其他保护资产必须完全通过；死亡需当前目标同entry且原6E匹配，包次序与捕获时间窗口完整。以原事实报告，不必声称9单独造成数值伤害或全部奖励归因。
- 若出现其他目标死亡、入场复用、正伤害竞争、缺包、未知actor、B8升级/BC属性/SP/GP变化，有限B6审查不能闭合。保存证据、停止业务并标“结算/资产待根审”；不泛化奖励豁免，不重施放，也不把所有增长视为坏账。后续正常安全退出与业务成功验收分开。
- `settlement_batch`明确要求唯一actor0 attack_requested和owned positive hit，其2秒结算窗是宠攻击场景条件。不能把9请求伪装actor0，也不能为凑证据追加攻击。若需要全量成长结算接受，需另做小范围9专属原事件绑定审查，不应在此扩成新驱动框架。
- fresh active原始增长字节、重登原67及经验保存值也需跟随已证明新值验证；只改投影experience会在跨entry原始记录检查再次失败。这不能用忽略整段raw记录解决。
- “原99+40MP成立”“同目标死亡观察”“保护资产核同”“恢复/保存核同”必须分项报告。旧证据早已保留宠HPMP跨entry未接受限制，本次没有闭合就继续保留，不能以非生命资产通过宣称完整保存。

## 收尾与离线验证建议

现 `recover_and_relogin` 包含一次resync、正常退出、再次slot0登录、加载比较、退出，超出单次cast本身；仅在root明确授权的恢复范围内复用，零业务重放以原64/69核实。`OwnedSession.close`的准确关闭归属及认证链需要沿已根审的T1033 exactclose/auth有限办法解决；不要整体复制slot2组合脚本或接收未知world。不将“phase变offline”单独视为本次已关闭证明，也不对已发logout/cancel重发。

建议后续仅新增定向离线纯用例：9新模式flag排斥；主人静止+移动目标严格C/T/revision；无候选零发送；同值ABA/取消后重选/确认前失效零发送；最多一尝试含拒绝未知；旧9/10 owner-moving不回退；B6到达前后快照截止、MP扣后恢复、死亡+XP有限接受和额外未知资产停止。不要此刻重复主库全套回归。本次没有执行这些测试，也没有运行任何实服动作。
