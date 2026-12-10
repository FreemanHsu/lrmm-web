# T1235 · 首次1018实际三操作与恢复尾段独审

结论：原三笔已经分别取得完整真实确认，唯一1018 result0使袋14数量94→93、9004共鸣阶24→25，随后正常穿回装备6。原 `failed / Unexpected economic/stat/effect packet in recovery entry` 不改写；该停止由原helper缺少“旧代末尾BD→新66→新代BD”的完整恢复自然回复分支触发。独立原包/实际SSE/全保护资产核对中未发现未解释的回退或额外经济变化；不能仅将BD加入白名单解决。

本审计只读磁盘；只写var/t1235，没有游戏、网络、SQL、凭据、进程/服务或公共源码修改，不重放1018。未以root后来的audit作为独立检查输入。

## 原件及执行源

- 原report SHA：1cc49355b9f2d6320d62a530879e3297c619e76439f5a634e94812fb79348874，status仍failed，errors为空，failure精确保留。
- 原packets SHA：4ba363c109526b7762951525c9d4d13c8b1450e84f8fff1661f1a54e1133ded1，67行，完整保留重复原捕获。
- 实际source_commit aa11a6ad90b32a8e28035a8e5e5e3a4b9081fd82。逐项核578项归档源码与原report全部SHA相同。独审开始后当前helper/test被root修正，故审计从execution-sources.tar.gz提取**原helper**至original-helper.py；其余576项当前依赖核同，不用拟修helper证明原成功。
- source档路径、SHA、完整578列表、public事件窗口offset/byte数/SHA在audit.json。没有执行源归档内的root外壳/认证函数，仅加载已授权的纯资产helper及其未漂移依赖。

## 三笔原始顺序与归属

实际7个HTTP按顺序login、角色选择、unequip、synergy-upgrade、equip、resync、logout，全部200；业务各唯一body/UUID和原packet_counts增量已独立核同。原文件不含89/C3/88出站帧，不声称有出站原字节捕获。

|阶段|UUID|原RX顺序|完整实际SSE|
|---|---|---|---|
|unequip|541f33eb-1b47-46e3-a9a4-74bf05ab2988|8515012c230100080a00000000c218 → 唯一33B BC03 → 8b160000000600|103 pending → 105库存 → 111 stats → 113 confirmed|
|1018|4aef1a11-4b5a-4a7c-a4a6-321531837bcd|c4000215 → 850e01fa035d000000000000000000 → 8515012c230100080a00000000c219|115 pending → 源85事件117 → 目标85事件118 → 119 confirmed|
|equip|8e6acf46-c25a-47b5-bbee-37d150c3f8cc|851500 → 唯一33B BC03 → 8a1600062c230100080a00000000c2191100|121 pending → 123库存 → 129 stats → 131 confirmed|

真实EquipmentIntent与SynergyUpgrade重放所得完整public、全部库存、完整body和实际receipt吻合；四个85的真实SSE before-image逐条核同。源/目标完整aux保持，9004仅已证synergy_level改变并正常重新寻址，临时袋21清空。GP全程4164079835。无第二C3、额外BE/45/不属于机制的BC。

另重算27个业务阶段快照/root arm-dispatch前像：全部通过当次原helper的严格全资产核验。取消与硬刷新没有新增业务写。重复synergy_before_resync两份完整JSON对象严格同值（含相同浮点时钟），未通过去重隐藏差异。

## 主人完整14stats与HP生命周期

|边界|current HP|max HP|解释与证据|
|---|---:|---:|---|
|fresh813|39543|39543|原完整前像|
|unequip BC03|37609|37609|真实脱装BC同时降低上限并将当前HP截到37609|
|1018确认|37609|37609|1018不改主人stats，三证仅两个袋记录|
|equip BC03|37609|39543|真实穿回恢复上限，当前HP没有被造回39543|
|813 BD030a2b93|37675|39543|原自然回复，before_resync/arm/dispatch快照值|
|813 BD030a6d93|37741|39543|2305994351.8335；晚于dispatch快照2305994010.909041，早于reconnecting事件141|
|815原66|37741|39543|2305998321.549625；完整主人字段与旧代尾BD后的角色精确同值，无回退|
|815 BD030aaf93|37807|39543|2305998560.013；与recovered及root_failed_current完整player精确吻合|
|815 BD030af193|37873|39543|2306001418.864666；在末次在线快照之后，SSE vitals id260证实应用，早于offline id267|

脱装仅实际stats索引1:1116→1076、2:907→877、3:716→646、10/12:39543→37609改变；穿回索引1/2/3回到1116/907/716，maxHP回39543，currentHP保持37609。其它14stats分量含MP915/maxMP915保持；free_points0、budget5、颜色、GP、经验、位置[94,107]、角色身份及空effects保持。appearance按真实8B17→0、8A0→17。

因此存在**已经由脱装BC解释的主人当前HP减少1934**，不能写成“所有生命值从未下降”。恢复没有再丢失HP，后续每条BD均为+66且<=39543。共鸣阶25没有在本次穿回BC呈现其它额外stats变化；不从这一次推导共鸣收益/概率，也不据此关闭主人或活动宠生命值持久性债务。

## 完整恢复资产与关闭尾段

原完整815的66/八67/68/43/44/4A/46由既有严格entry proof重放；双46保持既有同体/同时刻原捕获规则。新66必须先与旧813**尾BD已应用后的值**比较，不能与较早的before_resync快照直接比，也不能让新66覆盖差异。随后只将实际66之后的合法BD03 index10逐条单调有界重放至当前player。recovered.world与root_failed_current.world全对象同值。

全部非目标库存、八宠完整decoded、原120B与hash、GP/XP、技能/技能点、quests、完整44保持。八宠这次跨entry原120B全部精确相同，没有使用96..99例外，也无活动宠。

九timer在业务同entry未变，815新68六袋type2各减19秒、三件装备type1各减15秒，具体前后值和固定物品/地址见audit.json。均正值、完整身份保持、不增加；fresh→recovered观测上界20秒内满足。此处type1仍只是最大可能在线上界，root可按实际关闭/认证metadata进一步收紧，不称精确计时或存档读取。

恢复inventory_operation=None、inventory_previous为真实原值，equipment_operation是最后已证equip receipt+prior_session=True。新entry zone计数只64/69各1，814 manager结果0且完整关闭login+manager；815结果1完成入图。正常终态816、worldNone/readyFalse/connectedFalse/zerozone，last_close815 complete且roles精确login/manager/zone。

**末次在线快照之后仍有一条真实BD，不能丢弃。** raw尾行bd030af193对应SSE id260的HP37873，在offline id267之前。此后原捕获无其它包、无额外经济业务；终态receive189计数2与815两条BD吻合。没有HP37873的完整在线快照，本审计只报告原包+实际SSE已应用这一事实，未制造before_close标签、未把failed改pass，也未声称SQL已持久化该HP。

## 修复边界建议与审计日志

有限兼容应独立验证：当次前像之后、旧entry关闭前原BD → 原新66完整等值 → 66之后原BD至实际snapshot，且所有其它字段/包仍严格。旧66若低于已证前像、BD倒序/降值/越界、任何BC/45/BE或未证明改变均停止。源档原helper与原failed保留，由root单独决定是否接受实际和如何修复。

运行：`PYTHONDONTWRITEBYTECODE=1 python3 -B var/t1235/audit.py`。audit-03.log有限81项通过（不是测试矩阵或全产品验收）。audit-01.log捕获并保留当次源码已漂移的安全停止；转核578原源归档。audit-02.log是审计脚本误用不支持float的pure strict_equal比较完整snapshot造成误拒，改用保留类型的JSON递归精确比较后通过，未更改原报告。原脚本audit-initial.py保留。

验收边界：本次一次真实普通1018 result0与正常穿回成立；未测实际result2/clean5/6/部分失败、SQL所选保存、Windows、效果收益或崩溃持久性。原流程仍failed，源码与完整原证后续处置归root。
