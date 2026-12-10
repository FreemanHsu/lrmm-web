# T1162 · 876 单件目标取得与现有流程复用（只读建议）

结论：推荐持有 876 的 slot0 自己取得一件普通 201。当前111没有已证201商店；一次必要普通8593回城，实际落057则直接正常NPC33购买，实际落003才沿attr103进入057。取得确认并完整审查后，独立 prepared876 只消费一次已有材料。此报告未实施驱动、未运行任何游戏/网络/浏览器/SQL/服务操作。793/785与旧槽号均只是历史，root执行前重新取得fresh。

## 路线事实与更短分支

- T790原sale记录：201仅NPC11（059，211/49，两条重复sale）与NPC33（057，97/95）；5910无原sale命中。不能从全局purchase_profiles展示推断111/NPC66有201。当前gateway/shop_session.py POLICY没有NPC11，不能把059作为现成替代入口。原表没有111同图201证明；不临时探商店、猜NPC或跨角色转物。
- 回城目的地不能写死003。T937-942-current-history明确actual01 epoch542→543是114→057[92,109]，普通8593 96→95，之后正常544退出；该次失败仅后续工具守卫，原消费已完成。T1068 route01 fresh750是003，route02 fresh753是057，这两份报告均零return-scroll请求；不能把它们拼成“8593必到003”的证据。
- 因而有限计划：fresh已在057则跳过卷轴；fresh003可直接过门；本次预期fresh111若普通8593可用，正常取消零发后只用1张，真实B0/new66落057直接购买，落003走一门，其他落点保存结果后停止，不自动二次回城/寻找路线。111→113原门不会通向已证201商店，本批不走。8593是本次取得目标的新旅行消耗，不是重演技能9/学习/分配。
- 003出口attr103范围[19,21,179,187]，057 layer101落点[173,177,81,89]，来自T1060已核metadata；执行再核实际metadata/flags、原B0/B1/66/69及完整八宠新入图，不能用旧坐标冒充可达。NPC33[97,95]仅导航hint，交互必须当前唯一实体、相同代次、权威全路径在16格内。

## 最小组合与确切接口

1. root沿已审 `var/t1060_root_runner.py:make_session(base,auth,auth_filter,recovery,a,runtime,lease)` 认证/归属/adopt/exact/正常close；复用后续root封装模式而不是原main预算。`var/t1114_root_runner03.py:build_session(runtime,lease)`展示同父类收紧业务、完成后恢复方式；T1114的slot2/C7/600秒/12段不能继承成新权限。沿 `var/t1091_metadata.py:metadata(...,max_bytes=16*1024*1024)` 显式绑定，有界metadata读取保留。root为新目的重新冻结source/runtime/lease和dispatch guard。
2. `OwnedSession.select_owned_character(0,'arlen1707')`、`snapshot(label,state=None)`、`write(path,expected,action,*,fresh=False)`、`click(...)`、`wait(predicate,timeout=40)`、`close()`原样组合。root守卫在arm前与dispatch时均核实际源/owner/预算；cancel/logout精确归属与异常cleanup沿已有root。不要复制登录或恢复堆栈。
3. 只复用回城有限段：`test_return_scroll_live.after_source(item)`、`proofs(rows,entry,destination_epoch,item)`、`check_counts(before,current)`；`test_owner_weaken_live.return_receipt(before,after,item,rid,proof)`已是arlen身份核验（固定slot1），可直接用于freshslot1。正常UI袋槽→`#inventory-use-return-scroll`→取消→重新预览→`#return-scroll-confirm`，完整expected八字段绑定；用原B0/66/68与可选源85，不强造必有85。勿调用两个旧run或owner_weaken_assets.check，它们分别锁slot2六宠或旧三活动宠/学习9前件。
4. 导航复用 `test_map113_live.Flow.walk(*,gate=False,goal=None,limit=32)`/PLAN，当前 `npc300_guidance_flow.Npc300GuidanceFlow.cross_gate()`提供metadata、计划交接及原证调用模板；只取003→057段。原Npc300类的initialize/check/run绑定NPC300业务计数/quest、仅fresh无业务，不能在return之后直接整类运行；最小参数化gate/check/boundary或薄组合复用walk，保留原移动/碰撞/不重发逻辑。`entry_proof(rows,state,character_profile='slot0-pocket8',roster_baseline=...,roster_baseline_epoch=...)` 和 `transition_proof(before,after,arrival,character_profile,... )`复用完整66/八67/68/43与roster锁，不产生另一套入图模型。
5. 购买复用 `test_equipment_enchant_live.Flow.open_shop(item,label,*,quantity=1)`、`buy(item,prior_quote,prior_row,*,label=None)`、`close_shop()`、`cancel(...)`、`result(...)`、`prove(...)`；`reviewed_quote(catalog,201,quantity=1)`已有NPC33/tax100/单价<=2500界限。`OwnedSession.approach(resource,fallback_cell,check,*,limit=12)`负责真实正常靠近，不远程开店。一次首读9C/关店、一次重开逐字段同报价/同row、单件预览取消零发、一次9D、85+BE双证、新首空槽八字段普通201、关店。余额fresh>=报价且至少一个空槽；不足即停，不调用fund/open_bank/取款。
6. 取得阶段结束保存完整快照+raw/source SHA，root核后作为下一个独立prepared876基线；可正常close后新fresh复核，避免取得失败后重复买。prepared876只正常背包选择当前876与已取得201、取消零POST、一次C3、实际材料85/C4成功/目标85三证、hardreload零业务、一次完成态resync和normalclose。沿现Flow.enchant/result/prove/recover中的有限部分，但必须下述参数化，不能直接调用旧run/enchant/recover。

## 必须改掉的旧驱动假设（仅建议，未实现）

- Flow.check锁057/slot2名字、六宠、空主人装备；本次改显式slot0/arlen1707/type0/Lv200、八口袋、无active、唯一owner、真实原装备及九timer保持。map由阶段允许111→003/057→057，非预期切图停止。Flow.snap旧assets精确duration不能代替有限timer guard。
- Flow.run默认买201+875、银行/取款3M、二登录；全部不能调用。只买201一次；不购876/875，不补SP/学习/召回。Flow.recover后半段硬编码slot2重登，需root既有完成态恢复/正常退出接管，不能带入旧二登录预算。
- Flow.enchant的旧 `enchant_capability==PROFILE`（875）、option1与材料清槽均过时。本次通过当前 capabilities 精确选择876 profile(option2/level1/randomfalse)，target201普通八字段，材料完整count N→N-1（1才清槽，历史10不可冒充fresh）。未改此函数便不能调用。result2/3/4、缺证、未知/拒绝立即停，恢复不得补ACK。GP在强化阶段不扣、不穿戴201、不声称实际攻击收益。
- 原raw_rows只按epoch筛选；新有限组合复用已有 `quickbar_member_item_flow.packet_rows` 与 `test_pet_target_live.snapshot_rx_prefix(s, rows)` 严格冻结快照时界，offset在before snapshot前，保存全部原包。不做payload/time广义去重；目录9C使用既有双捕获的已证精确条件或收据计数，不为新批放宽BE/85/C4。

## 可冻结的有限预算（建议值，不是保证到达或现存授权）

|阶段|业务上限|移动段/秒上限|
|---|---|---|
|取得201|普通8593最多1；003门最多1；NPC33目录open/close各2；buy201×1；其余购买/银行/技能为0|总72段/900秒：003门至多60段，NPC33总approach至多12段；两次开店共享这个总approach预算，不各加12。回城直达057则最多12段。|
|prepared876|一次C3（消耗1×876）；取消/刷新0POST；resync最多1；正常logout1|0移动；业务600秒+正常cleanup120秒（新root合同应明确冻结）。|

取得单价/总GP支出<=2500，tax100且唯一kind2/201当次9C；不把item.price5000再乘ratio计算或重复加税。8593消耗一张单列，不折算GP、不购买替代。旧140段/1800秒NPC300总旅程仅历史外上限，不自动继承。60门段/72总段是保守有限提案，现坐标和动态路线未实测；达不到即停，无加预算重试。若root选择更紧可直接收紧。

## 全资产与九timer守卫

`tree_handoff_flow.asset_observation(initial,previous,state)`可作为共用核对：全部decoded主人/技能/SP/任务/背包与装备、八宠全120B/hash；同entry原raw完全相同，跨entry仅既有96..99例外并保存before/after/offsets。来源 `test_self_effect_family_live.EXISTING_TIMERS` 恰允许pocket940/1411/1412/1050/4225/1051以及equipment9315/9001/9485；实际九条必须fresh逐条锁身份/槽/起始值，非增且elapsed+5界，未知timer/归零/复涨停止。不是任意duration豁免。

该helper默认库存位置与数量全等，因此合法交易先有真实收据/原包后，仅在比较副本归一：(a)8593源恰-1；(b)首空201普通记录新增、GP恰报价减少；(c)独立876恰-1及201 option2/level1。原snapshots/原120B和逐字段差异始终保留；禁止修改原report或伪造原包。每阶段检查initial/previous/current，全部非目标资产严格；主人HP/MP仅原有被动非降界，宠物stats全等，不洗白既存vital保存债务。新entry必须独立原包重建，不拿归一化比较充当ACK/保存证明。helper自身最大1800秒，本提案分段窗口均在内，恢复也需纳入有限窗口。

## NPC33证据与执行前最小缺项

原N0033.sct `33 武器装备商人 9 5 0 2 5`，menu_type2、买@卖；SHA fef794927b62c92f6ea4874f9343d04d2ea5a4257bf3c37c370f582feade10cb。T798原BuyItem/MakeNew/AddMyPocketItem窗口080c9afe..080c9bef、080c8510..080c8649、08064dd0..08064eb5、080a3ff0..080a41c1，证明普通201五aux零、count1、新首空槽；网络无serial，不冒称隐藏字段保存。T792历史当前NPC33/type2/map57/97,95/sell_type2/sell_ratio50与sale_type2/201/buy_ratio50核同；T802实际epoch418 NPC33 slot7/tax100/2500、普通201×1及85/BE、恢复已验。目录slot7和实体5:8绝不能写死。

已有原证、历史配置、当前POLICY/普通profile足够继续现入口，无需为此新查所有商店或重做数学。必须新核的是：root当前部署/source（含876可信配置已核且加载）、fresh角色归属/全资产、8593当前完整源及能力/真实回城结果、NPC33真实实体/本次9C唯一201/税率报价与余额/容量。若root需要独立当前静态配置复核，只需NPC33七数值(type,birth_zone_idx/x/y,sell_type,sell_ratio及idx)与sale(npc_idx,sale_type,sale_idx,buy_ratio)；201/876/5910完整字段由T1161既有配置核对覆盖，不再开新查询。本报告未做查询、没认定部署值仍与历史相同。

交付边界：只读定位使用了两次不存在路径/glob（test_skill_learning_live/test_owner_skill_target_live和t1068 README）；均只读、后以rg定位实际文件，无执行尝试或产品失败。当前路线/900秒预算可执行性仍需rootfresh合法路径验证，不能声称取得或876实服成功。
