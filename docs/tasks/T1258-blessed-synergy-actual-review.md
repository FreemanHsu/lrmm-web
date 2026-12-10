# T1258 · 首次1027实际独立只读审计

**已独立确认818唯一1027真实result0、87→86、9003共鸣24→25并穿回槽2；原failed保留。** 819恢复时六个type2计时值各减19秒，原helper把已缓存68数值的采样时界误用为后取快照时界，得到18秒上界而拒绝。实际两68间18.909692秒与这组整秒变化相符。其余所审完整保护资产、原包/收据、主人生命周期、八宠原记录及正常820退出均未发现未解释差异。本报告不修改产品计时规则，也不把独立审计结论写回原report。

仅写本文与var/t1258，未提交。没有HTTP/SQL/网络/浏览器/凭据/服务操作，没有重演业务，不使用未来修正helper或root后续审计结果代替本次原证。

## 来源和执行范围

- 原报告SHA `3180a49cb1dc302b8b17f78028fe5d1e833e40a1a486e5b6276f3500b0a3d813`，原raw SHA `d22b5ee2e1af0854f87b4ddaf779a1537511c67c8f3a75f563998344652498bb`，74行原包。两个归档gzip逐字节解压核同。
- 原执行commit `d7289477f951a47f226bbbc2aaab1ea45dba0682`；execution-sources.tar.gz的590文件逐SHA与report.source_sha256全集相等。审计执行依赖当时磁盘也全同。原helper从tar提取至var/t1258/original-helper.py，SHA `97034a41ebff635957479668c9821293439465fb25494ba8a790e02d1fa64c2e`；没有用修后helper解读原成功。
- 原status=failed，精确failure=`AssertionError: Only known bounded fresh-entry timer decrease`。用原helper及真实快照/三收据/原包再次得到同一失败。已释放租约；active冻结副本/runtime/wrapper/source_commit哈希均与执行报告绑定，实际开始/结束位于原600秒lease内。
- 仅7个HTTP POST且均200，顺序login/select/unequip/synergy-upgrade/equip/resync/logout。没有move、采购、其它技能/宠物业务；实际只有一笔1027正常施用。初始818与恢复819 manager均result1，未用manager0额外重试。

## 三笔完整原序、模型与SSE

使用原执行helper调用真实EquipmentIntent/SynergyUpgrade，重放完整区间、实际owner/epoch、全部前后pocket、完整body及UUID；与实际current public逐字段核同。四条85另与实际SSE.inventory_delta.before和当前投影独立对应，没有用报告后像补材料ACK。

|操作|UUID|精确必要原包顺序|
|---|---|---|
|脱槽2的9003→动态袋21|5a8bd30b-6acb-4841-96f6-64b95cb853b6|`8515012b230100080a00000000c218` → 唯一33B BC03 → `8b160000000200`|
|袋13的1027→袋21的9003|7debdec2-c5d2-4b7b-b3c9-1c215fc1f93d|`c4000215` → `850d01030456000000000000000000` → `8515012b230100080a00000000c219`|
|袋21实际25阶9003→槽2|1fb5d297-349e-4318-b782-8f67cc8efd40|`851500` → 唯一33B BC03 → `8a1600022b230100080a00000000c2191100`|

原9003完整实例保持count1/option8/option_level10/duration0/synergy194，仅synergy_level24→25与预期容器槽地址变化。材料1027原普通aux全0、87→86。每条BC的14stats/free/budget、8A/B appearance都按原字节核，不从名称或25阶推算。

SSE：unequip `[105,107,113,115]`，synergy `[118,122]`，equip `[125,127,133,135]`；各真实pending在相应before之后，最终完整receipt在after事件上界内。没有把raw行ordinal冒充私有skill_rx_seq/writefloor。出站原88/89/C3明文字节未被此次transition capture记录；派发结论来自唯一guarded POST、zone send计数及完整响应模型/SSE。公开protocol journal仅两代各100/105，不能拿其业务缺项声称零业务。

原helper通过全部27个818业务/取消/刷新/arm-dispatch完整快照，包括8个root前写。取消无新增POST，硬刷新后两种receipt保持，唯一resync只发生三笔完成后。所审raw中没有额外C4/经济包或乱序补证。

## 计时失败的精确来源

|时界|原值|
|---|---:|
|818原完整68 received_ms|2309059403.459833|
|818 synergy_fresh bridge_ms|2309061946.137583|
|819原完整68 received_ms|2309078313.152291|
|819 synergy_recovered bridge_ms|2309078884.994|
|两原68间隔|18.9096924577秒|
|两快照间隔|16.9388564172秒|

初始68→fresh快照滞后2.542677750秒，恢复68→恢复快照滞后0.571841709秒，两端差约1.970836秒。两次完整库存实际都与各自唯一原68逐字段一致；same-entry缓存duration未随着poll时间减小。原helper358行却计算`ceil((snapshot_now-snapshot_initial)/1000)+1 = 18`，因此将真实19秒变化当越界。这个复现解释失败，并不授权任意延长秒数或timer豁免。

|域/槽/物品|原duration→恢复duration|类型/减少|
|---|---|---|
|pocket0/940|2109435→2109416|type2 /19|
|pocket3/1411|813436→813417|type2 /19|
|pocket4/1412|813436→813417|type2 /19|
|pocket7/1050|2109436→2109417|type2 /19|
|pocket8/4225|727036→727017|type2 /19|
|pocket12/1051|2109436→2109417|type2 /19|
|equipment1/9315|2576457→2576440|type1 /17|
|equipment3/9001|2576531→2576514|type1 /17|
|equipment11/9485|30367→30350|type1 /17|

九身份及type由SHA绑定的T489原duration profile核同。每个timer完整行除duration外严格相同，均为正值且不增加，只有这九项变动。19秒与约18.91秒原接收时界及既有整秒量化一致；17秒也在这段总观察上界内。**本次没有证明type1服务端精确在线耗时**，不能把raw接收时间当数据库/服务端生成时间，也不据此允许一般离线type1扣时。root若要收紧连接关闭间隔或实现新规则，应另保留明确时界及反例；本文只列原事实和原守卫假设缺口。

在独立证明三业务/owner原包和逐一记录九timer之后，仅对比较副本归一这些已列差异，再用原protected_assets核剩余全集。没有修改实际报告、模型或原timer值；该独立比较不冒称原helper已整条通过。原错误必须继续保留。

## 完整资产与主人生命周期

GP全程4164079835；旧普通1018袋14×93、9004装备6/共鸣25及所有非目标完整库存保持。XP/SP/quests/原44及所有shared protected字段严格相同。八宠均storage1，跨818→819的原120字节逐条完全相同（本次没有用96..99例外），所有非换代decoded字段也相同；没有以自然回复关闭活动宠债务。owner位置/budget5/free_points0/空effects和服务状态经原helper逐快照核。

原66加前置BD完整重放至fresh，旧最后已证player到新819原66所有字段严格同值，再重放新代BD至当前完整player。没有回退后补平。关键实际数值：

|边界|HP/maxHP|MP/maxMP|appearance|
|---|---|---|---:|
|818 fresh|37939/39543|915/915|17|
|脱下后|38005/38296|850/850|0|
|升级后|38069/38296|850/850|0|
|穿回后|38199/39543|872/915|17|
|恢复前快照|38265/39543|894/915|17|
|819原66|38265/39543|894/915|17|
|819恢复完整快照|38331/39543|915/915|17|

主人脱头盔时BC实际把MP从915压到850，maxHP也减少1247；穿回后自然BD逐步恢复。因此不能说“生命/法力未变化”或把最终回复解释为共鸣收益。完整14stats逐边界存audit.json，业务BC和自然BD均有原包支持。

最后`root_failed_current`的world与recovered完全相同。其后仍有819原`bd030afd95`，HP38331→38397，SSE243实际应用，早于offline250。没有38397的完整在线snapshot，审计只记录单独raw/SSE尾段，不制造before_close。尾段无经济/效果包，不能丢弃这条BD。

## 恢复、关闭与证据边界

原完整entry proof确认819唯一66、八67、68/43/44/4A/46及真实后像。恢复仅64/69各一，业务计数按新entry重置；inventory_operation=None、inventory_previous保持，equipment_operation为真实最后穿回收据+prior_session。直接用实际公开metadata调用既有纯auth_progress重新得到accepted819、完整close818，与原proof严格相同。最终820 offline、world=None/ready=False/connected=False，last_close819完整login/manager/zone、zero zone/no handoff；root_action_required=False、操作权released。

`var/t1258/audit.py`三轮均通过：首次76项，补完整首66/恢复66+BD与独立auth后80项，再补原timer profile、runtime/lease/source绑定和实际600秒时界后83项。日志audit-01/02/03均保留，无原失败日志需捏造；原应用失败本身已明确复现。公共事件仅存限定安全类型，不含认证payload。所读源/产物SHA见var/t1258/sha256.json。

有限结论只覆盖这一笔正常1027和捕获的完整恢复/关闭边界。不声称真实code2/clean拒绝/随机失败样本、未来计时修复、当前新SQL保存、全库/崩溃持久性、Windows、共鸣收益或活动宠vital欠项已验。完成停止，不重演。
