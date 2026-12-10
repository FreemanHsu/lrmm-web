# T1223 · 首次普通1018流程及资产守卫复用审查

结论：可在现 `tests/browser/test_equipment_enchant_live.py` 增加一个可导入的有限组合入口，不需要新认证、浏览器、transport、捕获或退出栈。**不能直接运行 WearFlow.run，也不能把1018伪装成RefinedFlow的第三个固定精炼profile。** 下面均为下一合同建议，未实现或执行。审查时root正在修改公共接线，具体读取版本以sources.json的SHA为准；本批只写var/t1223。

## 1. 可以原样复用的接口

|接口|前置/用途|不能继承的假设|
|---|---|---|
|`OwnedSession.snapshot(label,state=None)`、`wait(predicate,timeout=40)`、`panel(name)`、`click(selector,path,expected,*,fresh=False)`|正常页面、单次已arm POST、真实快照；fresh只由UI加request_id|不新增HTTP快捷调用/force click/重试|
|`Flow.cancel(self,label,preview,selector)`|正常选择/预览/取消，核POST数量与zone writes不变|preview控件需改为正常equipment/synergy组件，不能调用旧311/877预览|
|`Flow.result(self,field,before,opcode,label)`|按实际UUID等待终态；equipment_operation是顶层，inventory_operation在world；confirmed才返回并核one_command|5/6拒绝会抛“Result not confirmed”；可用于正常0/2分支，但拒绝须先保留原收据并走停止分支，不伪改confirmed|
|`refined_current(s,*,maps=('111','003','057'))`|固定slot0/arlen1707/type0/Lv200，完整八口袋/14stats/真实地图，保持原实现|本次调用显式maps=('057',)，另调用`owner_motion(s)`要求静止；不得借移动能力|
|`refined_entry_proof(rows,state)`|原完整66/8×67/68/44/4A/46和lifecycle；精确snapshot_rx_prefix|入图原件不可由当前derived投影制造；保持既有双46捕获规则|
|`refined_interval(rows,before,after)`|同epoch且(before.bridge_ms,after.bridge_ms]原有序窗口|捕获offset必须在before快照之前；禁止用read_rows晚到尾包扩大窗口|
|`packet_rows(path,start,end)` + `snapshot_rx_prefix(state,rows)`|完整NDJSON边界与合法时钟/epoch截断|旧raw_rows(path,offset,epoch)读取EOF无快照上界，不能直接作为新穿脱原包窗口|
|`one_command(before,after,opcode)`|逐阶段唯一89/195/136，计数由真实snapshot取得|请求预算还须独立计数/发送前占用，不能只看最终差值|
|`wear_raw(rows,epoch,kind,actor,item,pocket_slot,player)`|它已接受任意完整item、actor、动态袋槽，装备位置固定6恰适合9004；解真实85/BC03/8A或8B/BD03|只有先做精确interval并额外核全包域，才能复用；自身会忽略若干非相关opcode，不能单独证明“没有其它效果/经济事件”|
|`EquipmentIntent(kind,request_id,epoch,*,actor,pocket_slot=None,equipment_slot,inventory,sequence)`|用实际before/after库存、原85/8A或8B重放完整资产；sequence仅实际SSE有序值|原raw没有绝对skill_rx_seq，离线重放可用明确的局部序号，不冒充真实floor证明；root/真实SSE负责同写窗口归属|
|`tree_handoff_flow.asset_observation(initial,previous,state)`|只在已证明且归一化的比较副本上保护全库存、八宠、技能/点数/任务/44、owner自然增益和既有timer|不自动保护player.budget/cell/entity_id，也不含world.skill_effects完整字段；不能将未经证明的实际player整体替换成baseline|
|`var/t1201_cross_entry.py::compare_fresh(last,entry,fresh,*,anchor_68_received_ms,historical_intervals,current_start,current_fresh)`|纯比较函数可复用，核九timer类型/时间预算、八宠原120B及非目标资产、角色/地图/预算/空effects|不要调用from_876/from_acquisition：它们固定旧路径/875族profile。新root应单独固定已审810引用，不能把旧877临时JSON路径变成新driver参数|

## 2. 不能直接复用的整段

WearFlow固定slot2/1707120702、六宠、唯一5910、旧311随机kind0、先穿后脱且原装备必须空，最后还有logout→relogin→logout。它的target_before/wear_choose、能力WEAR_CAPABILITY、unequip返回最初非生命属性、wear_assets通用elapsed+5时效规则都不符合本次；不可只改物品号或角色名。

原T891实际已证明穿脱会改变基础stats（准确15→21等），因此不能恢复早期“stats0..4不变”的错误门。反过来，本次9004已升/降阶后再穿回，也不能要求全部非生命stats等于首次穿着前像；只有实际新BC能够决定这一步的14stats。

RefinedFlow可借它的context/boundary/完成收据先append再root核/硬刷新/完成恢复结构，但fixed_refined_profile、refined_selection、refined_enchant_proof及refined_attack_assets._transaction仅允许876/877、目标201和旧kind0顺序。尤其877原序是源85→C4→目标85，本次是C4(kind2)→源85→目标85。不要扩大旧fixedprofile或把random=True作为绕门参数。

## 3. 下一最小流程合同建议

建议入口 `run_synergy_upgrade(session,raw_path,entry_offset)`，仍在现driver文件内，仅接受已经由root认证的OwnedSession；不加新CLI/main。根回调建议 `synergy_upgrade_boundary(stage,before,after) -> True`，阶段固定fresh / unequip_confirmed / cancelled / synergy_confirmed / equip_confirmed / reloaded / before_resync / recovered / before_close。完整receipt记录沿 `{kind,before,after,receipt}`，依次unequip / synergy_upgrade / equip，request_id各不同；另保存每段实际body、raw proof和全部14stats差异。名字由root下一合同冻结。

1. root部署/lease/source/单一操作权核同后，以新完整fresh为唯一业务前像。slot0/arlen1707/Lv200/057、静止同点、8只storage1且无活动宠；所有服务关闭、无战斗/拾取/未知共享意图；仅原64/69写。全部三个能力（普通9004穿脱、独立1018、既有能力不被替换）核可信provider及当前公开值。必须有一个正常空袋格；唯一普通1018按fresh定位；装备槽6完整9004且可脱、synergy_level1..24，袋内不能已有另一个可混淆9004。
2. 正常equipmentUI选择槽6、预览/取消零89，再重新选择。root arm和dispatch两次核完整expected_item、源装备/首空/全资产。`/api/equipment/unequip` body是 `{epoch,equipment_slot:6,expected_item,request_id}`，**不传pocket_slot**：目的槽由服务器首空选择，根按fresh首空预期核。
3. 真实原序为 **85新增动态首空 → 33B BC03 → 自己8B(reason0)**，不是85→8B→BC。原pure资产状态assets_confirmed经session加stats_observed才公开confirmed。receipt需精确kind/epoch/actor/pocket_slot/equipment_slot/item/status=confirmed/assets_status=assets_confirmed/inventory_observed/equipment_observed/assets_confirmed/stats_observed及UUID，原记录8字段slot唯一重地址。仅完整原包与root回调均过才进入下一步。
4. 正常synergyUI选择新袋9004及fresh1018，预览应披露一件消费、升或降一级，取消零C3。再独立冻结选项；`/api/inventory/synergy-upgrade`严格六键epoch/request_id/material_slot/expected_material/target_slot/expected_target。唯一C3 00 target source。原C4 0或2/kind2/同target→材料85少1/清槽→目标85仅synergy_level±1，真实SynergyUpgrade逐包重放与完整public/全pocket一致。result2同样confirmed，立即结束施用尝试，绝不再消费。
5. 只有上一步confirmed且全部资产守卫过，正常EquipmentUI把实际±1后的9004穿回空装备6。body `{epoch,pocket_slot:<实际袋槽>,equipment_slot:6,expected_item:<实际后像>,request_id}`；新鲜当前能力/等级140及mask/被占用槽由现产品门核。唯一88，原85清袋→BC03→自己8A(完整实际9004)；不得用历史24阶穿回或要求原来14stats全恢复。
6. 三笔完成后硬刷新零POST/零新增zone写，当前两类实际收据保持原值，再唯一完成态resync。完整原66/67/68/44/4A/46重新核；新epoch仅64/69。root复用auth_progress及精确origin_close认领恢复后，完整资产复核，正常logout并核完整last_close。业务代码不登录/退出，不加第二次登录或第二次恢复。

预算root和driver双层：600秒；1 unequip / 1 synergy / 1 equip / 1完成恢复；零移动、购入、银行、回城、召宠、技能或其它业务。发送尝试前占用，即使HTTP/点击超时也不释放；一旦close/cancel已尝试，禁止再业务。服务/端口/来源检查仍由root处理。

## 4. 资产守卫必须分三段证明，再归一比较副本

建议在现 `refined_attack_assets.py` 增加独立命名入口（例如 `synergy_asset_observation(initial,previous,state,receipts)`），不改旧asset_observation(profile_id=876/877)默认语义。也可独立小纯helper文件，但不得复制认证/导航/浏览器驱动。每个record.before/after以及root arm/dispatch中间快照都要核，不能最终三笔相抵掩盖途中改变。

- **穿脱库存**：由实际EquipmentIntent+85+自己8A/B独立重放整个inventory，再只归一9004这一次pocket↔equipment6的完整八字段变化；非目标全部槽/count/option/synergy不动。1018仅施用阶段count−1，GP三段均精确不变。
- **穿脱角色**：wear_raw已逐包重放14stats、hp/max_hp、free_points、budget及appearance；新守卫核actual snapshot与重放完整角色相等（之后BD03需在同有限原窗口内按原包重放）。free_points保持，不能把全player或stats通配复制。保存每条BC33原文、14字段前/后及changed_stats、HP/MP下降、budget变化、appearance变化；仅这次自己装备事件时界内的真实BC字段可归一。下一阶段以该已证当前结果为基准，原证与实际变化保留，不声称属性公式/收益或vital持久性已修。
- **穿脱原窗口约束**：首次限定唯一85、唯一自己8A/B和一条33B BC03；如遇额外BC或其它经济/效果包，不靠wear_raw的“忽略”分支放行，应留原包停根审。正常自然BD03仅10/11且不下降、不越当前max；其它BD/BC来源、B8加点、45效果变化、BE/C4乱入等均单列拒绝。远端实体包不能成为自己的证据。
- **1018角色**：仅两袋记录变化；14stats/max/free_points/appearance/budget/effects全部保持，仅原BD03明确自然HP/MP增益可有界。原1018不发BC/BE/67/A4，不以出现这些包为此次正常证据。不要自动把“施用后BC”解释为本机制。
- **budget/位置**：stable_assets明确排除budget/cell/entity_id，必须显式保护player.budget与latest[0].budget一致；同entry固定owner身份、位置/target及静止。穿脱时budget仅能来自已审实际BC03，之后1018/空闲/刷新严格维持阶段值；恢复只能与最后已证值一致，不用移动来验证。world.skill_effects完整当前effect集另核，当前无effects；任何45尾段应停止另审，不沿旧876的特例。
- **八宠**：每阶段storage1:0..7、resource/generation/完整14stats/成长/equipment/所有decoded字段精确保持，实际120B与SHA保留。同entry原120B严格；跨entry只用既有matches_transfer_record默认readdress=False允许96..99，记录真实offset/before/after及原SHA，92..95/地址/其它116B不豁免。活动宠HPMP债务不借此关闭。
- **九timer**：精确原身份为袋940/1411/1412/1050/4225/1051、装备9315/9001/9485。9004 duration0，不属于timer例外；其它未知duration不放宽。跨fresh复用compare_inventory与T489类型：type2按有证wall预算、穿着type1仅有证online预算，未到期且不增加；保存完整原记录及计时差异。此次600秒内仍逐快照防回升/丢失，不能把全部duration重置或使用WearFlow任意物品elapsed+5门。
- 技能/点数、quests、原完整44/synthesis_techniques、XP/GP/全装备与背包其余字段由现完整projection+严格类型比较保护；额外初始sections完整性照entry proof，不能以只选三件物品代替全资产。

## 5. 810/T1215 → 新fresh的固定前件

固定引用 `docs/evidence/t1201-prepared-actual01` 原report SHA e11231c99abbcbc1f14a31be5668662d797253bb90c077deb2746302fe30d2dc、实际recovered810及refined_before_close810、原68时界、normal close811，结合T1208/root审计，不修改原actual。CROSS.compare_fresh可用这对last/entry直接复算；新的root adapter只负责明确已审引用和真实新clock，不能沿from_acquisition再要求已消费完的877存在。

T1215结果complete/console_logged_out/source_hashes_stable/evidence_stable全真，唯一19列SELECT四行已核：旧8593袋1×93、876袋15×9、旧201袋19 option2/1、实际新201袋20 option4/1，GP4164079835、877零行零量。旧serial7717507879908483079，新serial7717524501431918600为实际SQL读取；新fresh网络没有serial字段，不能编造网络serial互证。它是四行存档锚，不是9004/1018或全库存SELECT。其余库存/9004/1018/宠/九timer依完整810原entry与跨fresh规则；historical1018袋14×94、装备6/9004L24只作候选，fresh全部重新定位核同。

新deployment可能重启entry_generation；不得要求它大于旧810 generation，当前原66负责新代次，原保存/close链由root核。短期offline811仍可能被新部署观察推进，不能预写未来epoch；fresh只能来自root新认证并证明连续归属。

## 6. 拒绝、部分结果和恢复语义

- C4 0/2三证齐全：唯一正常完成分支，继续穿回后恢复/退出；降阶不是继续尝试理由。
- C4 5/6且全袋/全资产未变：模型rejected，材料未消费、9004仍在袋内。旧Flow.result会停并保留收据。首次合同若未显式授权“clean rejection_restore”分支，默认只root正常close；根独审后可单独有限穿回接续（仅一次equip，禁止1018/再次unequip），不要把拒绝改为业务成功。若root预先冻结该分支，必须核产品锁已释放、同代fullpreimage、所有收据/原C4/零85与余额保护后，才允许穿回并恢复，状态仍标rejected-restored。
- 缺C4/源85/目标85、wrongslot、L1伪2、非原子已改目标未扣源、HTTP未知/自动恢复：保留failed/unconfirmed/conflict和全部原证；**不得盲目穿回、再施用或在旧上下文显式resync。** root复用已有自动恢复watch/auth_progress，只认领已证明新上下文做normal close。之后若需恢复装备，另冻结最新fresh和实际目标/源映射，先独审当前完整资产，接续仅穿回，不补旧ACK、不重发1018。
- 装备恢复公开形状与精炼不同：`equipment_session.reset_shop_purchase_entry`把真实last_equipment_operation以prior_session=True保留；`inventory_operation`完成恢复后清None，inventory_previous只接受真实已有历史。新驱动必须按这两个真实契约核，不要求equipment_operation None，也不能拿prior_session装备收据当新88的confirmed。
- 超时/错误不取消原close权限：沿root `make_session`精确cancel自有selecting或logout，自有origin roles/epoch/retry/transport一致；metadata显式现16MiB helper，cleanup只读等待≤40秒。不得继承WearFlow额外relogin，不能把清理变成资产补救操作。

## 7. 最小后续改动与验收

1. 现driver增加上述一个可导入函数及有限内部组合/selection/equipment-proof/synergy-proof；复用Flow.cancel/result、wear_raw、refined_current/entry/interval；原main及875/311/319/876/877/5910模式保持。
2. 纯资产helper增加独立1018三阶段函数，真实EquipmentIntent与SynergyUpgrade逐包验证后才归一比较副本；不要泛开原profile枚举或旧normalizer。
3. root新专用var envelope组合现make_session与T1201 arm/dispatch/receipt封存/cleanup结构，替换精确action白名单和fresh参考，不复用旧877配置路径、购买逻辑或临时JSON字段。16MiB metadata、source/deployment/lease冻结及唯一操作权原机制不改。
4. 有限离线验证应包括：完整L24升25/降23两条三操作链、clean5/6停止、缺扣源但目标改变禁止穿回、wrongslot/partial/新68不补ACK、取消/刷新零写、完整原BC与非目标stats/budget/effects污染拒、八宠120B与九timer边界、完整后像恢复以及旧模式不变。原UI/backend尚在root集成独审，本报告不替代它们。

未知保持：当前1018配置由root另核，9004实际脱穿后的14stats/budget需实际原BC确认；首次1018无实服样本，不能声称真实概率、共鸣战斗收益、Windows或vital保存问题完成。这里只给可评审的最小组合合同，不执行原流程、不创建新driver或工作树、不写公共源码/文档/git。
