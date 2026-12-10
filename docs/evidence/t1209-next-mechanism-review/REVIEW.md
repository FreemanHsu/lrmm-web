# T1209 · 8114 最小依赖与下一候选（有限只读）

结论：8114「勇士的旧手册」是原版合法 type8 合成辅助材料，但本版本正常取得路径仍无可确认来源。当前 root 已验 810 恢复快照也没有8114。**仅隔离8114实际流程；不增加一次SQL、不扩大掉落逆向、不用8115替代。** 以下配置SELECT只是未来设计存档，root已明确延后，不构成执行授权。本批不改变公共代码、概率、GM/数据库、服务或任何游戏资产。

建议下一明确任务优先对已有普通1018「宠物共鸣阶升级药水」核原子协议、目标资格、结果及随机消费顺序；1027祝福分支排除。本报告不声称1018已具备可执行合同，也不启动实际施用。

## 1. 已闭合与尚缺的最小环节

|环节|本批可确认|仍缺/处置|
|---|---|---|
|原材料身份|原s_item完整50字段（49数值）8114，type8/equip_type1；唯一效果9/3/110|不能据旧静态表声称当前部署核同|
|原效果与消费|T1155/T1179已核C1/A0材料槽、系数+10分支、实际85消费和非原子边界|不重做全域概率，不把C2显示率乘1.1，不以A3补85|
|当前合法持有|T1201 prepared01的refined_recovered，epoch810完整pocket无8114|不是新的fresh登录；无材料就停止实际路径|
|普通NPC来源|原sale表1792个10字节记录，无8114有效行|不能指定NPC、价格或普通购买；当前sale未查询|
|脚本/其它来源|本批固定原目录125 Lua全部静态解析、三张来源表有限检索未见直接8114|不能推出全游戏不存在动态/间接来源，停止本轮研究|
|现产品|无材料80/80已实际验收；尚无完整材料身份与85收据链|若未来取得前件闭合，才追加单普通8114有限支线|

另一独立前件：当前slot0的装备仍存在，现合成门要求主人/相关宠物空装备；合法双源宠、异性、存活、原配方、技巧完整44、税100及当前宠记录也必须重新核。T668已消费的历史双宠不可重用。本批不建议为取证自动脱装、换角色、采购或合成。

## 2. 原配置与可复用的只读工具

8114原item行offset **420462**，effects行offset **183157**；原完整行及raw在 `candidate-rows.json`，与T1155的原行逐项核同。非零数值仅idx8114、type8、equip_type1、ech_type0=9、ech_typenum0=3、ech_x0=110、restrict_type262；price/maxCnt/require*/duration*/make_synergy*等其余数值全部0。原maxCnt0意味着有限普通单件count1，不是零库存；price0不证明任何免费出售资格。

复用 `tools/owned_console_query.py:run_fixed_query` 的exact allowlist、owned console、既有credential loader和源指纹格式；不新建SSH/认证/SQL参数接口。`check_enchant_configuration.py`提供49数值+item_count+effect_count+type/subtype/value的54列模式，但其classify_rows固定三item，不能直接套8114单行；若未来恢复此依赖，最小独立 `check_synthesis_material_configuration.py` 更清晰，保持875/876/877工具行为不变。

`future-fixed-query.sql`固定唯一8114、54列、LIMIT2；`dependency-facts.json`列出精确字段与期望尾五项 **[1,1,9,3,110]**。严格真int，完整49数值逐项核同，缺行/重复行/额外effect/NULL→-1/第二行一律拒；effect LIMIT1仅取值，count必须1，不能掩盖额外effect。查询设计文件没有执行过。未来报告至少需独立 `item_configuration_matched`、原/当前来源SHA、完整expected/actual、console退出和query SHA；匹配不等于可取得或已部署/施用。

`check_enchant_shop_configuration.py`可复用固定NPC+sale numeric查询形状；`check_npc_sale_configuration.py`实际仅查既定NPC与item，不能因名字当成8114 sale证据。若以后正常来源证据出现，可只核固定sale_idx8114的总数和全部有界 `(npc_idx,sale_type,sale_idx,buy_ratio)`，超过上限拒绝；零行只表示无该sale。再冻结确切NPC配置、正常入口和fresh9C。当前不安排此查询。

普通购买可复用现catalog/UUID/85+BE模型与可信provider，但 `ordinary_purchase_profile(8114)`未开放；`purchase_quote`零价仅准311/319。因此8114原price0和普通生成字段不能直接绕过现门，更不能造一条NPC售卖记录。只有实际合法来源闭合后才评估是否需要新的购买profile；非商店来源不可套买货收据。

## 3. 本批新增来源边界

只读原镜像 `/Users/jun/Documents/lrmm/server-test/run/root-read.raw`，未运行原Lua/服务端、未读取账号/存档/凭据。未计算或声称整镜像SHA；每个业务文件独立SHA。

- `source_probe.py`：固定 `root/mm2/server/zs1/script`，125个.lua，共4,816,401字节。Lua5.1逐prototype解析数字常量与字符串；源码精确数字边界检索。全部解析，零错误，零8114直接引用。每文件SHA/完整范围见source-probe.json。这补足T1155旧临时脚本目录空缺，但不证明间接计算/外部表引用不存在。
- 原 `s_npc_sale.MYD` SHA `21829745513dab0aa02983073a61915701920f33cd9efac39180817374d5b9bc`；原10字节记录1792个，valid marker255且item8114为零，复核T1155结论。它不证明当前运行sale表一样。
- `drop_probe.py`仅原 `s_mobitem.MYD` 62,684B、`s_event_drop.MYD` 19,942B、`s_ItemBox.MYD`596B；ASCII8114、LE u16/u32字节均无命中，各frm/MYD SHA见drop-probe.json。这里是有限直接编码检索，不冒称通用MyISAM全表语义解码或全部奖励机制穷举。没有继续扩表、怪物或地图逆向。
- 原table四SHA重新核同T011/T1155，再读取确切8114与七个当前已持有候选行；不从名字猜实际机制。8115原type4/equip_type5且唯一6/11/0，客户端与服务器type8门均拒，T1179结论保持。

## 4. 如果以后8114前件恢复，最小产品增量

沿现family，不新建驱动栈。C1 `synthesis_query_request`与A0 `synthesis_execute_request`当前固定尾80/80；仅追加null或完整8字段普通8114×1，固定线槽 `[material_slot,80]`。服务器可信profile控制type/effect，HTTP不接任意概率或任意type8。

query pending/result、execution candidate、请求ID、最终write guard必须共同绑定双宠/代次、完整材料前像、服务NPC/税、epoch/stream；材料改变即使双宠未改也废弃旧C2。C2无材料echo，不能借旧无材料结果。原session `_pet_synthesis_assets`全inventory冻结；需限定唯一85源槽删除，其余完整库存继续严格保护。纯intent现仅宠结果→BE→A3，需把实际材料85纳入合法阶段，成功或随机失败都不得缺它；部分、错序、错源、断线/新68不能补ACK或重发。

正常页面加一个可选材料入口，预览实际C2/GP/材料消费与失败风险；取消零POST，唯一A0，任一结果即止。第一批不加第二材料、3315、同类型组合、同性、保护或其它type8效果。离线可做模型/session/UI，但当前不建议先完成不可实际取得的整条产品链。

## 5. 下一候选1018的精确交接

已读root验收的 `var/t1201-prepared01/report.json`，唯一 `refined_recovered`/epoch810：袋14为 `{slot:14,item:1018,count:94,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}`；依赖报告SHA在dependency-facts.json。本批不独立重审877全部原包，也不把历史810快照当下一操作fresh资格。

原 `s_item.MYD` offset **130935** 的1018完整50字段在candidate-rows.json：名称「宠物共鸣阶升级药水」、type4、equip_type7、maxCnt999、price1000000、restrict_type2，其余数值0，原 `s_ItemEffectiveData`定向匹配未见行。对照1027offset132183、restrict326，当前袋13×87，但下一批明确排除祝福分支。**不能从equip_type7/名字推断opcode、随机成功率、所耗数量、目标槽、是否销毁或增阶上限。**

下一T1213建议只核：原客户端正常选择/目标域及服务器对应分派；当前八宠中哪个具备资格（已满阶或装备限制不得猜）；准确请求形状；目标成功/失败/拒绝包与材料消费时序、任何非原子边界；现投影需要哪些字段/收据/共享锁。冻结一普通1018、一合法自有目标的最小合同后，再决定有限实现与当前配置核验。已有材料解决取得依赖，不等于必须消耗或保证成功。禁止本批展开1027、强化云3746或经验徽章4515等新机制。

## 6. 产物与验证

三个固定原源probe与facts.py均纯离线；source、drop、candidate、facts日志保留，drop01为ASCII首轮、drop02追加LE直接编码检测。没有产品测试失败/实服尝试。本地探索时把report键误当snapshots、owner_pets的两次读取错误和一次不存在glob已记录inspection-notes.txt，改用实际steps/world.inventory；不属于产品回归。入口脚本、证据/产品源码、当前报告依赖均在input-sha256.json；本目录产物sha256.json不含自身。未调用任何网络、SQL、浏览器、服务、凭据或公共写操作。完成停止。
