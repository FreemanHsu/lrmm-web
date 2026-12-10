# T1499 · 主人遮蔽术7lv5 → 自有活动宠

共同基线33f45024。root统筹公共接口/client/standalone/集成与实服，短期子任务仅独占var候选，无网络、实服、SQL、VM、进程、共享缓存写入或提交权限。必读CURRENT、CONTRACTS有效索引、T1468原主人对宠合同、T1496有限选择与T1498原链核对。已授权普通虚拟资产，不重问逐次审批；不重学、分点、回城、重召或重施旧2。

## 精确两组合及来源

保留原PROFILE（2,7）全部字段与默认行为；仅增加（7,5）：profile_id=`owner7-level5-own-pet-v1`，target=`own_active_pet`，mp_cost50，max_distance8，cooldown_ms7000，duration_ms6500，effect5。T697 current02 SHA802a92c73ea13eda63fe54f83ef273e8c39d05dd66b53b7b4e3bd440d968c9bb唯一完整33列与T692原16B行offset656相符；normal/PK t1111110关系2允许。只支持两封闭组合，拒bool/任意等级/技能/外来profile，不开放raw入口。持续6500仅来源参数，不作为宠效果倒计时。

同原宠Apply内存槽/expiry分支；原start45仅target kind3，本路径不要求宠45/BC、不能借自用7动画/第三证。只当前主人相邻恰50MP与本次匹配99(1)形成result_observed，effect_observed=false。保留原non1的unconfirmed/conflict、共享RX水位、未知包、实际write前后归属规则。静态重叠/expiry比较不证明当前覆盖、收益或结束，不创失败枚举。

## 冻结纯模型、会话和公共接口

- `owner_pet_positive_intent.py`原PROFILE逐字兼容，新增SHIELD_PROFILE和封闭`owner_pet_positive_profile(skill=2, level=7)`返回新dict或None。codec `owner_pet_positive_request(entity_id,target_slot,identity,*,skill=2,level=7)`；纯`OwnerPetPositive(...,mp,max_mp,skill=2,level=7)`；原无参调用/原2public收据形状保持。私有11B98 skill字节为选定2或7，不日志输出5B身份。
- Session保留 `_owner_pet_positive_profile(self)`老单provider与`owner_pet_positive_capability_view()`老字段不变。新增 `_owner_pet_positive_profiles(self)`，base默认只把旧可信单provider包装为列表；standalone用既有可信self_effect_profile精确核两行后提供列表。新增 `owner_pet_positive_capabilities_view()`只接受长度0..2、精确允许行、唯一且按2/7顺序，未知/重复/篡改failclosed空列表。不接受HTTP传profile，也无静态fallback。
- state新增`owner_pet_positive_capabilities`，旧`owner_pet_positive_capability`仍仅原2。cast仍唯一现API `/api/skill/owner-pet-positive`、四顶层键及expected `{skill,level,mp}`、同六字段target。选定profile后精确已学4A、成本/距离/共享CD、完整资产/归属/代次/生命/位置全部最后write重核。selected profile必须冻结在operation，不能动态换成本或延长推测效果。
- Client现 `send_owner_pet_positive_guarded` 增加kw-only skill=2,level=7并交封闭codec；旧2会话调用保持旧默认形状，新7明确传skill/level，防旧mock/私有sender行为无故变化。共用现有请求锁、owner cooldown、history IDs、未决清理与认证，不另造session/发送栈。旧self7、自用2与快捷栏原语义不变。

## 正常I入口

复用OwnerPetPositiveUI，新增`owner-pet-positive-skill`选择框（7级强击术 / 5级遮蔽术），旧target/select/confirm/cancel/preview/status/results IDs保持，默认2。新集合存在时严格验证，非法集合不得回落旧字段；缺集合的历史/旧单能力形状仅保留2。可显示已验证但未学的组合，准入精确检查所选等级。换技能清预览、零POST；flight时两个选择框锁住。预览/确认token必须冻结skill/level/cost/profile，sameIntent同时绑定skill/level，旧HTTP/另一技能99不能借目标相同混入结果。原2提示保持明确；新7只描述50MP和服务器回复、宠效果未知，不套self动画。历史收据可显示所属技能，只作历史不可新ACK。pending/unknown不得自动重发。

## 验证与首次实际边界

纯codec/MP与99顺序/错skill隔离、真实MRO共享锁和两profile共享CD、provider篡改/4A错等级、ID跨技能重复拒绝、UI换技能取消/锁/晚回复隔离均做有限有意义检查，旧2回归复用并验证兼容。root正常Chrome与实际驱动只扩现有self_effect_family owner-pet模式，显式profile默认仍2；复用完整八宠/库存九timer/GP/SP/技能/任务原包保护，不另建登录或恢复栈。

首次实服前像只能用已核885完整末态+真实三BD尾及fresh当前准入；当前7lv5/累计50、543已活动仅提供依赖线索。候选流程180秒，固定slot0/目标活动0/543，零移动/召唤/学习/分配，预览取消0POST后最多唯一7请求、同entry硬刷新0POST和自有正常关闭。任一fresh前件不符即停止该批并保留原失败；不换目标/补setup/盲重发。完成态恢复与保存依结果另做必要有限后段，不声称新施法即完成效果/持久化。旧880→882MP和全局活动宠生命债永久保留，局部相符不能修债。
