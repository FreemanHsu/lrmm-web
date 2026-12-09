# preparation02 实际零业务失败独立审计

结论：原02保持 **failed**，没有任何召回或其它业务 POST。停止点是 root 新增的口袋全120B比较；实际唯一差异属于已有 T373/T530/T928 已界定的 record96..99 封包局部四字节。原01/02失败均不得重写为成功，全部准备仍未完成，尚余 active1/2。

## 原01→02链与原包

runtime的preparation_resume严格引用原01 report SHA `4b73e80bc340911aa827550bdd3fe750955a3ea88c0de2c2998f15a0f76c988d`、root-partial-audit SHA `4b415c45951a74f1156f6a978c5f599ce9c9c602ff3af8de32cefdbf4738ea67`，均重新核同。runtime起始offline745与原01终态mode/epoch/retry/phase/world/pending/connected/ready/latest/transport完全一致。原01已确认active0→pocket0不重演。

02共65条原RX；通过已有entry_proof及preparation_lifecycle独立复核：本entry原66、八67、68、43、4A/46与完整fresh一致；原owner BC/BD及两活动宠生命投影精确对应。744最后在线八宠布局与746新入图布局均为2活动+6口袋，不存在active0。

目的1:0原文 `record96..99: 781ef9bf → 00000000`，仅四字节不同；其余116字节包括原92..95、装备duration和其它字段逐字节保持。其余七宠各完整120B均相同。全部decoded宠物资产（对比原01最后在线快照）、源0召回后的MP/maxMP211/211、HP13086/max65535及三3709 duration35046均保持。

依据既有T373：wire96来自封包局部对象，不等同真实宠物last_check_time，更不能据归零推断保存丢失；该研究未保证每次必须为零，也不推导此次旧值的具体来源。T530的既有比较器仅排除96..99，严格保留92..95和其它字段；T928已有已确认准备后fresh的同类停止事实。本审计只引用既有裁决，不重做反汇编、不扩展字段范围、不把4B当永久身份。

## 经济资产与九 timer

原01最后在线→02 fresh，完整资产helper分类后protected_differences为空；02 fresh→root_failed_current完整资产及八宠全字段完全相同。

- GP4169084835，XP1965490030347400；主人HP39543/max39543、MP915/max915、自由点0等保持。
- 19条pocket、11条主人装备；item/count/option/option_level/synergy等完整字段保持。
- 六个已审pocket timer各−935秒：0/940、3/1411、4/1412、7/1050、8/4225、12/1051。
- 三个已审equipment timer各−4秒：1/9315、3/9001、11/9485。
- 正值单调、各已审地址与item严格匹配、在实际两快照elapsed+5内；不将不同timer计时行为宣称为精确保存时钟通过。
- 20技能、SP80、任务169:1（165/167缺失）、合成10项零值/原44、其它受保护经济字段保持；没有药品消费、GP/XP变化或额外装备变化。

## 活动宠生命债务单列

只比较01最后在线和02fresh会看到0:1/0:2 MP731→731而漏掉尾包。本审计重新读取01原capture末尾两笔BD，并核02原67及BD：

|活动源|01最后原尾包MP|02新原67 MP|02新原BD/fresh MP|尾包至fresh|
|---|---:|---:|---:|---:|
|0:1/resource2035|750|712|731|−19|
|0:2/resource2034|750|712|731|−19|

两者HP65535/max65535、maxMP1083保持；原67完整raw与旧entry原67相同，并不能掩盖最后活动投影到新entry的生命回退。没有SQL或保存ACK，本次也没有召回，所以这些是原有跨entry生命保存未决观察，不属于新的source clamp；`persistence_verified=false`。

## 零业务与正常关闭

只有login/select(slot0 arlen1707)/logout三个POST，均HTTP200；组件attempts、receipts、observations均为空。终态计数zone发送只有100和105各1，无8C召回、移动、NPC、恢复或补偿。原fresh被root口袋raw门拒绝后，root仍按已认证归属正常退出。

746→747/retry0，offline、connected/ready=false、world/pending=null、latest=[]；zone_connections0/handoffs=[]，last_close为attempt746的login/manager/zone完整关闭。normal_close_verified/ended_offline=true、root_action_required=false、errors=[]。最后在线快照后的原包仅三个远端实体78移动，无额外宠物/经济更新；raw全部保留。

## 来源与产物

- report、runtime、lease、raw及归档root源码SHA在`audit.json`完整记录并核同。
- raw SHA `203f4861717337be5a4d8a29add2ba7a03c10e5a1a9f65bb42bca92aa3ef617f`。
- 运行归档root SHA `eafc3db872db0063d05f640a69a57ca90d1d1fc1623b97ef873811bce91d4018`。
- report/runtime 533份driver source映射相同；当前533文件SHA及205backend文件SHA均核同。没有检查或操控进程，不由此冒称重新验证实进程加载。
- 所有HTTP dispatch UTC均在执行lease范围内，原运行区间2026-12-09 21:00:19.430811Z至21:00:24.094832Z。

复现：`python3 -B /private/tmp/t1068-preparation02-review/audit.py`；`audit-01.log`成功，`audit.json`保留原entry、逐宠raw差异、九timer、尾包/原67/BD生命债务、最终完整资产及关闭证据。本目录是独立审计，不是全部召回成功或route准入材料。未修改主库/原报告，无实服、HTTP、SSH、进程、凭据或新机制研究。
