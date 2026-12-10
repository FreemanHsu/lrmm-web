# T1146 · 正常口袋装备脱下有限流程

基线 `5a1147a6`，独立树 `t1146/lrmm-web`、分支 `codex/t1146-pet-unequip-flow`。按 [T1142](T1142-pet-unequip-shared-contract.md) 扩展既有 `tests/browser/pet_equipment_flow.py`，只新增对应卸装测试与本文。没有新CLI、认证、租约、transport、浏览器创建、资产比较状态机或退出栈；没有实服、网络、HTTP、SQL、服务、共享缓存及主库操作。T1137已验穿装不重放。

## 固定接口与职责

`unequip_selection(state)`返回七字段API请求去掉request_id的六字段前像：epoch、entry_generation、pocket_slot、equipment_slot、expected_pet、expected_bag_slot。复用`current`核fresh slot0/arlen1707/type0/Lv200/map111、完整八口袋无活动宠、权威静止及原origin证据。再核当前可信能力、pocket5/resource1318/Lv200/variant0/HP>0/equipment0当前3709与正actual duration、三槽双零与闭槽/依赖约束。背包目的地动态取0..79当前首空，不固定9或23，不整理/购买/设置前件。67不含aux，本模块不猜源隐藏字段。

`unequip_receipt_proof(before,after,request,raw_rows,events)`校唯一正常七字段请求、同epoch/entry、唯一send77计数及完整四段。返回`receipt/raw_packets/sse_bindings/final_sse/ordered_raw_verified/absolute_rx_sequences_evidence/send_4D_evidence/raw_outbound_4D_captured=False/wire_transaction_id=False`。

原包使用既有`packet_rows`与严格`snapshot_rx_prefix`，只到当前快照，重复行不合并。实际顺序必须85首空完整返还→actor15 BC→所选4C(storage1/slot5/equipment0/reason0)→第二份actor15 BC，任何缺段/错序/多余目标BC不能成功。85完整八字段作为权威实际返回，核item3709/count1/冻结duration，允许非零aux；真实隐藏字段是否与T1137来源相同另由root资产回调比较。

纯模型使用当前集成`PetUnequipIntent`，完整public逐字段核同；两BC即使字节相同也分别记录。全原包用真实PetLifecycle重放，合法非目标宠变化计入各段完整owner SSE。绝对序号来自实际四份收据，三份owner事件再逐一绑定真实sequence/received_ms/完整pets；85绑定精确首空inventory_delta、显式before=null/完整item和后续进度顺序。原包本地ordinal只供重放，不冒充绝对RX序号；未捕获出站4D字节，发送证据仅精确guarded POST和send77=1。

`run_unequip(owned,raw_path,raw_offset)`返回完成恢复后的before_close状态。复用原OwnedSession、current/entry_proof/lifecycle、TAP/UNTAP和已有单次guard。TAP仍共用有界4096条、epoch/stream绑定及原callback归还规则，只观察原三种业务SSE，不捕获auth/token。

root必须提供`owned.pet_unequip_boundary(stage,before,after)`，严格返回True；八stage为fresh、cancelled、before_confirm、confirmed、reloaded、before_resync、recovered、before_close，对应快照`pet_unequip_<stage>`，另保存`pet_unequip_result`。root负责当前角色/租约/最终dispatch守卫、完整非目标资产、九timer、源隐藏字段对照、目标统计/原67差异、恢复与正常/失败cleanup所有权。本模块不复制这些资产规则。

## 唯一动作与报告

600秒、零移动/NPC/购买/召唤/召回/技能；正常背包组件source=`5:0`，预览→取消零POST→再选→唯一`/api/pets/equipment/unequip`→四段证明→硬刷新零POST→唯一完成后`/api/resync`→新完整66/八67/68/43/44/4A/46→before_close交root。未知、partial、rejected、跨entry、proof失败不重发、不主动resync，自动恢复和cleanup另由root掌握。

`budget(state,*,equipped=False,unequipped=False)`只增加互斥真bool扩展；两者不可同时true，4F/send79或4D/send77各最多唯一，None heartbeat仍独立有界24。原`run`、三证`receipt_proof`与selection/current/entry重放不改。

report新字段全部`pet_unequip_`前缀：started、fresh_raw、cancel_zero_POST、body、events、proof、hard_reload_zero_POST、recovery_raw、observed。共用`normal_logout_owned_by_root=True`、`selected_sql_verified=False`明确边界。`EXTRA`补新task/test/共同合同与模型/codec；原gateway/web全量指纹及具体browser依赖保持。

## 有限离线验证

新fixture只读T1137 actual01中的`pet_equipment_recovered`原789及对应完整原包/68，明确所有脱下、SSE、计数增量和新恢复均为synthetic。旧恢复编码仅在测试内复用，不写产品原67；目标synergy合成23且两BC完全同字节，用于检验去重/序号错误。历史789不是新操作依据。

- `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_pet_unequip_flow.py' -v`：新11项首轮通过，原`var/t1146/unit-01.log`保留。
- 之后仅收紧返还SSE必须显式带`before:null`，对应缺字段反例加入既有case。
- `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -m unittest test_pet_equipment_flow test_pet_unequip_flow -v`：23项通过（原12+新11），`var/t1146/adjacent-01.log`。原包装器的实际Node离线回调测试仍通过；未启动浏览器/网关。
- 覆盖动态首空、来源/能力/闭槽/未知依赖、四段/两同值BC/非零aux、非目标投影、缺85/错序/重复/错源/错duration/错reason、伪SSE/新entry、取消/刷新预算、未知不恢复/不重发、600秒停止及正常交root退出。

没有失败日志被覆盖；本批两轮均通过。`var/t1146/sha256.json`记录最终源、依赖、归档fixture与两份日志指纹，`unchanged-01.json`核原run/三证/selection/current/entry等AST及原TAP字面量不变。仅有限提交后停止待root审查、顺序集成和后续独占实服授权。未验证真实4D/费用资产结果、SQL保存、Windows、收益或其它物品。
