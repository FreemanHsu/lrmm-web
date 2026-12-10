# T1180 唯一876施用与恢复后尾部独审

结论：31项有限检查通过。唯一876强化已由原85/C4/85完整证据确认，804完整恢复也已发生；此后主人效果结束原包触发完整资产守卫，原报告必须保持 `failed / Protected asset list changed`。没有 `refined_before_close`，现保存工具不能直接接受本报告，不能伪造该step或重放C3。

原report SHA256 `7497568a2bc037899967d5c1573db93f2cfd3d7b2b9c53d876583248dbd6146d`；raw SHA256 `b21083aab052e77f4dcd4dff75c93b46d4c080163f296125379f71b43482ff17`。

## 唯一施用原证

仅5个HTTP200：login/select/enchant/resync/logout。803原入图及804恢复均独立重建完整66、八67、68、43、44、4A、46，与保存的原proof全同。59行capture包含两份完整入图与实体6A、803两85一C4、804末尾一45一BC。

原施用顺序与完整字节：

1. `850f016c0309000000000000000000`，2298851521.208333：袋15普通876×10→9，全部附加字段0。
2. `c4010013`，2298851533.836708：原结果1，目标袋19。
3. `851301c90001000201000000000000`，2298851534.626458：袋19/item201/count1/option2/option_level1/duration0/synergy0/synergy_level0。

使用真实EquipmentEnchant与原前袋状态逐包重放，模型依次pending/pending/pending/confirmed，整个public严格等于实际收据；GP保持4169082335。实际send195仅+1，RX85不冒充发送C3或持久化ACK。取消packet_counts相同；硬刷新后packet_counts及完整原收据全同，零重发。804恢复只有send100/105各1，当前inventory_operation清空，恢复新68仍保持源9与目标option2/level1。

## 全资产与真实停止位置

fresh803→施用结果→硬刷新→refined_recovered804均由原完整asset helper验证通过；root_assets实际已有recovered。八宠120B全等，无packet-local96例外；九timer为六袋各−8、三主人装备各−6，7.806775667秒累计窗口符合原阈值。所有其它袋项、装备、宠物decoded、GP/XP、技能/SP/任务/合成技巧及主人14stats均通过。

停止发生在成功recovered边界之后、最终在线检查之前。`assets(recovered.world)` 对比 `assets(root_failed_current.world)` 唯一差异是 `/player/effects` 从 `[{kind:29,slot:14}]` 变成空列表。原完整helper对此复现 `Protected asset list changed`，本审计没有放宽它。

但不能把“protected assets唯一差异”扩写为“整个player唯一差异”：旧资产投影不包含budget，完整原player另有budget7→5，原BC对此有直接证据。

## 权威尾部证据与全world重放

804 recovery快照时间2298856883.857375，之后capture仅以下两包：

- 2298858213.327：`4503160001011d0e`。实际parser得到kind3、entity22（当前主人）、action1、唯一skill29/effect14。原reducer动作1删除effect14，并记known_absent14；不是新增技能、不是施放ACK，也不从该包推断持续秒数或与强化的因果。
- 2298858215.195041：`bc0300005c048b03cc02c10299005300eb00ef000000779a9303779a9303000005`。33B主人BC：14stats仍 `[0,1116,907,716,705,153,83,235,239,0,39543,915,39543,915]`，free_points仍0，budget明确5（此前7）。原standalone投影同时更新player与latest主人budget。

用真实skill_effects parser/reducer从恢复快照重放45，再按原standalone BC完整字段投影到独立副本：得到的整个world与整个latest严格等于root_failed_current。完整差异仅player.effects、skill_effects.effects/known_absent及player/latest budget；没有隐藏的其它资产差异。未改原快照或helper，不据此假定效果名称、结束原因、伤害或真实移动速度表现。

建议若另立根验收类型，必须固定本report/rawSHA、原refined_recovered与root_failed_current两快照、同epoch804/entry/owner22、唯一上述45及随后BC、原有序时钟和capture尾、严格整world/latest重放相等、正常close805与无其它请求。先证明原三证施用与完整恢复，再单列真实effect-end尾。不把已发生差异抹掉、不扩大为任意effects/BC容差、不捏造refined_before_close。原报告仍failed，根验收仅对这一精确已审原包类型负责；无需重登或重放C3来补证。

## 归属、关闭、来源和边界

原803独占slot0/arlen认证；唯一恢复proof明确803 login/manager/zone完整关闭→804 retry1 manager valid1、无extra recovery。正常offline805/last_close804完整，world/pending空、latest空、connected/ready false、zone_connections0，无errors/root_action_required。capture尾早于failed_current；failed_current至terminal packet_counts完全相同，无晚到经济或其它RX。

574执行源逐SHA核同，执行commit `5b8346e46976fca317f486b71f7efc14d2b2f66c`，runtime/lease-active/report绑定一致。加载212 backend独立git对象逐SHA核同 `0e735bebb7d0582b368fb73e17f9586eed5b03f7`。本轮原模型/effect reducer/standalone均包含于该冻结源表。

首次审计预期曾误将BC预算也列为不变，原 `audit-probe01.py` 与 `audit01.log` 保留。实际读取发现budget7→5后显式修正审计，增加全world/latest原包重放；`audit.py`/`audit02.log`31项通过。这是审计假设纠正，不是修改产品门或抹去真实变化。

本审计未重新访问系统Python缺playwright的早次空目录/日志，只验本actual报告与原包，不能把早次启动当另一业务尝试。没有网络/浏览器/服务/进程/SQL/凭据访问或主库写入。未作数据库保存、Windows、伤害、持久化或历史vital rollback债解决宣称。
