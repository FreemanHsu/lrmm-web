# T1120：下一新增操作——口袋宠物空槽穿装

结论：可立即独立实施**背包一件宠物装备 → 自有口袋宠物首个开放空槽**。这是目前没有玩家入口的具体新操作，不是已有宠物施法边界扩测。首版仅穿装；不开放卸装、换装、活动宠穿装、增槽、宠技能学习、自动购买。当前服务配置及 fresh 材料由 root 后续独立核，不能把历史758背包当下一次请求。无需第二账号、导航或新增研究驱动。

核验范围：main 09e56675 时本地源；13个原客户端/服务端有限窗口及二进制 SHA、双方分发表、旧镜像唯一3709静态行。没有网络/SQL/游戏/进程操作，没有执行原二进制、没有主库修改。`check.py` 可重现只读核验，`source-evidence.json` 包含窗口原字节/反汇编/来源 SHA；`check-01.json` 为结果。旧镜像只经已有白名单读取 s_item.frm/MYD，不访问账号表。

## 为什么选这一项

FEATURES D06 与有效 T273 合同明确：开放装备槽0..3及三装备字段已投影，穿装业务尚未支持；宠技能学习没有已核的宠物专用学习请求。T045 的4A/49/48是主人技能链，4B/4C/4E与4D/4F属于宠装备，不能混用。此次不扩大宠技能研究。

历史 `var/t1068-route02/report.json` 的 entered_111/epoch758 可提供真实离线前像：slot0 背包23为3709×1/duration36000，口袋5为1318/Lv200/variant0/capacity3、三槽空；6/7也空但首版不需要多个候选。当前slot2历史775六宠只有269开放1槽，背包未见该宠装备，因此不建议为当前slot2强行猜可用物品或购买。

旧静态配置3709「祝福银星徽章」：type7，require_level0，require_type/value0，equip_type9，equip_part0=1、part1/2=0，maxCnt0，duration600，duration_type1，restrict_type262。原客户端描述为装备时经验提升10%、在线计时；这是说明/旧配置，不是本次效果实测。历史包36000与配置600不得直接等同或擅自换算，穿装冻结**实际源duration**。原核心复制现有源的duration/到期字段，不凭配置重置。首版源count必须正好1（此为有限实现收窄，不宣称所有原版装备只能1），option/option_level/synergy/synergy_level 四附加值及duration必须符合冻结profile；不自动找同物品另一堆。配置原字节、客户端行见item3709.json/source-evidence.json。

## 原包和语义

|方向|精确正文|已证含义|
|---|---|---|
|发送|`4F pocket:u8 equip:u8 bag:u8`，4B|穿装，pocket0..19，bag0..79，equip必须小于该宠capacity且为空；原客户端扫描首个空槽|
|接收|原`85`库存绝对更新|选定源减1，单件源删除；独立物品证据，不代表宠物已装备|
|接收|`4E pocket:u8 equip:u8 item:u16LE duration:u32LE`，9B|口袋装备结果，无storage字段、无request ID，无完整67、无完整12B物品记录|
|接收|`BC actor:u8 stats:14*u16LE synergy:u8`，31B，actor=10+pocket|对应口袋宠的真实完整统计；不是活动slot0..2，不是主人actor3/33B|
|接收|`4B kind:u8 code:u8`，3B|kind1穿装拒绝、kind2卸装拒绝；不是成功 ACK，也不携带具体宠/源身份|
|仅辨识|`4D pocket:u8 equip:u8`，3B|卸装请求；本次不开放发送|
|被动接收|`4C storage:u8 slot:u8 equip:u8 reason:u8`，5B|装备移除；storage0活动/1口袋，不能替代4E穿装结果，也不能单独证明背包返还|
|计时被动观察|`3D storage:u8 slot:u8 equip:u8 duration:u32LE`，8B|装备时长刷新，原SendRefreshHenchItem；不能当穿装确认或新67|

原客户端 `481672..4816ba` 构造4F及三个u8；`481733..481769` 构造4D。服务端表 `812cdd8+(opcode-3f)*4`：4F→80886f7→C_Hench_Item_Euqip@80dc3a0；4D→80886e0→C_Hench_Item_Equip_Off@80dc490。客户端4E→4148c1→402b80，4C→4148d0→402c40，4B→4148b2→402d40。

`EquipHenchItem@80a73d0` 验口袋/背包存在、type7、角色/宠状态，调用 `EquipItem@8094570`。后者核原源有效、等级、require_type4按H+a8位掩码、同equip_type的前级依赖（equip_part0>1）、开放且为空；首版3709的part0=1跳过级联。不要把此掩码擅译成人物职业；未知profile禁候选。成功复制单件原记录，RemoveMyPocketItem(1,false)，发送4E，Refresh(true,false)，SendRefreshSTS。正常队列为85→4E→口袋BC，未见BE金币扣费路径。顺序及同目标绑定都需实际RX收据，不能用时间相邻替代。

已走到该原处理器的非零返回发送4B；code1对应槽不可用、code2包含要求/状态拒绝、ff包含无效源等，UI保留原数值和有限文字，不能声称某一个原因。**静默不等于拒绝**：原成功没有通用成功ACK；连接/更外层路由/丢失观察/未知写入等可能令网页没有归属收据。超时或HTTP失败进入unconfirmed/may_have_sent，绝不重发。4B无对象号，只有本代唯一请求、未出现矛盾资产事实才可归属；未知kind/code只展示/冲突，不能假成功。

## 67 与 current／恢复边界

`PetView` 已保留完整原67+120B：record101=开放容量；item在102/108/114各u16，duration在104/110/116各u32。origin.record_hex/raw_hash必须始终是实际收到的67。4E只派生 current.view 的一槽item/duration并使统计等待真实BC；不得改写origin、制造67、加新raw_hash或把容量加1。口袋BC更新14统计/HP/maxHP/synergy后才恢复stats_current；它仍不是完整67或存档ACK。当前 PetView.updated_stats 只允storage0，需显式增加受控口袋方法，不能放宽所有actor。

root公共接线当前缺4B/4C/4E、3D捕获/投影，也忽略BC actor10..29；现有owner分支只接受actor<3、随后BC分支仅actor3。须先解析再原子投影，再observe意图，保存实际before/after与RX序号。4C/3D是被动状态事实；即使首版不开放卸装也不能把它们当未知穿装成功。若意图中发生移除/时长不合界，保留原事实并转冲突。

重载页面零POST。一次正常resync后，新的66/完整67枚举/68屏障为新origin；将新current装备与旧已观察current核对（目标item不变、duration按已证时效界/真实3D记录），其余宠原字段严格比较。不拿穿装前origin尾18B与恢复后的目标装备要求全等，也不扩大T373跨entry96..99例外。所有生命/统计变化单列；Refresh/SendRefreshSTS可把当前HP/MP夹到新的max，不能把这类变化统称零资产或擅自归入既有持久债务。恢复看到装备只能称重入图观察，不能称SQL保存或永久身份保证。

恢复边界不需要业务卸装。正常close→另fresh完整入图确认是本操作有限闭环。若要回退资产需未来独立4D授权及背包容量/前级依赖验证，绝不失败后自动卸装。原卸装会AddMyPocketItem并4C/BC，非本次实现范围。

## 进入实施前必须冻结的共享合同

建议root先定这些最少字段；以下为待冻结设计，不冒充既有接口：

- 请求：`request_id`规范UUID、当前public epoch/entry_generation、pocket_slot/equipment_slot/bag_slot，完整expected目标与源。目标包含storage1/slot、lifecycle generation、revision、origin及完整view/stats_current；源为当前八字段库存记录（slot/item/count/option/option_level/duration/synergy/synergy_level），另固定来源容器pocket，不能由客户端提交profile权限。冻结角色name/type/entity_id及内部选角绑定、当前entry/world/stream。
- 服务器能力：明确profile_id+配置来源SHA/版本、type/requirements及所准物品；保守单件源/首空槽。unknown能力、非fresh源、非完整67屏障、retired、不current、空槽无效一律不可预览/发送。所有20口袋与完整背包/金币/主人装备/技能任务作为保护前像。
- 单operation：kind/request_id/status、epoch/entry_generation、完整frozen源/宠/槽/profile、write_started/may_have_sent、实际write/RX序号、inventory_before/after、equipment_before/after、stats_before/after，以及独立85/4E/BC/4B的原观察（未见为null）。pending/confirmed/rejected/unconfirmed/conflict；confirmed须85精确减1+4E精确目标item/duration+后续同代口袋BC统计齐全。不是用HTTP200、单85、单4E或未来新67补造旧确认。
- 全量history与当前operation分开；历史终态不降级、不跨epoch嫁接。重复/错槽/错源/乱序/4B与资产矛盾保留原事实。SSE先于HTTP、旧promise不覆盖新流；取消只有本地零POST。UI显示“已穿装/统计已更新”以及实际时长，不宣称经验增益已实测。
- 双向共享锁：复用生产`check_shop_idle`全链、`check_skill_idle`、owner lifecycle busy与inventory reservation/经济槽，不另造锁系统；shop、物品、宠召唤/收回/复活/移动/合成/技能/战斗/拾取/仓库/对话均互斥。末次prewrite在自己预约下只豁免自身token并重核所有其它owner，勿照抄EquipmentSession旧_other_idle不完整子集，勿busy→兄弟aggregate→自身递归。站定/party current、源与目标generation及profile在dispatch前再次核。

八字段按实际gateway/gameplay.py的item_record与inventory_entry核对；group不在该原条目内，不能以虚构plus_value替代synergy字段。API结构仍由root冻结。

## 最小文件归属与有限验收

1. root：公共原包捕获/codec分流、PetView/PetLifecycle/OwnerPetSession口袋装备与统计/3D派生，Standalone API/MRO/provider/锁、world-player/HTML正常宠详情接线与真实驱动模式。新67与派生current的原证边界由root统一。
2. 模型交付：新增 `gateway/pet_equipment.py`（只4F发包、严格事件）、`pet_equipment_intent.py`及各自unit；状态归属、三证、拒绝/未知/终态；不写公共投影。
3. 会话交付：新增 `gateway/pet_equipment_session.py`及unit，给root显式注入/observe接口，原权限/代次/共享忙/私有sender，不自行改Standalone。
4. UI交付：新增 `web/pet-equipment-ui.js`、JS测试，正常宠详情首空槽/源预览、取消、确认一次、逐证状态/历史；root挂DOM和旧UI busy。三组件可在冻结合同后并行，不建立新驱动栈。

离线重点：真实二进制窗口/原67 fixture、单件85删除、三证各缺一、错口袋BC与主人/活动BC、4B拒绝/未知、部分事实后静默、先SSE后HTTP、同代替换、迟旧epoch、4C/3D冲突、完整history优先自身request、最终共享锁。随后既有正常页离线helper隔离验证。

首次真实由root另起有限授权：fresh角色/配置及所有资产→选一只空槽宠和实际单件3709→预览/取消零POST→一次4F→原85/4E/BC与完整保护资产→硬刷新零POST→一次正常恢复完整67/68→正常退出。先不召唤、不战斗、不经验测量、不卸装、不改装、不买装备；若当前无材料则停，不能替换历史槽或自动买。此调查已闭合到可实施合同；未证明当前材料/当前配置/真实拒绝/时间精度/经验效果/Windows对照/SQL保存。
