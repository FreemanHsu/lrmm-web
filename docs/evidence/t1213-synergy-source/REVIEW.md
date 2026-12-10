# T1213 · 普通1018原机制合同审查

**关键纠正：1018不是对宠物使用。** 原名称「宠物共鸣阶升级药水」对应的是**背包内装备共鸣等级升级**；原说明明确“抹有共鸣效果药水的装备上可以擦拭”。玩家选择材料后进入物品目标模式3，发 `C3 00 targetPocket sourcePocket`。八只宠物都不在目标域，不能新增宠物API或把PetView.synergy当升级字段。T1209只有候选建议，本报告以原分派纠正其尚未证实的目标假设，原文件不改写。

普通1018对合法装备的 `synergy_level=1..24` 裁决为+1或−1；0拒绝，上限25及以上拒绝。当前810恢复袋19/201 option2/level1、袋20/201 option4/level1的**synergy_level均0**，不合格；普通201即使已有也同样不合格。现有9004装备槽6的共鸣等级24可作为未来正常脱下后的候选，未执行setup。本批无当前SQL、游戏请求、网络/浏览器/服务、凭据读取或公共代码修改。

## 1. 原证闭包与范围

`source-evidence.json`保存21个有限原指令窗口、原字节/逐窗SHA、准确分派、3个完整原item行及client目录行、810候选快照引用。原文件全SHA已重新核同：

|原源|SHA256|
|---|---|
|MixMaster.exe|666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a|
|client-disassembly.txt|baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e|
|ZoneServer|5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb|
|ZoneServer.asm|dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea|
|item.sct|57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323|

静态镜像仅通过既有RawExt/rb读s_item.frm/MYD、s_ItemEffectiveData.frm/MYD四白名单原业务文件；各全SHA核同T011/T1209。未读账户、存档、配置凭据；不声称整镜像SHA。1018、201、9004三个item源offset分别130935、26262、541475。1018完整原行与T1209逐项核同：type4、maxCnt999、equip_type7、price1000000、restrict_type2，其余数值0；该原effects表定向匹配无1018行。这个分支不调用GetEchData，不需要编造效果表记录。当前运行item表未在本批查询；原静态证据不能标current_verified。

1027、3746、4515明确排除；不扩共鸣添加/删除/换型、其它升级物品或整套随机数学。

## 2. 正常原UI、目标域和确切请求

- EXE `0048404b..004840ed`记录真实源袋槽019ec168及item ID；equip7在0048408a比较后跳004840e1，设置选择模式019ec161=3。equip3/5才进入模式4宠物选择。这里只证明已有普通使用入口后的选择状态，不据静态代码杜撰必须双击/右键。
- EXE `00487533..004875c2`要求目标物品格存在/未锁、物品选择模式3、材料type4，允许equip7；`00487619..00487681`组C3、mode0、目标袋槽、源袋槽并发送一次，再清选择状态。额外rarity200→100提示门在004875c2..00487619；1018原rarity0不进入该门。
- EXE `00487279..004872d8`的宠物目标分支要求模式4且equip3/5；1018不进该分支。
- ELF C3分派表 `0812cfe8`=08088aec→`HZC_Request_Enchant@080dd300`。依次ExtractByte(mode,target,material)；mode0调用`UseItemToItemPocket@080bc6c0`。目标和材料都是0..79背包槽；无NPC、数量、等级、概率、GP、宠物ID或native request ID。
- 材料type4/equip7经表 `0812dedc+7*4=0812def8` →080bc8f5→`SynergyItem(target,material,7)@080a8070`→`SynergyUpItem@080a1440`，不走EnchantItem或EnchantCore。
- `UseItemToCorePocket@080bd2d2..080bd316`仅分派equip3/5；硬造C3/01给1018不会进入该升级链。模式3是客户端选择状态，**不是线上的C3 mode3**。

纯合成向量：假定将来合法目标在袋21、材料在袋14，`c300150e`。这个向量没有发送；21是本次历史库存首空，仅用于离线检验，未来必须动态重新确定。

## 3. 服务端资格与上限（不借物品名推断）

`UseItemToItemPocket@080bc6dd..080bc7b9`：两个槽<=79；地图flags位0x08拒绝并系统提示5；主人死亡标志+1aed7==1、内部状态+b8>2、+1d839!=0则静默退出。两个GAME_ITEM_DATA均IsValid(false)，材料必须type4、equip_type<=9，再准确分派7。内部两状态不猜业务名称；当前经济锁/online/移动/战斗守卫继续保守维护。

`SynergyItem@080a808b..080a8196`：目标原配置必须type1；equip_part0/1/2每项为0或<=10，任何非零>10返回result5。该代码允许三项全0，不凭“常规装备”语义追加非零原规则。第一实现仍可严格限定可信普通9004、count1、duration0及已证配置，不能泛开全部type1。

`SynergyUpItem@080a1467..080a14b8`读取**目标物品实例+0x19**（网络8字段中的synergy_level），不是option_level、不是宠物等级。只从材料restrict bit6决定是否传入保底阈值10000。普通1018 restrict2该位未置，传0进入随机分支。

`GAME_ITEM_DATA::UpSynergyLv@08064560..080645e4`：

|前像synergy_level L|结果码|目标变化|材料消费|
|---|---|---|---|
|L>=25|6|不变|无|
|L=0|5|不变|无|
|1<=L<=24，随机门通过|0|仅synergy_level=L+1|1件，仍须实际85|
|1<=L<=24，随机门不通过|2|仅synergy_level=L−1|1件，仍须实际85|

上限来自全局g_cOptionConvert+0x10：构造器 `0806b010..0806b03d`和另一构造器0806b0f0都写0x19=25，启动080e9f32以09100600构造；UpSynergyLv@0806457e读09100610。它不是宠物等级25或所谓第25类宠。

普通1018的阈值为 `max(2800,11200−1200*L)`；比较 `GetRandom(10000)+1 <= threshold`。GetRandom@0807fd00读rand并按精确float 2^-31缩放、截断，原常量地址0812bda8已核。这里只记录原裁决阈值，不宣称真实采样均匀或实测成功率。L1阈值10000；L24阈值2800，目标可能25或23。不能借1027的bit6把1018当必成，不能改种子/概率或反复追成功。

所审实际调用链没有读主人等级、宠物等级、目标option/option_level、synergy类型字节、HP/MP或扣GP；没有另查目标穿戴职业mask，也没有对目标require_level逐次核验。**目标必须位于背包**，不接受equipped slot作target。目标记录仍须完整、配置有效；未来网页限定可信9004普通duration0是有限准入，不宣称原type1所有记录都有此额外限制。

## 4. 精确输出与非原子边界

`SynergyItem@080a81b1..080a8243`先发C4，再扣材料，再刷新目标；C4入队时目标内存已在UpSynergyLv改变，但网页尚不能据C4造85。

|原正常1018路径|原包形状与顺序|
|---|---|
|成功|`C4 00 02 target` → `85 source 01 record12`（或count1时`85 source 00`）→ `85 target 01 record12`|
|失败降阶|`C4 02 02 target` → 源85少1 → 目标85仅synergy_level−1|
|不合格/共鸣0|`C4 05 02 target`，无材料85、无目标85|
|达到上限|`C4 06 02 target`，无材料85、无目标85|

以上是**原静态发送顺序，不是本批真实1018样本**。四类C4都是4字节，第三字节kind2；成功码是0，非旧强化kind0的1。result5还可来自目标type/装备部位不符，不能只凭码5宣布唯一原因。前置空源、无效源/状态等可能静默；F3提示无事务ID，不能据超时判未消费。

细节：080a8120对result<=3进入RemoveMyPocketItem(source,1,false)；080a8230对result<=2随后SendRefreshPocketItem(target,false)。本普通升级函数只会返回0/2/5/6；相邻其它材料的1/3/11等不纳入新profile。源若剩余则完整12字段85；到0清槽，复用原080a7240/0809f940已证格式。整个1018分支不发67/BC/A4/BE，不改变宠物或角色统计；后续穿脱独立可能有统计变化。

**非原子风险**：目标先被修改，C4已排队，随后Remove的返回值未检查；若扣源失败，仍走目标刷新，无回滚。反过来丢失某个包也不能靠后续完整68补ACK。只有同epoch/stream/写前floor之后的匹配C4、实际源85恰少1、实际目标85只符合所选结果才能完成消费收据；缺一保持unconfirmed/conflict及锁/历史。绝不拿C4成功、后来的新入图、SQL或旧结果补材料ACK，不重试、不退款、不乐观修改等级。

## 5. 810历史候选与普通脱下复用边界

唯一 `var/t1201-prepared01/report.json → steps[step=refined_recovered]`，epoch810；原report SHA `e11231c99abbcbc1f14a31be5668662d797253bb90c077deb2746302fe30d2dc`。root已验该实际恢复；本批只读提取完整记录，不重新声称独审全部877流程，也不是新fresh登录。

- 1018源完整八字段：`{slot:14,item:1018,count:94,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}`。
- 袋19/201：count1、option2、option_level1、duration0、synergy0、synergy_level0。
- 袋20/201：count1、option4、option_level1、duration0、synergy0、synergy_level0。
- 两件201均返回资格码5，不消费；假设普通201的synergy_level0也同样不合格。不得混用已附加等级或采购一个普通201来补此次流程。当前所有背包记录的synergy_level都0，**不存在已在袋内的正向候选**。
- 9004当前完整八字段：`{slot:6,item:9004,count:1,option:8,option_level:10,duration:0,synergy:194,synergy_level:24}`，位于owner equipment，不在pocket。原9004配置type1，equip_part0=6，其余两部位0，普通duration_type0；满足未来作为袋内目标的静态域。
- 八只宠物目前storage1槽0..7，资源543/…等摘要保存在source-evidence.current.pets；其synergy、等级、装备不构成1018目标资格，全部必须作为保护资产保持。不能把物品synergy_level的候选计算投到PetView。

现 `equipment_profiles.profile(9004)`是T387已核普通provider（独立配置证据SHA1aabc8865782aa83e79d2dbf6ee8a150f25062b70e081c1d036e95adf3e412fd），允许装备位置6。`EquipmentSession._equipment_selection('unequip')`要求精确expected_item、count1/duration0、当前完整会话与其它操作idle；未把option或synergy强制归零。`EquipmentIntent('unequip',…)`亦保留全部aux并选动态首空；本批以真实历史完整inventory实例化pure intent成功，payload8906、历史首空21，未调用session或sender。**这证明现脱下profile/纯模型接受该记录，不保证下一实际ready/位置/角色状态/守卫一定满足。**

未来可由root冻结的有限组合：正常脱下9004并独立确认完整85/本人8B及相应统计 → 新鲜完整袋目标前像与1018源 → 唯一正常1018 → 收齐任一0/2结果和双85即停止尝试 → 必要一次完成态恢复/所选保存 → 正常穿回原槽6（独立操作/原mask与等级140准入）→ 正常退出。是否将穿回放在恢复之前由root冻结；不在响应回调中自动脱装/重穿，不因结果2再消费，任何部分/未知先独立恢复审计，不能按上述顺序盲续。

穿脱改变角色统计/可能关联投影，不可把1018“仅两个背包槽变化”的资产归一直接套到穿脱阶段；需复用原装备阶段的真实8A/8B/BC与完整资产验证。1018自身阶段只准材料count−1与目标synergy_level±1，option8/10、synergy194、duration0、GP、八宠及九时效按已有严格能力保护；其它变化不得通配放行。活动宠生命回退欠项仍不被本次关闭。

## 6. 最小产品合同建议（供root冻结，未实施）

1. 独立普通1018可信profile，初批目标可只9004/duration0/count1、synergy_level1..24，完整8字段真实int；源1018普通aux0/count1..999。不扩大旧enchant_capability或用name匹配。1018完整原49数值与当前配置关系尚待root受控核验；9004沿既有provider核来源闭包，不能以源持有即宣称配置核同。
2. 复用现C3/00严格 `enchant_request(target_slot,material_slot)`编码和原唯一Connection写门；增加独立operation kind如 `synergy_upgrade_item`，公开API沿现物品意图六键 `{epoch,request_id,material_slot,expected_material,target_slot,expected_target}`。前端为“装备共鸣阶升级”，清晰列升/降阶及1件消费，不叫宠物用药；取消零POST，失败明确降阶。
3. 独立kind2 C4 codec，只准此次0/2/5/6的4字节及target0..79；旧`equipment_enchant.enchant_result`严格kind0不变。当前Standalone会把kind2当unsupported，pending旧EquipmentEnchant还会转conflict，因此需要公共C4一次解析/按kind路由，不得把kind2塞到旧模型或忽略所有错误。
4. 新纯模型沿完整inventory前后像重放85，冻结C4结果后只允许源85→目标85严格有序；源完整aux、目标除synergy_level外完整字段逐项不变，且全非目标库存相同。C4前外来源/目标变化、错槽、重复/乱序、矛盾结果、新68/entry都不能确认。拒绝5/6只在对应同操作/未出现资产变化的窗口锁定rejected；若已有变更再来拒绝是conflict。L1普通分支真实roll域不能降阶，不能为兼容伪码2扩大合法结果。
5. 复用`inventory_intent/inventory_requests`、同request_lock和最多256请求、同ID载荷不变、submit_economic/history、旧请求不能新发。新class必须明确加入现writer current/writable、write_started/RX floor、C4和85 observer及terminal收束分派，不能仅新增class而漏掉Standalone内`isinstance(EquipmentEnchant)`保护。最终锁下重验epoch/entry/world/client/zone/owner、两个完整记录、ready/无战斗移动、相反装备/商店/宠操作门；queued guard仍要重验。
6. 完成/未明恢复复用现完整68、inventory_previous/历史及OwnedSession/正常close能力；新entry只显示当前资产，绝不补旧三证。现PetView/OwnerPetLifecycle无新增投影必要，八宠保护即可。实际结果、所选SQL、真实部分/拒绝/Windows/共鸣战斗收益均须分列，离线fixture不是验收。

## 7. 有限验证与停止点

- `research.py`首轮通过：4个全源SHA、21窗、C3/equip7/C4精确表项、3个完整原配置/client行、810历史记录精确字段。原1018 client说明已直接保存，未从名字反推。
- `finite_check.py`七项纯检查通过：复用C3/00与真类型门、旧C4拒kind2、原算术边界、两件201共鸣0拒绝、真实历史9004的现provider/纯脱下intent、源/目标85完整decode。所有向量为synthetic，无原代码执行，无产品1018实现、网络或实际请求。
- 定位中旧猜文件名不存在、一次把world.pets映射当列表的本地读取错误见inspection-notes.txt；不改实际报告、不报产品回归。所有成功日志与源/产物指纹保存。
- 完成停止。root据此冻结明确实现/配置/资产范围；本批没有实施接口、读取凭据、配置查询、setup或实际消费。
