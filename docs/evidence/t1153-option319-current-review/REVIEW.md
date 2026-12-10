# T1153 · 原319降级/销毁分支有限复核

结论：**不新增 intent，也无需扩展现有 family。** 当前 `EquipmentEnchant`、`EquipmentEnchantSession`、`EquipmentEnchantUI` 已完整接入本次319→单件201、附加1/等级1子范围的成功、失败保留、销毁、降级清除四分支。T823/T824/T825/T828 是 T790/T806 之后已交付的实现与配置证据；T828 已取得一次真实成功。FEATURES E12 留下的是319结果2/3/4真实样本欠项，不是尚未实施的玩家机制。不能把本次阅读或重演成功记作新增机制覆盖。

本次只读原证与现源码，核对原二进制13个已有窗口、4源SHA；未执行原二进制、测试驱动、网络、SQL、浏览器或游戏，未读凭据/当前配置，未改公共代码。所有产物仅此目录。`source-check01.log`通过；输入逐文件SHA见`input-sha256.json`，精确窗口、机器字节、窗口SHA及汇编见`source-evidence.json`。原表数值复用归档T822，没有重读镜像业务表，更不冒充新部署核验。

## 原正常入口与范围

客户端 `0048400f..004840ed` 将type4/subtype2材料纳入背包目标选择；319原SCT名“泪之星”，target flag1/type4/subtype2，文案“强化道具@@属性强化”。`00487533..004876ae` 检查目标并构造 **C3 00 target_u8 material_u8，4字节**，目标在前、材料在后。没有数量、期望结果或概率参数。原Windows手势未亲测，本次只证明控制流；网页现有正常两槽选择、预览取消/确认直接复用。

服务端 `UseItemToItemPocket` 的当前两槽需0..79、双方IsValid(false)、材料type4，角色/交易门和地图限制仍有效；地图限制可系统消息5，部分早退无C4，不能把超时伪造为拒绝。subtype2经 `0812dee4` 指针 `17c80b08` 到 `080bc817`，调用 `EnchantItem@080a8680`。后者要求目标type1，非零equip_part均≤10。原机制不以角色穿戴等级作强化门，网页也不可把“可强化201”说成“当前角色可穿戴201”。本次只保留已有更窄可证配置，不扩大整个原目标集合。

当前产品前像：两不同背包槽；材料319，count1..999，其余option/option_level/duration/synergy/synergy_level全0；目标201、count1、option1、option_level1、duration/synergy/synergy_level全0。两者冻结完整8字段，严格整数，写前重新核当前owner/epoch/entry/client/zone和完整源，沿原共享经济锁。材料固定消耗1；末件清槽，否则只有count减1。没有金币费用或辅助物品费用。

319不是875必成石，也不能直接套311随机阈值。成功后1/2、降级后0/0、销毁空槽均退出现319准入；不得自动准备新目标、连升等级2、重新附加或重试。5910不属于现319 profile：原rank0缺行且初始化up_rate0，所核原配置只会消费后保留，不能承诺其成功。

## 分支、完整后像与发包顺序

原等级门 `080a8950..080a8975` 要求当前level非0、≤9且**下一等级**行存在；level1查opt_lv2，不是opt_lv1。level0/缺下一行为C4 00 00不消费；level>9另有C4 05 00，本次准入不可能合法到达，现codec不扩接受5。其他早退仍按未知/未决处理。

`080a8bc0..080a8bed`：R=GetRandom(10000)，R小于rank3 up_rate130 × opt_lv2 enchant_rate25，即3250时成功。失败且rank存在时 `080a8bfc..080a8c61` 再取Q=GetRandom(101)：Q>74保留；Q≤40销毁；40<Q≤74降级。这里记录原比较边界，不据此声称采样率/公平性或模拟服务器随机。

|结果|C4原包|目标完整后像|原发送顺序|
|---|---|---|---|
|1 成功|C4 01 00 T|仅option_level1→2，option1和其它字段保持|材料85 → C4 → 目标85|
|2 失败保留|C4 02 00|完整原样1/1，仍需实际原样85|材料85 → C4 → 目标85|
|3 销毁|C4 03 00|目标槽空|目标空85 → 材料85 → C4 → 目标空85再次|
|4 降级|C4 04 00|本level1减至0并清option，得到0/0，其余字段保持|材料85 → C4 → 目标85|
|0 拒绝|C4 00 00|材料/目标原样，无消费|直接C4，不能以它掩盖已见资产变化|

所有消费类均材料-1、GP不变。`080a8c86..080a8c94` 精确执行level减1、若为0清option；“降级”在此有限前像应显示“附加属性已清除，装备保留”，不可显示装备消失。客户端result4跳表 `00403f80→00403ea3` 消息166也为“因为精炼失败，附加属性消失了”。

顺序依据 `080a8850..080a8910` 的统一材料RemoveMyPocketItem→C4→SendRefreshPocketItem；销毁额外 `080a89f4..080a8a13` 先Remove目标再回公共消费链。这不是原子事务：可能只见前段。既有模型必须保留已见事实并以conflict/unconfirmed停止，不能补偿、借恢复68补旧ACK或自动重发。三证是本次材料85+匹配C4+目标85；C4 2/3/4不含目标槽，只归唯一当前pending kind0，不能由静态前像或无关槽补证。销毁两次空85允许原幂等，不作第二操作。

## 现有实现与证据层次

- `gateway/enchant_profiles.py:12` 已有精确 `ordinary-option-upgrade-319-v1`；`enchant_target`限定201 1/1、完整0时效/协同。
- `gateway/equipment_enchant.py` 的codec已接严格三字节result4；`_advance_random`区分四后像、材料消费和各85实际证据；终态锁存，full68只能unconfirmed。无需独立意图或新的API。
- `gateway/equipment_enchant_session.py` 现调用材料相关enchant_target，沿原submit_economic和RX floor、owner、写前源重核。现接口仍`/api/inventory/enchant`的epoch/request_id/两槽/两完整expected记录。
- `web/equipment-enchant-ui.js` 已有三profile能力校验、319准入、取消零POST、风险说明及result4清除/result3销毁文本；不需要新增播放器入口。
- T823纯模型及T827实际模型public→UI轨迹已有四分支离线覆盖；本次不重跑旧全组，也不把旧测称新测。
- `docs/evidence/t825-option-config-01.json`历史固定60列核同，complete/console_logged_out/source_hashes_stable均true，时间2026-12-08T21:36:34.662864+00:00。本次离线逐值核rows==expected_original。可信**历史部署证据存在**，但当前加载配置/实时资产未核。
- `docs/evidence/t828-root-acceptance.json`真实有限成功，原source0b830e80：201槽14 1/1→1/2，319四件→三件，恢复/重登与445正常退出，所选50列保存核同。真实2/3/4、拒绝、未决切点和Windows仍欠；不能用T811的311销毁替代319销毁证据。T891只是311→5910及正常穿脱，也不能代替319失败分支。

## 最小下一步建议及当前未知

若root目的仍是新增正常玩家机制，应另选未接机制；本319子范围仅可列“已有功能的真实随机结果覆盖”。若确要有限补验，复用现family和正常页面：fresh确认合格当前201 1/1及普通319→选择/预览明确三种损失风险→取消零发→重新选择一次唯一C3→按实际三证及全资产确认→仅完成态一次恢复核完整后像→正常退出。一次结果无论成功/保留/清除/销毁均结束本次有限尝试；缺样继续列欠项，不追刷。没有fresh合格目标则停止，不为研究自动消耗311/875造目标。不能直接继承T828旧槽位、057、slot2、六宠、材料不存在或买四件等旧实际编排假设。

当前部署若无root可证明的配置延续性，最小已有只读查询直接复用T825 `tools/check_random_enchant_configuration.py --material319` 的固定60列，不另造任意SQL：319除name的完整49数值+物品行数；rank0行数、rank3行数和ect_up_rate/up_down_rate/up_broken_rate；opt_lv2行数/enchant_rate；若需购买再核npc77/item319 sale行数/type/ratio。原期望rank3 130/34/40、opt_lv2=25、sale type2/ratio50。201完整配置/rank3映射及NPC77可复用既有已证且未变的来源；无法证明延续时再由root定向核对应配置，不扩任意表。**本次没有执行这些查询。** 配置一致也不证明内存加载、当前9C营业或实际随机结果；购买仍需当前目录和85+BE两证，零价不能绕过。

原主要源SHA：client `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`；server `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`。精确窗口SHA全部在source-evidence.json；本次不扩大其它材料、等级、目标、制造或掉落研究。交付后停止。
