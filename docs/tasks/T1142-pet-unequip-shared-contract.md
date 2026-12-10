# T1142 · 口袋宠物普通装备脱下公共合同

共同基线为本合同提交（父5ff670c1及T1137实际证据）。T1140原证见evidence/t1140-unequip-review；T1137实际788/789/790已完成一件普通3709→口袋5/1318装备0，唯一4F不再重放。此合同新增正常脱下4D，未实现或实服。root公共接口/集成/正常页面/验收；T1143模型+最小codec、T1144同owner会话、T1145独立正常组件。各自独立codex树、明确归属，无网络/SQL/浏览器/实服/服务/共享缓存权限。现有Astra/high上下文继续；新上下文显式同配置。

必读CURRENT、CONTRACTS有效头、FEATURES双队列/D11、T1140完整REVIEW/source-evidence、T1129合同及实际模型/会话/组件、T1137真实原包/有限根审。不要读全部历史日志。实际适用AGENTS照常读取。原动作/普通穿装行为不得退化；不得重构所有经济owner或扩其它物品/堆叠/交换/活动宠脱下。

## 原证与有限准入

原请求恰 `4D pocket:u8 equipment:u8`，无背包目标、物品或事务号。服务器普通maxCnt0当前分支选择0..79首个空背包；不能假定回原袋23。原成功发送队列恰 **85 → 口袋BC → 4C → 口袋BC**。两BC即使字节相同也必须分别保存，不去重。4C严格 `storage1/pocket/equipment/reason0`；前一个BC时client当前装备尚在，4C只清装备，第二BC才完成。本批无金币费用，不预测属性收益。

只允许当前可信3709/maxCnt0/profile49字段核同，目标完整current口袋、variant0/stats_current/HP>0、开放且占用的所选槽，item3709、duration正u32。脱下原分支没有穿装require_level门，不错误沿用。其它开放槽仅空槽或当前可信3709；未知配置/潜在更高equip_part0依赖拒绝，不把未知当没有依赖。全背包必须完整且有首空；empty双字段约束和畸形容量须校验。完整owner归属/权威静止/共享锁沿原会话。

67只公开已装item/duration，没有四aux。**产品准入不要求曾在网页穿装的历史收据**，不假称知道隐藏旧字段。实际85返回完整八字段按原parser合法范围接收，严格核首空地址/item3709/count1/冻结源actual duration；aux原值作为权威actual_return记录，不预测0、不声称从67证明其原样保存。首次root验收另用T1137已知普通源逐字段核0，属于该次证据。T1140作者已按原证确认这种边界无具体阻碍。时长尚无额外容差证据，严格源actual duration，不用配置600换算或凭空允许计时偏差。

4B(kind2,code2/255)仅在没有成功证据且资产未变时为rejected；客户端认识的code1但当前服务分支未证，按unconfirmed。其它kind/code、超时/缺包为unconfirmed；部分证据后4B/乱序/错槽/额外库存或经济变化conflict。AddMyPocketItem失败仍可能继续4C/BC的原非原子路径不得伪造返还、自动补偿或重发。新67/68不能补旧ACK。被动BC→4C没有85及第二BC，不是脱下确认。

## 公开API与收据（覆盖T1129的共同owner事件范围，旧4F形状不变）

POST `/api/pets/equipment/unequip` 精确七字段：
`{epoch,entry_generation,request_id,pocket_slot,equipment_slot,expected_pet,expected_bag_slot}`。
expected_pet完整当前公开行；expected_bag_slot是UI观察到的服务器首空地址，仅作写前竞争守卫，不编码到4D、不是玩家任意选目的地。后端最终guard重新核首空相同，完整inventory/gold/pet集合仍在服务器内部冻结。全部整型严格有界、UUID/id沿现协议、未知字段拒绝。

新增状态 `pet_unequip_capabilities:{items:{'3709':{item:3709,profile_id,source_count:1,duration_type:1}}}`、`pet_unequip_operation`、`pet_unequip_operations`。旧 `pet_equipment_capabilities`形状保持。两个方向**共用当前pet_equipment owner/pending/requests/uncertain/reservation及同一256ID空间**，不另造可绕过共享锁的owner。现operation/history内部可容纳两kind；旧operation/operations getter只返回kind pet_equipment，新getter只返回pet_equipment_unequip；缺匹配为null/[]。最后同角色历史仍只为最后owner结果，不制造其它历史。reset/owner换代处理保持。

SSE复用 `pet_equipment_operation`，operation允许两kind；旧4F组件只接自己kind，正常全状态旧数组已经过滤，不能因混合数组丢旧收据。新组件同样只接自身kind。LiveConnection现event入口仍由root检查。HTTP返回当前方向完整收据。公共纯模型精确字段：
```
{kind:'pet_equipment_unequip',request_id,epoch,entry_generation,
 pocket_slot,equipment_slot,source_generation,profile_id,
 expected_pet,expected_bag_slot,item,duration,status,
 inventory_observed,stats_before_observed,removal_observed,stats_after_observed,
 partial_observed,hidden_source_fields_verified:false,
 observations:{inventory:null|{sequence,item:<actual完整八字段>},
 stats_before:null|{sequence,stats:[14],synergy},
 removal:null|{sequence,storage,slot,equipment_slot,reason},
 stats_after:null|{sequence,stats:[14],synergy},
 rejection:null|{sequence,kind,code}}}
```
同entry无prior_session，恢复历史附true。status沿pending/confirmed/rejected/conflict/unconfirmed；partial为已有任一成功证据且非confirmed。四段必须严格递增sequence、同源generation/origin；两BC均实际观察，不推导。hidden_source_fields_verified恒false，即使返回aux全0也不能单凭67声称原值保存。完整before/after与输入深副本、终态不可降级、旧epoch/sequence先隔离。

## T1143 模型/codec归属

仅 `gateway/pet_unequip_intent.py`、`tests/unit/test_pet_unequip_intent.py`、`gateway/pet_equipment.py`新增最小unequip_request、相应原codec test、`docs/tasks/T1143-pet-unequip-intent.md`及独占var。不改原4F模型、公共session或其它文件。可复用T1130私有精确重放/库存校验函数，必要有限纯helper在新模块中，不复制第二套生命周期。

`unequip_request(pocket_slot,equipment_slot)->bytes` 真int0..19/0..2，不授权业务。
```
PetUnequipIntent(request_id,pocket_slot,equipment_slot,lifecycle,*,
 expected_pet,expected_bag_slot,inventory,gold,sequence,entry_generation,profile_id)
.payload / .public() / .observe(body,before,after,epoch,sequence,*,
 inventory_before,inventory_after,gold_before,gold_after) / .finish(status='unconfirmed')
```
observe每个成功投影包，复用真实PetLifecycle copy/apply核完整after、完整库存绝对变更与金币；完整原67不可改写。合法非目标宠BC/BD/B6/B8/3D/4C可重放但不能确认目标；目标未证3D或源代次替换停止。其它owner字段变更由adapter现守卫处理。原同源4E/交换等不能混入4D确认。四段正常、重复相同两BC不同序号、三种partial+非原子missing85、乱序/错源/错duration/非首空/非零aux实际返还、明确拒绝vs未知、代次/新67不可ACK、输入不可变及相邻原4Fcodec均作有限测试。

## T1144 同owner会话归属

仅 `gateway/pet_equipment_session.py`、`tests/unit/test_pet_unequip_session.py`、`docs/tasks/T1144-pet-unequip-session.md`及独占var。不改公共Standalone/Growth/旧4F tests。依赖模型可先按合同编写，最终真实模型测试等T1143交付，只读导入其树，不能提交stub。

新增 `unequip_pocket_pet(obj)` 与上述三个newview方法。沿唯一request_lock/真实send_guarded、最终新RX floor和完整身份/profile/pet/inventory/gold/world冻结、3s发送/3s结果、唯一own reservation同步作用域、现publish/observe/continuity/archive/recovery。两个方向可以有限提取公共发送内部方法，禁止复制一整套owner或改变原4F语义；cache异kind同ID不能视为同操作。默认providerNone拒绝。旧返回getter按kind过滤，原SSE名不改。错误提示可称“宠物装备操作”，不泄露实现ID。

验证真实MRO/Connection与真实模型四包、两个方向互斥/反向旧Equipment共享门、finalguard竞态/首空变化/源变化、未知/partial恢复和迟到context隔离、kind过滤历史、跨方向同ID409、完整非零aux返回。所有原4F15会话检查保持通过；不为测试弱化parser/复制角色属性。

## T1145 正常组件归属

仅 `web/pet-unequip-ui.js`、`tests/js/test_pet_unequip_ui.js`、`docs/tasks/T1145-pet-unequip-ui.md`及独占var。公共html/CSS/world-player/LiveConnection由root接，不能改旧穿装组件。导出 `window.PetUnequipUI`，view与原组件相同 `{live,getEntry,externalBusy,itemName}`；sync/event/clear/paint/confirm/cancel，busy仅自己的flight/request/unknown/pending。用现普通页面原世界字段，不新建socket/业务timer。

DOM `pet-unequip-source` select（value `pocket:equipment`）、`pet-unequip-preview/status/confirm/cancel/receipts`。候选标当前宠名/口袋/装备/item/actual duration，显示不可选的具体原因。预览服务器当前首空袋槽，说明返还字段以服务器结果为准；取消零POST，confirm唯一UUID及精确七字段。冻epoch/stream/world/entry/完整源/首空/全inventory/角色/能力/共享锁，最终同步再核；全inventory用于页面竞态判断，不放入API请求。未确认不乐观移除或加背包。

四段玩家进度“返还物品→属性更新→装备移除→最终属性同步”，无需显示BC/4C内部码；实际返回物品八字段可读，隐藏源aux不假填0。server数字拒绝保留原kind/code而不猜义。旧请求/迟到HTTP不能降级SSE，历史不补ACK，unknown锁存无重发；仅自己kind通过严格完整收据校验。共享外门由root传其它LOCAL busy，不能递归用aggregate locked()。

有限Node正常四段/两份同值BC/取消/源或首空变化零POST/无cap/闭槽/未知依赖/共享门/两方向事件隔离/lateHTTP/新entry历史/unknownnoretry；root再做正常Chrome与实际流程，不在子任务启动浏览器。

## root验收与后续

顺序集成codec+模型→同owner会话→组件；root添加API/state/页面/双向busy与适当回归。正常入口真实独立脱下一次、取消/刷新零POST、四包/SSE/完整八宠与九timer/新67+68恢复/正常退出。当前T1137成功来源可作额外隐藏字段对照，但实际动作用新fresh前像；不得自动再穿上或重复前件。所选SQL、实际失败/部分/Windows/其它物品/活动宠/效果收益继续保留，完整客户端总目标未完成。
