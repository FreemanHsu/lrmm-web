# T1412 · slot0 原客户端对照的有限复用契约

可直接复用现PetUI、OwnedSession.write/close、PetLifecycle/PetSummon/PetRecall及positive_lifecycle，不需要新认证或通用驱动。三次业务必须另由root封闭每槽一次预算与全资产回调；旧树handoff无active门、positive18固定角色/次数门都不能删除或冒用。最小拼接片段见CALL_CONTRACT.md，现函数精确签名/行号/文件和函数SHA见dependencies.json。本任务没有操作游戏或原客户端。

## fresh选择与最小操作范围

最后845实际原件step为refined_before_close，不是新fresh：057/arlen1707/Lv200，owner budget5/free0、GP4144069835；8只均口袋。**543有三只**，历史袋0/1/2分别不同完整原120B/生命/时长，不能按resource查到第一只就任取。应以已审845袋0的完整身份/原字段映射锁定本次543，fresh核同才绑定active0；2035/2034历史袋6/7分别active1/2。完整历史原像保存在historical845.json，不是可执行参数或现服断言。

root初始实际完整66/8×67/68/43/44/4A/46及全部资产核同后，正常UI逐只summon到0、1、2；不移动/施法/用药/学习/购买/宠物重排或resync。每次完整expected_source+epoch、empty target由正常UI和最终root dispatch重复核。三个结果全部已证再正常退出；原Windows样本由root另持唯一权操作。本任务不要求为了制造MP降低而施法/治疗或重演旧技能。

native结束正常关闭后，web另fresh先完成跨entry原包和全非vital资产审计，再正常逐只召回。回收目的袋必须每步动态首空；按0→1→2顺序在原845位置保持时应回袋0→6→7，但只能由实际首空/53→8E→67确认，不向协议指定袋或靠期待替代。

## 原样可用与不可直接套用

|现函数|可用部分与边界|
|---|---|
|quickbar_member_item_flow.packet_rows(raw,offset,end)|有界8MiB且完整NDJSON行；initial offset在首66之前，保留早期BC与最终尾包，不按payload去重|
|snapshot_rx_prefix(s,rows)|严格当前epoch、有序有限clock、<=snapshot截止；正向interval严格(before,after]，不能漏snapshot到click的gap|
|preparation_lifecycle(s,rows)|从实际66后67及已有8F/53/8E/BC/BD重建，全roster/revision必须与snapshot等；不手工seed或造67|
|positive_lifecycle(before,after,body,rid,life,rows,*,summon,pocket_slot=5,active_slot=0)|明确支持active0..2。summon原8F后目标BC；BC/BD按实际重放；recall原53→8E→新67。完整receipt/roster/revision及唯一8D或8C计数，不补ACK。结果rejected也可能正常返回，root须明确只在confirmed后下一步|
|test_map113_live.current(s,gates={'057':None},character='arlen1707')、party_motion(s)|身份/碰撞/完整party motion可用；root另核slot0、Lv200、原地、所有锁和固定8只。76有时无position_valid键，party_motion已处理；不要伪造坐标/旗标|
|npc300_recall_preparation.owner_packets(player,rows,evidence)|原BC03/BD03完整14stats重放；只允许HP/MP单调增加，非vital/free_points/budget必须保持；返回完整owner结果供逐字段比对|
|test_map113_live.assets(world) 或 full_assets(world)|完整inventory/skills/SP/quests/44/technique与14stats基础投影；**stable_assets本身排除owner budget/entity/cell**，root必须补独立精确核，不能以投影相同声称预算相同|
|refined_entry_proof(rows,state)|仅fresh和全部回袋后可直接用于8袋完整entry；内部refined_current/roster_records禁止active，不能删此门拿去核native后3active|
|pet_equipment_flow.lifecycle(s,rows)|已有更完整4E/4C/3D/4B/口袋BC重放，可作独立当前roster核；positive_lifecycle的interval仍不接这些新事件，遇到它们须停止保留，不能静默遗漏或认为已由旧证明覆盖|

positive_once在非other模式每path仅一次；other模式最多2次且active仅0/1。positive_budget、positive_scope、positive_run/positive_resync都绑定旧slot2/278/其它业务，不调用。npc300_recall_preparation.current/interval还固定003、180秒、召回前原地址及非源stat规则；不直接套到057三召唤。active_scope固定111..114，active_assets又只容原543袋0→active0，check_active_assets依赖旧PET19标签；不要更改其旧语义以适应本次。

## 原始地址、完整宠物字段与全资产回调

8F转换后的PetView继续保留收到的口袋origin；_rows仅在origin地址=current地址时提供顶层record_hex。因而新active未必有顶层record_hex，不能强行要求origin变成0:slot或调用仅接受stored的validate_pet。用origin_bytes验证原120B/hash，以真实PetLifecycle转换验证新current；保留两者。每笔实际派发前完整来源/代次、转换后新generation、所有非目标origin/代次、完整8只roster均必须独立核。

positive_lifecycle证明的是实际投影一致，不是所有资产变化合法：root必须另保护resource/name/level/sex/variant/record91/experience/base/next、equipment items/slots、未参与宠原origin及完整非vital字段。目标BC的全部14stats/synergy来自实际原包而非预填；其它active若出现非vital/synergy改动而当前合同未审，保留具体原包并停止，不凭“协同”放行。

owner全14stats按owner_packets实际解释，free_points/budget（当前历史5）和cell原地另核；GP/XP/SP/技能/完整44/quests、全bag/equipment/经济一律保护。最新六张201与9003/9004共鸣25不能被老模型归一化掉。效果使用现skill_effects.skill_effects、reset_skill_effect_state、apply_skill_effect_snapshot、reduce_skill_effects按实际66 trailer/45重放，owner kind3/entity只能当前新66认领；未知owner45/效果变化先停止，不从完整资产投影中遗漏。

EXISTING_TIMERS及npc300_recall_preparation.TIMERS给出精确九个可递减地址：袋0/940、3/1411、4/1412、7/1050、8/4225、12/1051；装备1/9315、3/9001、11/9485。按真实elapsed、previous单调与fresh累计上界核，所有八字段仅在比较副本中归一化已证duration。845还有袋11/3746、16/4515、17/3709虽duration非零却不在此九timer门，必须保持。543三3709只接受真实8F/8E/new67时长与正数/单调/有界证据；不新加统一时效豁免。

tree_handoff_flow.asset_observation保持no-active原门，可用于无active的适用短窗口；不能删除宠集合或填假无active快照来通过。845→新fresh的跨度不能伪改bridge_ms去满足1800秒门，应沿root现有已审跨entry前像比较，使用实际entry/原记录和合法时效边界。跨entry原96..99仅沿T373/T530；活动current HPMP变化及真实转换后的新67必须与实际BC/BD/current view对应，不能只拿旧origin原67当最后生命。

## owner协同/预算：已证什么，未知什么

有限补核T928 actual01 epoch531：当时已有2035/2034，再召543；准确before→result原包仅78、8F、BC00、BD00、BD00，无BC03/BD03/45，owner完整14stats和budget5前后相同。原行号/时界/原包及gear存owner-passive-evidence.json。这个样本的9003/9004均194:24，当前845为194:25；也没有覆盖本次从零active先543、再2035、再2034三个阶段。

所以当前证据**不证明本次owner非vital/budget必变，也不证明必不变**。T1070原条件仅表明原race543=0、2035=7、2034=6导致不同组的条件性分支，未查当前服务种族配置，不能据此猜共鸣25阈值或豁免主人变化。已有严格owner_packets能核实际BC03/BD03并在非vital/free/budget变化时停；原45要单独解析与owner effect完整表比较。若本次出现任何这类变化，由root保留并停止，不自动归因产品缺陷或正常收益。

## 活动HPMP欠项及样本界限

T1212已证正常退出重登也可回退：744/746末MP750/731→新entry首BC712/712→最后BC/首67为712/1083→自然BD731。T1007原selected-save在646记录2035/2034 MP731；650公开fresh731、652fresh712，历史真实原件已定向读取。不能把后来的自然BD回731当保存通过。

native后web fresh须保留首66前BC、完整67、之后所有BC/BD及上次最后有效原包尾，而非只比较两个UI snapshot。跨entry生命差异独立记录，current非vital/身份/资产严格；本次测量若只原Windows也重现低值，只缩小客户端差异，不直接证明服务同次load-input/clamp根因或修复。原正常退出不等于保存ACK，口袋召回clamp不是入图回退的解释。

本任务仅本仓库定向文本/JSON/AST与历史531窗口核对，未import或运行驱动/模型入口，无游戏/SQL/UI/网络/凭据/服务操作。dependencies.json给必要纯函数和源码SHA，历史原件未改；没有新产品、generic驱动或测试替身。到此停止，实际权限与最小新root闭合守卫仍只归root。
