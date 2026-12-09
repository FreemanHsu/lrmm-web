# T1068 preparation01 实际终态独立只读审计

结论：原报告必须保持 **failed**，`all_recalls_verified=false`。active0 已实际完成一次 active0→pocket0 召回，但其 MP/maxMP 同时下降，准备的资产门正确停止；未发第二只召回。normal close 745 完整，当前证据不支持路线准入、三召回成功或生命保存通过。

## 关键资产变化

|对象|之前|之后|原证及界限|
|---|---|---|---|
|源0:0→1:0，resource543/Lv200|MP295 / maxMP295|MP211 / maxMP211|各−84；原BC先更新，再53/8E/67，完整67同211。`sourceclamp_observed_unresolved=true`。|
|同一源HP/maxHP|13086 / 65535|13086 / 65535|召回期间不变；初始原67为HP13076，入图原BD已更新为fresh13086，不能把这+10当召回增加。|
|源三件3709 duration|35049各一|35046各一|实际8E及新67一致，各−3；约0.845秒确认观察窗口、fresh至确认约1.203秒，符合此前elapsed+5窄计时范围。记录变化不证明保存。|
|源代次及地址|active0/gen1|pocket0/gen10|实际生命周期迁移，仍完整八宠，末态为2活动+6口袋。|
|源包装/自身时间|budget0、旧record96..99|budget3、新record96..99|完整原文保留；属于此前模型独立处理的包装/自身时间范围，不伪称完全raw相同。|
|非源七宠|完整原记录/代次/投影|至root_failed_current全部相同|包括两活动和五原口袋，逐项全字段核同。|
|最后在线快照之后的两活动宠|0:1及0:2 MP731|原BD各写750|各+19；这是原capture尾包的离线重放，后续没有在线快照，不能冒充快照或保存。maxMP1083未改。|

主人GP **4169084835**、XP **1965490030347400**、HP39543/max39543、MP915/max915均不变。19条pocket物品、11条owner装备（含九个已知库存/装备timer）在本次所有可见在线快照间均不变，没有额外timer下降。20技能、SP80、任务`169:1`（165/167缺失）、合成10项零值及原44、自由点/主人装备效果等完整受保护资产核同。源成长/经验、其它stats、协同、三装备item未改变；除列出的源变动外，完整经济投影无额外差异。

## 原链、停止和关闭

独立用已有实际 PetLifecycle/PetRecall 重放初始原入图与增量，未替换验证器或放宽组件门。唯一原BC→53→8E→完整67输出 confirmed，和公共 receipt 的 request_id/active_slot/pocket_slot/source_generation/epoch、最终八宠全字段及 roster_revision严格一致。原53、8E各一次，原67总九份为初始八份加目的1份；唯一zone:send:140增量1。8C证据为发送计数和正常UI冻结HTTP，不宣称捕获TX。审计中的 replay_sequence 为本地重放序号。

确认观察窗口还含一条远端实体4:19的原78移动；关闭尾部另有远端4:27原78及上述两个BD。共74条原capture，无7C伤害/6E死亡/B6经验变化包。完整raw保留，没有裁掉尾包。除了已记录的生命/源字段变更，未发现额外未分类的经济资产差异。

组件在处理源BC时触发 `Pet vitality decreased; unresolved HPMP debt is not normal recall`；该观察已记录before/after/raw，classification尚未写入。公共pet_operation虽然confirmed，但组件receipts为空、attempts只有[0]，root边界只fresh及confirm_before，**没有confirmed放行**，原报告failed。最后在线状态没有current pending/unconfirmed/conflict，NPC pending/uncertain为空、拾取及战斗为空；因此不存在需要重发来“补全”的该笔经济动作。业务准备未验收与协议操作已完成须同时保留。

HTTP恰四次：login、slot0/arlen1707 select、active0 recall、logout，全部HTTP200；无move/NPC/resync/第二召回。结束epoch745/retry0/offline、connected/ready false、world/pending null、latest空；zone_connections0/handoffs空，last_close为attempt744的login/manager/zone全部complete。errors为空，normal_close_verified和ended_offline为true，root_action_required=false。关闭归属与此前offline743→本次登录744一致；未读取运行进程或发起任何新操作。

## 重算机制与保存债务的边界

已核原BC在53之前、maxMP及当前MP同时降为211、后续67保持这些值，形态与已审T270的BattleOffHench先Refresh/完整BC、再转换和67路径相符。当前PetRecall正是以最新BC投影核67，而非冻结召回前stats，所以confirmed合理；它并不承诺属性无损。

本审计不推导84的具体属性公式，也不认定这是可放行的正常夹限；确切服务端重算机制由T1070独立研究。当前没有重新入图、SQL或保存ACK，不能将这次变化归结为已证的跨入图保存缺陷，也不能称召回修复了T1052的生命保存债务。保持 `persistence_verified=false` 与原债务未解决。实际源0已转换，不应重演该源；任何后续权限及剩余active源均须另立fresh证据。

## 运行材料和来源核对

- runtime SHA256：`51ac09c0f937faaa1cfd4b3604d91211f3d388c875ec61df0f56b3534279716c`。
- active lease原件SHA256：`444bec44efe26683491ea4b7c4b0733de300c5b842ed25b8fded60915a0a534c`。
- 归档root源码SHA256：`6a0979c55673e6341f36d0f0eff6e83f4af0b06fe6324144d7171c105ee70af9`。
- packets SHA256：`c4b8316ae58460028d4b38d3eba89c815d6ff465db2c208b5b0fe7adc41355c7`。
- driver 533源逐文件SHA与report/runtime完全相同；loaded backend 205源当前文件SHA与runtime均相同。driver提交为a6e7d4e，独立loaded startup提交仍09b33b46，未以新driver HEAD冒充重启。
- lease preparation/slot0/arlen1707、maxrecalls3/maxseconds180、零move/两NPC动作预算，与实际调用一致。所有HTTP dispatch UTC窗口均在lease范围内；全流程20:44:45.179735Z至20:44:50.872994Z。

本审计只验证归档文件及目前文件hash，不重做实进程/HTTP归属验证；lease-active是执行时原件，不能仅由其status推断当前操作权是否释放。释放和fresh offline由root另行核验。

## 可复现产物

`python3 -B /private/tmp/t1068-preparation01-review/audit.py`；成功日志`audit-01.log`、完整结构化结果`audit.json`，含全源/目的记录、逐字record差异、原链顺序、完整保护资产、尾包及重放差异、材料SHA。没有改动原report或业务代码，无实服/HTTP/SSH/进程/凭据操作。审计结果不是供route准入的`root_preparation_verified`材料。
