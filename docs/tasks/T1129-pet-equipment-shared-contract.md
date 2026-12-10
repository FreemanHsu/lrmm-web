# T1129 · 口袋宠物空槽穿装公共合同

共同基线为本合同提交（父255dd4f6）。root负责公共接线/集成/正常页面/实服；T1130纯模型、T1131会话、T1132组件分别独立codex工作树，均无网络/实服/SQL/浏览器/服务/共享缓存权限。既有Astra/high上下文继续。每项交付有限commit、原失败/日志/指纹和明确边界后停止待根审；不得改公共文件或跨树实现。

必读当前CURRENT、CONTRACTS有效索引、FEATURES宠物/装备双队列、T1120完整report/source-evidence、T1124 codec、T1126投影、T1127 REVIEW、T1128当前配置及实际适用AGENTS；按需读旧设备/复活适配。没有新的业务假设或实服授权。

## 原协议与有限范围

T1120确认唯一4F请求`4F pocket:u8 equipment:u8 bag:u8`；成功依次85背包减1、4E完整装备字段、BC actor10+pocket完整14统计及synergy。没有整体ACK、金币费用、自动回滚或完整67。4B kind1/code1,2,255是已知拒绝数字，保留原值，不猜细分原因；4C/3D只投影被动移除/时长，无背包返还证明。4D脱下业务、交换、活动宠穿装、扩容及其它物品留矩阵欠项。

首批只可信3709，实际普通单件(count1，option/option_level/synergy/synergy_level全0，duration为正u32)。内部provider来自T1128，49数值字段与固定profile严格核同，不收HTTP配置。实际duration来自当前八字段源，禁止用配置600重置/换算。目标当前完整口袋、variant0、stats_current、HP>0、等级满足profile，equipment_slots1..3，**首个已开放且item=0/duration=0的槽**，闭槽不算空槽。额外活动宠不禁止，正常被动包仍须投影。

历史slot0袋23的3709、口袋5的1318仅候选，后续root必须fresh全八宠/背包/资产；不可自动买、召唤或重新准备旧经济操作。无经验收益、保存或Windows等价结论。

## 唯一公开API、能力与收据

POST `/api/pets/equipment/equip`，精确八字段：
`{epoch,entry_generation,request_id,pocket_slot,equipment_slot,bag_slot,expected_pet,expected_item}`。
所有整型严格且有界，request_id沿既有1..80安全字符；expected_pet是world.pets['1:n']完整公开行（包括origin/raw/generation/projection_revision/stats_current），expected_item是当前完整八字段。最终写入前再核完整对象、profile、角色/context、epoch/entry/zone与共享锁。

状态顶层：`pet_equipment_capabilities:{items:{'3709':{item:3709,profile_id,required_level,source_count:1,duration_type:1}}}`；未知/无可信profile则items空。`pet_equipment_operation`当前/同角色历史或null，`pet_equipment_operations`本epoch请求收据数组。SSE `pet_equipment_operation`携带`operation`。公共终态统一pending/confirmed/rejected/conflict/unconfirmed；prior_session仅新入图的历史附加true。

纯模型public精确基础字段：
```
{kind:'pet_equipment', request_id, epoch, entry_generation,
 pocket_slot,equipment_slot,bag_slot,source_generation,profile_id,
 expected_pet,expected_item,status,
 inventory_observed,equipment_observed,stats_observed,partial_observed,
 observations:{inventory:null|{sequence,source_after:null},
 equipment:null|{sequence,item,duration},
 stats:null|{sequence,stats:[14],synergy},
 rejection:null|{sequence,kind,code}}}
```
partial_observed为至少一项成功证据但非confirmed。每个success证据只由真实首次有序包产生；终态锁存，后续timer不能改历史收据。rejected仅唯一已发pending、未发生任何成功证据、资产全未变的4B(kind1/code1,2,255)。未知码/错kind且无成功证据为unconfirmed；已有成功证据后任何4B为conflict，不能装作无消费。恢复/新完整67或68只可unconfirmed，不补旧ACK；没有赔偿/重发。

## T1130 模型接口与归属

只写`gateway/pet_equipment_intent.py`、`tests/unit/test_pet_equipment_intent.py`、`docs/tasks/T1130-pet-equipment-intent.md`和独占var。

```
PetEquipmentIntent(request_id,pocket_slot,equipment_slot,bag_slot,lifecycle,*,
 expected_pet,expected_item,inventory,gold,sequence,entry_generation,profile_id)
.payload -> exact bytes4F
.public() -> 独立JSON副本，含status
.observe(body,before,after,epoch,sequence,*,inventory_before,inventory_after,
 gold_before,gold_after) -> None | terminal status
.finish(status='unconfirmed') -> latched status；只允许unconfirmed/conflict
```
生命周期必须真实PetLifecycle，expected_pet由owner_pet_session._rows映射验证；copy.copy(before).apply重放适用宠事件，完整比较实际after，不能用伪造局部字典替代。inventory85/68及owner8A/8B、BE复用已存在精确parser，非owner8A/8B不得改本人资产。尚无actor参数时此类实际库存改变保守conflict，不以远端包伪造证据。所有畸形/伪造before-after原子raise，旧epoch/sequence先隔离，返回None；输入及public不泄漏可变引用。

成功严格85(mode0/目标袋槽真实删除)→4E(同口袋/首空装备槽、同item、同actual duration)→BC(同actor10+pocket，完整stats/synergy)；三项全部且代次/origin不变才confirmed，不预测属性效果。重复/乱序/异目标交易包、源或金币变化、目标退休/新67均不能确认。其它合法非目标宠统计/被动包可按真实生命周期重放维护连续前像，不借它们确认目标。目标普通BC可更新待发送前像，但pending中未先4E不得算成功。完整入图packet结束旧意图。未知库存变化保守conflict；本批不扩通用timer豁免，也不改原包。

覆盖真实codec/生命周期原fixture而交易均synthetic；正常三证、独立拒绝/取消无sender、三种部分/乱序、错源/未知、陈旧/原子性、新67不能ACK、非目标合法活动BC、代次/context、source duration与原67保持。

## T1131 会话接口与归属

只写`gateway/pet_equipment_session.py`、`tests/unit/test_pet_equipment_session.py`、`docs/tasks/T1131-pet-equipment-session.md`和独占var。依赖T1130模型，可先基于合同编写；测试真实模型须等该交付，可临时只读导入交付树，禁止提交stub。

`PetEquipmentSession(EquipmentSession)`，root稍后将GrowthSession父类换成此类。沿init/reset/invalidate_shop_purchase链初始化和管理独立pending/requests/operation/history/context/uncertain。接口：
`_pet_equipment_profile(item)`默认None；capabilities/view/operations三方法分别`pet_equipment_capabilities_view`、`pet_equipment_operation_view`、`pet_equipment_operations_view`；`async equip_pocket_pet(obj)`；`observe_pet_equipment(body,before,after,gold_before,gold_after,*,inventory_before,inventory_after)`；`check_pet_equipment_continuity()`；`abort_pet_equipment()`。

私有状态前缀pet_equipment，pending记录含context、owner_context、pure、write_started、receipt。同ID同完整意图只读返回，异义409；256请求上限不淘汰。既有request_lock + actual send_guarded；最后guard重新建立pure以真实RX floor为准；3s发送/3s结果界限复用现有风格。异步陈旧callback不能碰新entry/context/请求，取消未知也只能封账+自有恢复。已知rejected无资产可释放；unknown/conflict保持锁并走现有自有resync，不重发。先正确释放/保留原历史，再reset。

共享锁：check_shop_purchase_idle调用super并检查自身pending/uncertain。检查其它owner时不得复制旧EquipmentSession不完整的显式门列表。使用**仅同步作用域**的私有own-reservation token：guard内暂设为当前pending确切对象，调用完整self.check_shop_idle()/skill及既有必要门，finally还原；自身check仅在token is pending时豁免自己；不允许await/其它owner豁免。初始准入无token。若代码证明有更直接无递归方法，先报告root调整共同合同，不默改。

完整pets/skills/inventory入图、owner一致、健康角色和权威静止位置沿既有_ready；不依赖NPC开窗。正常packet投影后才观察模型；wholeowner snapshot/库存/金币连续性不允许漏包；合法非目标生命周期变化由模型解释。profile用当前49字段严格许可、所有前像冻结。重连旧请求只为同角色历史；没有新请求造旧ACK。

测试既有真实Session MRO可在测试中创建根类，不改公共Growth；精确API/副本/重复ID、finalguard竞态、sharedbusy(含Growth及其它经济门)、拒绝释放、超时/取消/迟到、context换代、真model三证、正常恢复历史。未依赖公共注入时profile默认None须拒绝。

## T1132 正常组件接口与归属

只写`web/pet-equipment-ui.js`、`tests/js/test_pet_equipment_ui.js`、`docs/tasks/T1132-pet-equipment-ui.md`和独占var。不要改world-player/html/css/live-connection/资产清单，由root接。

导出`window.PetEquipmentUI`，constructor(view)，view含`live`(ready,epoch,generation,pending,post,refresh既有接口)、`getEntry()`返回当前entry_generation或null、`externalBusy()`同步bool（root提供纯其它owner门，不递归本组件）、`itemName(id)`可选普通名。方法`sync(state)`、`event(event)`、`clear()`、`paint()`、`confirm()`、`cancel()`，只读getter`busy`仅本组件flight/request/unknown/pending等。DOM固定`pet-equipment-source` select、`pet-equipment-target` select、`pet-equipment-preview`、`pet-equipment-status`、`pet-equipment-confirm` button、`pet-equipment-cancel` button、`pet-equipment-receipts`容器。source/target onchange产生纯预览；disabled候选有可读原因；不需额外按钮。

通过正常world/inventory/pets和可信capabilities选普通3709源与当前存活口袋首空槽，列出源袋槽/数量/actual时长、宠名/口袋槽/装备槽，取消0POST。确认时唯一UUID和完整八字段请求；epoch/stream/world对象/entry/来源代次/完整前像/profile/local及externalBusy最终同步重核。发送不乐观改任何资产，按钮不能重复发送。三证进度显示实际收到，明确未确认不会重发，不把配置描述10%经验当实际收益。已知rejected保留原kind/code并可新意图，unknown锁存。HTTP/SSE先后顺序、重复终态、旧ID/旧连接事件隔离；same-epoch全状态覆盖不能降级终态；新entry历史不能补ACK。实际角色/掉线由现有host刷新，不自建socket或timer业务。

测试组件正常三证、预览取消、缺能力/不完整/死宠/闭槽/满槽、源变/代次/stream/entry最终检查、sharedgate及无自锁、先SSE后HTTP不能回滚、异ID、unknown/no retry/新entry历史。node测试有限；root另做正常页面隔离Chrome及后续真正实服。

## root集成与验收

顺序审查/集成纯模型→会话→组件。root负责Growth MRO、Standalone provider/API/state/原包capture/owner分派(before复制/after真实投影)/连续性、LiveConnection whitelist、world-player全量与事件/共享互斥、HTML/CSS/manifest/正常窄屏。尤其BC10..29先走OwnerPetSession，4E/4C/3D/4B也按同所有者边界；未知消息保留脱敏诊断，旧0..2与player3不倒退。所有原始67始终来源证据。

适当相关回归与完整默认里程碑后，root只在核自有网关、加载SHA、操作权和当前全资产后部署/实服；不杀共享进程。复用现有OwnedSession、登录、刷新、恢复和资产核验，后续准备文档独立记边界。新真实4F/85/4E/BC、正常取消/刷新、完整新67与资产保存区分报告。局部穿装不结束持续目标。

## 本批根集成记录（未加载、未实服）

T1130 e14cfac5→ec499151、T1131 ba31f382→150e55c1、T1132 a265520a/346e738d→d0908304/05c00be7已顺序集成。root公共接线新增正常API/能力/收据/SSE、每个成功投影包的真实before/after、口袋BC及4E/4C/3D/4B归属和普通页面选择/共享互斥。首次正常请求完整UTF8为1487B，无需扩大HTTP正文上限。

根验129相关后端、26组件、12套相邻JS均通过；正常Chrome使用既有T342静态隔离外壳、真实模型生成四份收据和生产LiveConnection/页面，7场景覆盖缺能力、取消零POST、唯一发送及共享锁、三段投影/迟HTTP不降级、源变零发送、未知无重发、430px两select无溢出；截图已人工查看。浏览器/随机静态服务正常关闭、源SHA稳定，所有交易明确synthetic且无真实API。

保留原失败：root draft01断线85后公开receipt仍pending，对应T1131原session02；修后根4项与129组通过。T1132 original来源地址限制在召回派生case25/26失败，追加fix后26/26且真实模型四份公共收据仍接受，旧pending均被拒绝。系统python缺playwright只属运行环境，改用项目.venv，非产品回归。证据与各子独占产物已复制evidence/t1129-pet-equipment-integration；原树仍保留，待整体验收后归档清理。

T1134公共独审已完成无新阻塞：实际MRO/Connection两探针及真实JS原型/根gate/SSE有限断言通过，源SHA稳定；临时JS探针缺shared字段的原失败保留，非产品故障，见evidence/t1134-pet-equipment-root-review。当前自有网关仍加载9f74c741，本批无角色登录或4F、资产动作。完整回归正在运行，后续fresh加载/实际流程继续，不能据本记录标完整客户端完成。

完整默认第一轮：8184项运行、1 failure/1 error/7显式skip，执行源1772项SHA全程稳定，原整轮失败保留evidence/t1129-default-failed01。两处为新增覆盖后的旧验证约束：test_equipment_session仍将BC10当未知且允许错误角色布局，现在unknown边界改4/9/30/255，另测10/29错误长度原子拒绝且不污染角色；check_npc300_guidance_save导入的PetLifecycle新增codec依赖，SOURCE_NAMES补精确gateway/pet_equipment.py。未为测试放宽产品解析。38项相关复验通过，后续JS尚未在原set-e命令执行，重新运行完整默认组。尾部mock浏览器失败JSON属于原cleanup测试，不是本次实际Chrome故障。

固定51e2f0e6默认第二轮：8185项运行、7明确skip；后续JS/地图/画布exit0，1772执行源SHA稳定，可选原资源JS检查的skip也不计通过。记录evidence/t1129-default-51e2f0e6。T1136已按fresh独占离线核验正常替换自有旧网关，211后端/274缓存/34HTTP核同、offline787、零游戏POST，部署操作权released；不把加载当首次实服穿装。T1137继续组合既有正常登录/刷新/恢复流程，原角色资产与活动宠生命保存债务不变。
