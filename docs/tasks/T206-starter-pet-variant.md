# T206 — 新手奖励宠物 record30=1 的召唤前置

2026-12-07；root 分派基线 `98181f2`，本任务未运行 Git。独占本报告和 `tools/research_starter_pet_variant.py`；不修改 T205 或任何生产代码、配置、缓存。已读 CURRENT、CONTRACTS、T201、T103/T107/T129、宠物转换报告及当前 pet_control/lifecycle/view/summon、owner_move_plan。全部结论为固定 EXE/ELF/ASM 静态证据；没有领取383奖励、网络、SQL、游戏、运行中进程操作、原二进制执行、配置读取或 system.dat 读取。

## 结论及 T205 边界

**record30=1 的新奖励不能直接召唤或加入72跟随；T205保留 variant0 子范围是正确的。** 这不是“特殊宠物需要另一种8D”的证据：原8D服务端先检查该字段，等于1就静默返回，原普通双击和拖入出战栏也拦1。不能删除 PetSummon 的 variant0 条件来支持新手奖励。

已闭合一条原版前置：**口袋状态1 → NPC复活 → 状态0且HP/MP恢复到各自最大值 → 普通8D → 8F/BC → 72跟随**。`XNPC::ReviveCore` / `XHERO::ReviveCore` 的符号及读写足以称此路径“复活”；不把 variant 当稀有度、成长、限时宠物类别，不推全状态枚举，也不把初始状态1解释成曾经发生战斗死亡。没有证明这是所有可能恢复途径中的唯一途径。

T201固定 `MakeMeCore(...,2,1)` 的末参数写 H+0x2a，后由67 record30传输。六次分别成功时208/208/208/341/327/278仍在口袋，尚未经过复活；本轮未实测实际记录、HP、等级、装备槽或余额。奖励后已有合法状态0源时，T205既有活着/三装备槽/空出战位及其他会话门禁才可重新评价。不能预填六宠为可召唤样本，也不能把“召唤支持”写成“383六宠已经能跟随”。

## 精确来源与复验

四源仅来自 `tools/research_inventory.py` 固定路径；不自动搜替代文件。完整读取用于SHA认证，语义核查限于本文列出的函数/地址范围。

|源|路径|SHA256|
|---|---|---|
|C|`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|D|`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
|Z|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`|`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`|
|A|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm`|`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`|

运行 `python3 -B tools/research_starter_pet_variant.py`：检查四完整源SHA、24个固定VA范围SHA、六个直接call、五个收发分派和内存破坏拒绝。范围/预期SHA均固定在脚本 `RANGES`，不以当次文件生成预期；只读，无缓存或证据文件写入。不能把该结果称作实服验证或机器码执行。

## record30、8D与8F的证据链

H指XHENCH_INFO，客户端object是每项0x1f8的对象；record偏移均为去掉67 opcode后的零基十进制偏移。

|环节|精确地址与行为|
|---|---|
|奖励生成|Z `080b7798` 末参数置1，`080b77cc→0809a1e0`简化重载；完整重载 `08099e08..08099e13` 把末参数写H+0x2a|
|服务器封包|Z `08095268..0809526c`：H+0x2a → record+0x1e，即record30|
|客户端收67|C分派67→stub414984→call402ef0；对象初始化 `0041d360` 把120B放栈+0x10；`0041d487`读栈+0x2e，`0041d4a1`写object+0x108|
|普通双击|C `004839ff..00483a06` 判断pocket+slot*0x1f8+0x108==1，直接退出；在等级检查及8D构造之前|
|拖入出战栏|C `0048b0ee..0048b0f5`同样拦1；另查存在、slot<20、等级、空active0..2和界面忙条件|
|8D服务端|跳表 `0812cdd8+4*(8D−3F)`→8088910，`0808891d→080e0170`；再调用Make_CoreToBatleHench@80b3c70。`080b3ca5..080b3cac` 比较hero+slot*4ac+123e（口袋H+2a）==1即ret路径80b3ce2|
|转换保留状态|Z `080b3d8f`复制完整4ac，只修改storage/slot等；C8F→stub414b19→call413fb0，`41402a→413d70→413be0`；`413cb8/413cc0`逐字节复制object+108，未置0|
|8F动作|C `41404d..41405f`设置当前角色像素位置，`414070→41d2d0`全选；这些动作不是复活，不为state1越过8D提供合法路径|

服务端8D还检查源存在、目标空、hero+b8≤2、活动标记+1d839==0、当前格GetBlock(...,1)==0、等级条件与宠物/装备有效时长。等级比较为16位 `hero.level + global_byte[825bba4] >= pet.level`；客户端使用+16，不能把客户端常数当服务器当次配置。state1拒绝发生在等级前，因此不会给90。普通合法成功仍是主人8F及BC，不要求自己6B；8F本身没有variant、HP、坐标或完整record。

这里没有把 PetLifecycle 接收8F时不检查variant视为“可以发variant1召唤”：被动接收归约与主动意图的前置责任不同。PetSummon严格variant0是更窄且证据支持的主动范围；其他非0/1枚举仍未知。

## 72跟随及有限管理

C `0041c5a0..0041c5ad` 跳过不存在或object+108==1的出战对象；Z `080e114b..080e1197` 对active0/1/2分别检查存在和H+2a==0才读取对应两字节坐标。state1不消费坐标；状态不是0/1时两端条件不一致，仍应拒绝未知值。当前owner_move_plan仅让variant0参与72、variant1省略，符合已证的0/1范围，不应为新奖励额外添加占位坐标。尚在storage1的奖励本来就没有出战actor，复活成功A4也只改口袋，不能提前创建跟随actor。

“状态1不能召唤”不等于“不能管理”。T103的口袋整只移动/交换 `83 01 source target` 仍适用：C `0048b463..0048b5fc`检查拖动来源、槽域、source!=target及object+19f等忙标记，未以object+108==1拒绝；Z `MoveMyPocketHench@080a9940..080a9eb0`检查源存在、hero状态/忙标记并处理类型/时长分支，未以H+2a==1拒绝。空目标复制、非空目标交换完整4ac，保留状态；按source、target顺序刷新67/91。该动作不恢复状态，不是复活替代。范围不扩到出售、丢弃、合成、真正仓库或所有管理功能。

## 已闭合的复活前置与通知

### 单只9F：原客户端确有状态1可达入口

C `0048c825..0048c934` 单只复活操作分支：所选索引至少0x0a，换算到口袋；源存在、object+108非0、计算费用不超过当前金币，构造 `9F npc:u8 tax_version:u8 pocket:u8`（4B）。NPC取全局19f72a0，税版本取52d540，pocket为所选索引减0x0a。该分支允许1；**普通双击在4839ff已经拦1，不能说“在复活界面双击状态1就能复活”**。精确按钮文案/控件映射及Windows视觉操作尚未实测。

Z 9F分派→80889b1，call80889be→`HZC_Request_Npc_Revive_Core@080df950`。依次读上述三u8：先检查NPC类型4/有效性；再比较请求税版本与zone+2ba24c。不匹配构造SystemMsg(9)，不继续复活；本任务不读取其文案。随后NPC≤63、pocket≤19；越界走断连，不能探测。合法源交 `XNPC::ReviveCore@080c95e0`。

`IsValidNPC@080c9210`及SendCheckValidNpc要求NPC存在、内部type==4、与角色距离≤16、NPC+e0==0。返回2时会发 `52 00 npc:u8`；其他无效路径可能静默。这里的NPC是当前图实体索引，不能把资源383填入9F；383本身是任务NPC，本文没有确定目的图哪个当前实体可提供type4服务。没有自动把普通A6对话策略扩展到9F。

`XNPC::ReviveCore`再次验证NPC，然后要求口袋源存在、H+2a==1。它**不要求源HP等于0**，所以不能用HP>0绕过或否定状态1前置。取H+2e的等级L，调用`powf(float(L),2.5f)`，向零截断至整数后传 `GetCurTaxPrice`；结果不大于当前u32 gold才扣款。后者税乘数为1时原样返回，否则乘当前float税率加0.5再转换无符号整数（常量08127b84实读0.5）。不要用普通JS幂/四舍五入承诺逐位相同价格；实际等级、税率/版本仍需当次权威证据。余额不足、空源、非1状态均静默返回，没有专用成功/拒绝布尔包。

`080c96a3→SetAsyncGold@0809c6b0`先更新金币并排 `BE gold:u32LE`，随后 `080c96af→XHERO::ReviveCore@0809c2c0`：

|写入/出包|地址|意义|
|---|---|---|
|口袋H+2a=0|0809c2de|variant投影应更新为0|
|H+72←H+76，H+74←H+78|0809c2d7..0809c2f3|HP/MP分别恢复为已有maxHP/maxMP；对应67 stats[10/11]←stats[12/13]|
|`A4 pocket:u8`|0809c306..0809c325|2B，无状态、HP、金币、serial或request_id字段|
|C A4分派|414b37→call414b3c→404200|注意相邻404240不是本opcode的目标|
|C A4归约|404212..40422e|读maxHP/maxMP，写object+108=0并复制到当前HP/MP，与服务器同义|

这条成功路径普通通知顺序为 **BE→A4**，没有调用完整67刷新或BC，未自动召唤或腾出口袋槽。服务端还调用AddGuildTax；税务完整系统不在本任务范围。A4只能对当前口袋源推导上述已证明字段，不应伪造67/raw_hash或把source origin重写成新服务器原记录；用先前完整权威max字段推导与任意乐观补血不同。

已有pet_control不识别A4，PetLifecycle没有口袋复活归约，PetView.updated_state只用于active的6E状态，且不修改variant。故 **不能用6E/status=0、任意BC或一个本地状态开关替代A4**。root后续需另行设计A4源归属、projection provenance及请求锁内冲突处理；本任务不修改这些生产模块。

### 全体复活仅记录差异，不建议首期开放

C `0048c934..0048ca03`扫描20口袋中存在且object+108==1者，累加费用、检查总余额，发送 `C7 npc:u8 tax_version:u8`。Z C7→8088b1a→80df8b0只读取NPC字节，然后按slot0..19逐次调用相同ReviveCore；没有读取或校验客户端尾部税版本，也没有整体提交/回滚。可能逐只成功后余额不足，不能把C7包装为原子“六宠一键免费激活”。该有限观察只用于排除不安全的范围扩大，不作为完整C7可发契约。

## 下一步的明确差异和验证包

T205按variant0继续是可独立交付的合理子范围；新手六宠的后续应分为奖励观察、单只复活、普通召唤三个独立意图，不能串发后宣称一次成功。新角此前gold0并不证明此后能付复活费；脚本未给出可据此承诺余额的金币调用。本任务没有取得实际宠物等级和当前NPC税价，不能推测免费或替用户处置奖励物品换钱。

下一有限实施/复验应明确覆盖：

1. 自然收到的六份 `67 record120` 与目的图完整68屏障：逐条检查storage1、资源、record30、完整stats及equipment_slots；保留原record/hash。不可合成六份variant0当实际奖励。
2. A4严格2B及pocket0..19纯codec；现有口袋state1才可归约，写variant0、stats10/11=max12/13，维持槽和原origin；未知/被移走/被替换源、旧epoch、重复和非1状态均须有明确失败或幂等规则。HP原本非0也要覆盖，不能依HP变化认定首次成功。
3. 单只9F绑定真实type4 NPC身份/资源/距离、当次税版本与可验证费用、完整源generation、金币和共用资产锁。BE与A4都不是带事务ID的ACK；发送异常、只有一证、槽变更或超时应保留未确认并同步，不能自动重发或本地退款。
4. 新鲜A4归约后，单独评价PetSummon源variant0/HP>0/三装备槽、目标空和等级等条件；真正发送8D后仍要求对应8F再完整BC，不能将A4当召唤确认，也不能等待不存在的成功67。
5. 召唤后按真实active槽生成72；检查稀疏槽、转换generation、第一条76位置校正，以及state1不消费坐标。无A4的variant1源发意图必须零write。
6. 在root以后明确授权的自然样本上，白名单应至少保留67、BE、A4、8F、BC、76及相关拒绝/重同步片段，区分请求发送、状态更新与意图确认；正常下线/重登另核保存，不能仅靠A4证明持久化。当前任务没有实服样本或消费许可。

仍待：实际383领取后状态、当前type4服务实体/界面打开与税版本来源、六宠真实价格/可支付资金、全部恢复途径、其他variant值、非三装备槽兼容性、Windows控件/视觉、真实失败/断线顺序与存档。未扩大研究到整套宠物经济或配置，不猜时效。

## 实际验证与交付

`python3 -B tools/research_starter_pet_variant.py`：PASS，四源SHA、24固定机器码范围、六call、五分派及内存破坏拒绝。只新增上述两文件；复验不导入gateway、不创建pyc、不运行应用/浏览器/live测试。没有生产变化，故没有启动全套回归。静态交付完成，待root验收。
