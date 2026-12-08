# T640：NPC 单只付费复活的有限闭环合同

2026-12-08。承接基线 deea7a7；本任务只读当前生产代码、既有任务和完整实际报告，仅新增本文。未联网、登录、读取凭据、运行原反汇编/数学探针、操作缓存/进程/SQL/Chrome，未修改公共源码、建树或提交。root 保持唯一实际操作权，用户测试服虚拟资产使用长期授权继续有效。

结论：D09 正常查询、可信报价、预览/取消、严格支付 API、BE→A4 权威确认及历史恢复已经接好。下一交付直接实现一个有界真实驱动，把现有023角色走回057/resource28，支付复活口袋1，刷新、恢复并核保存。无需先扩大等级支持、重查价格公式、补合成功能或重跑成熟离线场景。尚无具体生产 bug 证据，不建议预先改 gateway/web。

## 当前完整实际前像与有限消耗

已读取并解析 T639 完整 report，包括全部 steps、requests/events、terminal 与 rootproof；正式输入使用已归档文件，不依赖旧 worktree 或 var。

|输入|SHA256|
|---|---|
|`docs/evidence/t639-map023-npc-actual01/report.json`|`65324162a425de6ec5aa7fc36740a70bab525b30a6dac84f6018de9acce44cc1`|
|`docs/evidence/t639-root-verification-01.json`|`0e984248f89690f82b1ccbd0bca6ffc9cab713c14f7cc3df9c24a620b38afa76`|
|`docs/evidence/t639-offline-final-state-01.json`|`928bb286a50b7745befc961888f0cdcfa99ba8219f48b0b11f6958b7001dad6c`|

report status=passed，actual_game_server/real_browser=true、synthetic_events=false、errors=[]、source冻结bd1bf97，root核300非认证包/27真实75/全资产；before_normal_close 为 epoch256、023[173,69]。终态offline257/retry1/closed_attempt256、login/manager/zone完整关闭；它是历史关闭证明，绝不能代替新网关fresh257/retry0/last_close=None。

角色slot2/name1707120702/type0、Lv14、HP56/56、GP1719915、free44/SP9、skill1lv1 allocated4、任务1/2均2、空装备、无出战宠。12背包槽保持T639完整行，特别槽2=8115×9、槽3=5905、槽4=5904、槽12空；不重跑任务、卷轴或交换准备。

|口袋槽|当前真实源|本轮处理|税100报价|
|---|---|---|---|
|0|208，Lv17，variant0，HP68/132，XP36569|已活，排除；17级也不在provider范围|无|
|1|208/变异邦迪，Lv16，variant1，HP131/131，XP23569，equipment_slots0，stats_current=true|**唯一正常付款目标**|1024 GP|
|2|208/变异邦迪，Lv16，variant1，HP121/121，XP23569|保留；仅后续确有单证中断验收需要才独立消费|1024 GP|
|3、4|341、327，Lv38，variant1，HP606/606、699/699|保持|各8901 GP|
|5|278，Lv35，variant1，HP610/610|保持|7247 GP|

满HP不代表存活，必须沿真实variant1和完整源记录；不能先伤害/杀死宠物来制造目标。当前五只死亡宠的等级全获provider支持，当前钱包足够全部u8税范围；不需要补钱、换角或仓库操作。新entry必须重新绑定generation/公开完整行，不能用历史generation2直接提交。

`gateway/pet_revive_price.py`仅16/35/38，profile=`t343-original-libm-levels-16-35-38-tax-u8-v1`，费用分别`(1024*t+50)//100`、`(7247*t+50)//100`、`(8901*t+50)//100`。t为本次9C原税字节：全u8范围0..2611、0..18480、0..22698；正税的Lv16费10..2611。100税只是历史实测，当前必须重读。首个实收费样本要求实际fee>0；遇税0只记录当前报价，不能把免费结果称“真实支付样本”，也不改税或假造费。

唯一允许的正常经济后态为GP减当前可信fee、口袋1按实际A4变variant0并HP/MP=max，其他资产逐项保持。100税时1719915→1718891；当前目标原已满HP/MP，关键变化是状态，不能以数值回血作为唯一成功条件。A4同代投影应沿`PetView.revived()`/`PetLifecycle`核全行；原record_hex/origin仍保留原包，不强求即刻伪造新67。恢复后的新67才检验保存状态及对应原字节，允许既有T373的96..99计时字节差异及合法新代次，不能粗略删掉所有宠物字段比较。

## 返程证据已经足够实施

|本次方向|原门及静态格|已有实际证据与剩余差距|
|---|---|---|
|023→059|023 attr101，x228..233/y63..70，s_gate offset180|T615 actual01根审通过该段；复用实际75/B0/新entry|
|059→017|059 attr102，x71..78/y232..233，offset459|T615 actual01根审通过该段；无需重做地图研究|
|017→003|017 attr102，x26..30/y132..143，offset144=[17,102,3,101]|T598/T599原双向配对及60个可走格已归档；**该反向尚未见实际过门验收**，纳入本次正常路线观察|
|003→057|003 attr103，x19..21/y179..187，offset45|T560 actual02、T592实际返回已证；T592由003[186,53]走回057[173,85]有18真实75|

017门证据为`docs/evidence/t599-map017-source.json`（SHA `c9117843fc9c3ca2ea4882a4c9559e0a0dbd95277ccad70a515971daa5a39c6f`），配对原s_gate SHA `d8598e27e92e3fb3fb3de0b523244a1614e57caaf74c7ff0fa1686bd7509735a`。矩形只作范围，目标仍须当前metadata等于指定attr且当前collision可达，不把范围内空洞当门。

T605原report仍failed，但`docs/evidence/t605-root-verification.json`已证明057→003→017真实到达，含20167→20168一次B1、完整根关闭。它不能被称全部任务成功，也不能据此沿用T605旧“B1即停”的驱动限制。返程预期跨该Zone边界，但实际是否B0/B1、新端口、attempt/public映射必须由当次有序transport、SSE、66核定；沿T615/T639窄handoff证明，不根据静态门推定连接数。

057的resource28历史位置[119,108]只用于有界接近。复用T266/T345当前kind5/id/key/resource28/capability及reported_near≤16校验，选择7..12格可达邻域，不寻NPC阻挡中心。16/17也受生产政策支持，但本次不自动换NPC；目标缺失/歧义即记录实际缺口。途中不得打开已完成NPC251（choice1会写switch10），不得调用任何任务、战斗、拾取、召唤、仓库或普通商店入口。

## 直接复用的实现与需要替换的驱动前置

- 生产：`gateway/pet_revive.py`的9B/9C/9F codec；`pet_revive_service.py`及`pet_revive_session.py`的type4服务、距离/上下文/共锁；`pet_revive_price.py`的有界provider；`pet_revive_intent.py`严格BE→A4；`pet_revive_payment_session.py`的单次写、完整前像、guard重验、timeout恢复、历史收据。`StandaloneBridge._pet_revive_quote`已绑定provider，快照capability已single_revive=true；无需再“接线”。
- UI：`web/pet-revive-ui.js`正常导航入口、service列表/open、`#pet-revive-source`、preview/cancel/confirm、当前/上次operation显示；`live-connection.js`/world dispatcher已经接snapshot/SSE。确认body固定七字段，HTTP金额是回显，不是指定价格；成功只来自权威收据，不凭HTTP200或资产单证。
- 行走/认证/清理：优先复用T639正常canvas pointerup、T615参数化`NAV`和真实movement/entry/transition、attempt/public分离、窄manager0重试与自有连接关闭；将地图集合和**显式四段GATES**扩至023/059/017/003/057。旧helper包含固定地图/任务态/源pin，不能直接继承旧Run并默认适用。保持双native检查和原75来源；raw捕获不含75，沿T639独立wire_update日志+浏览器SSE+计数留证，不再次要求不存在的raw75。
- `test_pet_revive_read_live.py`只复用当前NPC绑定、正常服务选择/打开、来源校验方法；不能原样运行：它固定slot1/1707120701、GP0、六只variant1、槽1/2/3/4/5/19、12move、只读HTTP白名单、禁止9F及历史奖励水位，全部与当前不符。报价应从当前五个死亡源生成预期，affordable=true；不能沿旧六行/余额不足断言。
- `test_pet_revive_payment_offline.py`已有T342十场景实际Chrome离线结论，复用正常DOM操作和收据断言。其SETUP/GUARD/live.post/mock/SSE/seed绝不能进入实服驱动，不重跑该合成矩阵代替实际收费。
- A4资产比较沿`test_pet_revive_scroll_live.py:revived_row`思路从真实原记录构造**离线期望**，将目标槽参数化、去掉8115扣张预期，加入实际GP差额；不调用旧卷轴driver。恢复新67保存比较复用既有口袋重入/T373字段合同，不能把同代A4投影与新entry raw字节机械全等。

T641可直接使用的正常DOM顺序：`[data-panel-target="pet-revive-panel"]`打开面板 → `#pet-revive-list`选择当次`5:<id>` → `#pet-revive-open`查询 → `#pet-revive-source`选择字符串`"1"` → `#pet-revive-cancel`取消 → 重新选择`"1"` → `#pet-revive-confirm`付款。观察`#pet-revive-window`、`#pet-revive-tax`、`#pet-revive-balance`、`#pet-revive-costs`、`#pet-revive-preview`、`#pet-revive-payment-status`；`#pet-revive-close`只是服务窗口关闭，不撤销付款。

实际税读取自`/api/state`顶层`pet_revive_service.service.tax_ratio_raw`，或当前`pet_revive_service` SSE的`state.service.tax_ratio_raw`；对应原9C恰为四字节`9c npc 00 tax`，不可从历史文字/本地默认100读取。报价在同级`pet_revive_service.quotes`，绑定当前source_generation、level、profile、fee及affordable；UI税文本为`服务费率：${tax}%（100% 为基础费用）`。

当前结果读取顶层`pet_revive_operation`，漏事件可按当前UUID查`pet_revive_operations`；SSE为`type=pet_revive_operation`的`operation`，身份要匹配epoch/UUID/slot/source_generation/NPC/resource/tax/service_request_id/revision/fee/gold_before。pending仅表示等待；只有真实扣款BE后目标A4且完整生命周期连续为confirmed。正费时扣款前等余额BE不推进、扣款后同值BE不重复记账；异额/源换代/A4先到或错槽为conflict；单证、静默、断线、超时为unconfirmed，异常需恢复且不重发、不退款。HTTP明确serverRejected且无权威收据仅表示“网关未提交”，不能写成真实服务器拒绝；即使HTTP返回confirmed，也须权威snapshot/SSE与原包核对。

## 有限下一实现及顺序

建议只新增`tests/browser/test_pet_revive_payment_live.py`、`tests/unit/test_pet_revive_payment_live_driver.py`和对应执行任务记录；root另行归档实际report/raw/wire日志/截图/proof。先不改公共生产文件。source digest使用当前集成HEAD/实际loaded gateway及实际依赖闭包，不沿用T345旧hash或T639旧冻结值。

1. **前置与返程**：pin上述T639三材料和全资产；root提供新网关fresh257/retry0/无last_close、PID/loaded commit/独占lease、当前cache/static源一致。正常UI登录选slot2；新66/六67/68/43及技能屏障核T639保存态。按四门正常移动返回057，再绑定当次resource28。建议总240move/1200秒（业务1170秒、关闭预留30秒）、只一次明确resync；不是每段无限重试，遇本人攻击（含零伤害）或资产漂移即止。保持唯一额外纯认证重试的既有窄证明。
2. **正常取消与门禁**：唯一open取得真实9C/tax和当前五报价；槽0无可付选项、口袋1费用和钱包可见。选1→正常cancel，资产/付款POST/9F计数不变；重新选1。余额不足已由T345实际门禁证明，无需耗尽钱包再做一次；新客户端前像拒绝和旧epoch等边界复用既有专项。
3. **唯一付款**：确认按钮只点击一次，唯一UUID、唯一`POST /api/pets/revive/one`、`zone:send:159=1`；严格绑定当前完整source/service/fee/gold。保存本轮真实9C、BE、A4、对应SSE/public receipt、发送计数及时间/entry身份。根审真实BE绝对余额=1719915-fee，再原A4目标slot1；只有完整顺序及来源连续才confirmed。不要用缺少`protocol`诊断事件判失败：生产BE发`gold`，A4沿owner typed事件；独立raw捕获已包含BE/A4可复演，不需改生产捕获。
4. **刷新与恢复**：confirmed后服务关闭可隐藏窗口，硬刷新只GET/SSE，零业务POST、资产及同entry收据仍一致；一次正常同步当前连接，证明旧attempt全关闭、恢复新66/六67/68/43、金币与槽1存活状态保存、其余完整资产保持。旧operation只作prior_session历史，不当新ACK，不重新open/付款、不自动召唤。正常下线。经济不明时保留failed/partial，任何恢复观测都不把旧unconfirmed升级confirmed。
5. **存档选定核验**：先用本次新66/67完成实际重入保存；如需D09的SQL选定字段验收，由root在网关关闭后沿现有`check_pet_management_save.py`/save model的受限SELECT与decoder，单独以当前serial7716523971272904706和**此次**目标/金币绑定。旧T370 model固定slot1角色及旧管理前像不能直接调用。核角色GP、目标口袋槽/原state0/HP/MP/level/XP及其余选定保护字段；不重跑全部数据库、旧任务switch或随机属性调查，不将未映射列/崩溃耐久一并称通过。

真实服务器拒绝目前没有可安全强制的现成前提：不得把90、HTTP4xx、静默或BE单证编造为“服务器拒绝”。正常流程自然拒绝/超时则记录真实结果、不补发；已有余额不足/无报价UI和前像拒绝证据继续复用，真实9F拒绝分支保留未验。

若D09还需实际单证中断，安排为正常闭环成功后的一个独立有限样本，目标改为仍variant1的口袋2；须先把最新已保存前像封存，预计税100另1024GP，总两笔2048GP、GP1717867。沿T636捕获本轮自有连接/真实第一证已应用后切断的方法，切点必须在支付receipt仍pending时，只有BE或只有A4时旧结果unconfirmed、自动恢复读当前真实资产、不重发/退款。BE与A4可能同批到达，未抓到切点便如实记“未实现切点”；不得再复活第三只来反复试，不改变服务规则。此项是明确剩余异常验收，不阻断先完成一次正常玩家入口。

## root需补的实际缺口及验收边界

目前没有必须先查原规则的阻塞。root下一步提供的是新运行证明，之后实际观察017→003反向handoff/current落点、057当前resource28与税、唯一真实9F/BE/A4、刷新恢复后的保存态；不需要预先另跑区域探针或重新验证T639地图视觉。若路线因具体当前碰撞/缺NPC失败，保留全状态并仅针对该未知点修驱动，允许根审已验路线后的明确续跑前像，禁止重放付款。

新驱动专项只测新增四段路由/旧B1假设、实际T639前像、五报价/活槽排除、精确支付预算与取消零POST、BE单证/双证/异常不重发、A4同代与新67保存比较、自有恢复清理；不重复全仓或T342成熟场景。生产只有真实样本暴露具体不一致才给最小修复和相应专项。

本任务没有独有var产物或工作树。后续本里程碑验收/集成时root先归档必要report/raw/截图/复现输入与bundle，核停止使用、补丁等价或实际集成记录、无未提交/独有成果，再清理满足条件的任务worktree/临时本地分支；报告清理结果和保留原因。保留活跃/待验收/用户分支、主集成和main，不推送、不改历史。D09完整等级、真实拒绝、批量及全客户端剩余范围继续保留，不因本次正常收费成功标整体完成。
