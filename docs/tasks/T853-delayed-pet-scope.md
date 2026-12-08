# T853 · 56项延时普通药扩展到自有出战宠的有限核对

状态：**静态机制范围已确认，可进入隔离实施；尚未实现或新增实服验收**。只读基线`eb13619`；核读时root HEAD已至`5ee3690`，本任务涉及生产文件对基线无diff。仅写本记录与`var/t853/`，未提交、未改生产/共享记录、未读取凭据或新查原数据库、未操作实服/浏览器/服务。

## 结论与证据定位

T846/T849已确认的**固定56项均可扩展至当前自有出战槽0..2**。不能把provider的`target:3`直接当原客户端禁止宠物：它是目前角色能力的投影；原客户端SCT零基列8才是目标类别，本集合全为1。此结论不推广至未知type2、其他delay非零项、持续/复活/随机/复合效果或他人宠。

|待定点|复用证据与确定结果|
|---|---|
|原客户端入口|T846归档`accepted[*].client_row[8]`，56项全为字符串1。T743归档`assembly.client`的`004332c6–004332fe`检查actor kind2、owner ID等于本机主人、item目标值1，取得宠活跃槽后调用`0046ce20`。宠面板`0048ae2c–0048ae79`已有同发送器锚；未新做Windows操作。|
|目标范围/归属|T743/T846有界`HZC_Request_Use_Pocket_Item@080e0410–080e04be`及`UseMyPocketItem@080bd908–080bd958`：target3分到主人；0..2选择当前连接XHERO自身`slot*0x554+0x210`，须occupied；不是宠资源ID、口袋槽或任意actor。维持API的slot/generation/resource严格身份。|
|等级/种族|`080bd6a3–080bd6ac`是主人等级与item require_level比较；本56均0。`080bd924`拒require_type3，`080bd987–080bd9a9`仅type2才核宠种族；本56 require_type/value均0。该有界宠分支未见另一个宠等级要求，不应加技能mask或猜种族门禁。|
|状态/记录|56的restrict原值0/11/14/15，bit4/7均0；`080bd965–080bd981`要求宠死亡状态是否等于1与bit4相符。沿已实现有限status0（variant0）、允许HP0、maxHP>0、MP/maxMP可0。源严格原八字段，count1..999、附加/时效/协同全0。主人正常可用、完整入图、地图/内部状态等隐藏前置不被profile豁免。|
|结果|同T743：`080bd9af–080bda49`取type1效果，加值经LimitWord及宠SetAsyncSTS；`080931c0–08093293`夹宠自己的maxHP/maxMP并发`BD active_slot stat value:u16`；`080bdbd0–080bdbf0`扣1，`0809f940–0809fa7a`发源85。请求仍`84 source_slot active_slot`。满值仍消费且排BD；预览不证明因果增量。|
|恢复|沿T745/T748当前成功OwnerPet归约身份和85+对应BD双证；主人BD03/其他宠/错误属性不补证。67/68/BC、换代/死亡/entry失效结束旧意图为不明；历史只读，不用恢复属性补ACK，不重发。此次无需新结果协议。|
|主人/宠共用时间表|T846 `assembly[client:0046ce80-0046cfec]`：`0046cf2c–0046cf39`按源item ID查询同一全局`019f74b8`，在组84/目标之前；`0046cf98`发送返回后`0046cf9d–0046cfad`仍只按ID登记，目标没有分流。`004a2bb0–004a2bd9`容量0x14=20，键不含目标/槽。主人→宠、宠→主人、宠→另一宠的同ID均共享；不同ID也共用总容量20。|

延时的严格`elapsed > delay`、105..966ms、发送前预留/返回后保守重记、同主人跨epoch保留及启动>966ms策略均沿T846–T849。原零delay也有后续tick语义、多个到期项压缩/满表原Windows边界仍是原欠项；此次不扩大或声称已解决。旧10项维持现有兼容行为，不借此重启研究。

## 最小实施接口

1. **独立宠profile门面**：保留旧10项`ordinary-own-active-pet-stat-zero-delay-v1`不变。显式冻结此次56 ID集合（可与固定candidate集合做等价断言），仅调用T849可信`delayed_consumable_provider.profile(item)`取得已核配置副本；不直接使用未批准candidate，也不无条件映射未来所有`consumable_profiles()`。新ID为`ordinary-own-active-pet-stat-delayed-v1`，只把能力`target`设为`own_active_pet`，保留准确stat/amount/client_delay_ms/configuration/effect和T849当前配置证据，补T853宠分支证据与`live_pet_use_verified:false`。不要覆盖或伪造角色`live_use_verified`为宠实测。未知ID、非本族配置不开放。
2. **复用现PetStatItemUse**：`ordinary_consumable`已对当前56提供严格源记录校验，无需另写经济模型。`pet_consumable_profile(s)`增加上述有限集合；`PetStatItemUse.public()`目前硬编码全局旧PROFILE_ID，须改取冻结的`self._profile['profile_id']`。量、属性、两证/终态/RX/当前身份逻辑原样复用；API body不增加target选择或delay字段。
3. **共享计时接线**：`pet_stat_session.capabilities()`投影`client_delay_ms`（旧0/新精确值）。`use_pet_stat_inventory()`完成同ID旧收据查询、历史/共享锁/源宠前像验证后，在submit前调用同一个`prepare_stat_item_delay(operation)`；`pet_stat_item_writable()`在现完整前像条件上并入`stat_delay_writable(operation)`。`standalone.submit_economic()`当前两处仅`isinstance(operation, StatItemUse)`才调用`mark_stat_delay_write`与finally的`finish_stat_delay_send`，须同时包含`PetStatItemUse`。**不新建pet gate、不二次init、不按目标分表**。现`StatItemDelaySession`已按主人隔离，直接复用，旧请求查询应先于时间门禁。
4. **正常页面**：现`web/pet-stat-item-ui.js`的ROWS/profile/receipt固定旧10与旧profile ID，必须扩展有限新族识别，否则后端有能力页面仍无法交付。沿已有“给出战宠使用”入口、预览/取消/一次确认/旧历史；读取同一`world.consumable_delay_state`并复用其epoch/单调剩余时间规则，增加间隔提示与确认前重核。计时归零只重绘，不自动POST、不清pending/unknown。新族缺失/畸形/旧epoch计时状态须关闭。优先共享现GameplayUI计时解析/剩余时间接口，避免两份到期规则；此为实现建议，由root统一本次公共接线。
5. **契约记录**：root实施后更新CONTRACTS中“只开放十个零延迟”及T847–T849的“尚未开启生产”历史措辞，清楚区分旧10、已支持主人56、待新增宠56。本任务不并发改这些共享文件。

## 必要有限验证与保留欠项

实施专项只新增：56固定映射/配置副本隔离/未知拒绝；新HP/MP代表×当前宠槽/实际84目标字节；新profile回执识别；同ID主人→宠、宠→主人、宠→宠跨源槽共用20项表，恰delay仍拒绝、delay+1可用；旧ID查询期间零重发；write等待时gate变动拒绝、已可能写出异常保留原owner门禁；恢复保留未到期表但不补双证；UI新族计时缺失阻断、取消零POST、单次确认。原双证反序/源完整记录/身份守卫等已有T745/T748可复用，仅回归受改动接线，不重跑全套原族研究。

静态与配置证据已足以实施；**实际新延时宠用药、MP真实效果、拒绝/未决与恢复仍未新增验收**。root后续可选择现有可得代表做一次完整可玩流程，不需逐ID实服。隐藏状态静默拒绝只能不明，超时不能视作“未消耗”或重试依据。

T747/T751 **宠HP真实双证后恢复回退**继续保留：物品985→984与HP→60724曾实际确认，恢复/重登HP回到41301；原包/解析已核，保存/加载运行时边界原因未定。扩展延时族不能掩盖该债务、不能伪造HP持久化，也不必让该未决原因无限阻塞已确认机制的隔离实现。任何本批实际资产未知仍由root优先闭环。

## 本次复核材料与停止

已读CURRENT、CONTRACTS相关段、T743/T745/T746/T846任务及T743研究、T748独审/T751欠项；证据索引为`t744-milestone-cleanup.json`（T743）、`t747-milestone-cleanup.json`（T745/T746）、`t748-pet-stat-independent.json`、`t846-delayed-source/manifest.json`及verification。生产文件名实际为`pet_stat_consumables.py`/`pet_stat_session.py`，不存在任务简称pet_stat_item*.py。

`python3 -B var/t853/check_scope.py`只读三个既有JSON与provider，校验原证hash、56目标列/有限要求及provider既有对应，不重新查询或整套解析56配置。三个输入SHA：T743=`eedd532eada0a5b4714494495aa67c612411ae865fcf9f27266d23cece5f067e`；T846=`25de3aeeb281be6736efc7c9989632184c6430ee59730a8082b353876dfa2c79`；T849=`dacee8afe73d1a5125163ac0bf6838170f77a4cabf4bbcc5226a990f05923902`。输出`var/t853/scope-check.json`包含逐项精简结论及来源。不是新实服、原EXE执行或产品测试。

本任务交付后停止；无worktree/分支/后台进程，无外部操作。唯一未跟踪复现材料在`var/t853/`，root归档后可按里程碑管理；没有修改或删除其它产物。

执行结果：上述scope脚本通过（56行），文档空白检查通过；没有新增产品测试或重跑已有全量。独有脚本2877字节，SHA256 `0e15bb3fbf90a0292beeea475e0c49aefbecfb7ca35fe7b203a498cbb49e9b8e`；输出10310字节，SHA256 `8afafc9c70c76b1a5c1b21cf27bd3c7a1b53c41b2317eaa386f53b788650f967`。
