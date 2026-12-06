# T103 · 1707宠物口袋、出战、召回与选择

2026-12-07，有限静态调查，待主审。分派基线c8c645f；共享目录调查中主任务推进至5d49f61，本任务未改应用代码、资源缓存或git历史。只读原客户端/已有ZoneServer副本，没有HTTP18800、网络、游戏、控制台、SQL、账号MYD或凭据读取。原六宠和自然419两宠均未操作；本研究不授权移动、召回或消费它们。另一个购买审批与本任务无关。

**结论：口袋20槽与出战3槽不是仓库；8D只向空出战槽召唤，不支持直接覆盖交换。口袋内部83/type1才支持整只移动和占用槽交换。召回8C由服务器选第一个空口袋槽。主人专用8F/8E与53是必要状态消息，6B/6D实体广播排除主人。** 只在67中寻找新出战记录或等待自己的6B不能确认召唤。可先实施纯解析和离线状态归约器；尚不适合直接开放实服管理按钮。

## 来源、范围与复验

已读README、CURRENT、CONTRACTS、FEATURES D03/D04、T020/T021/T025任务及交付、core-pickup/core-entry-barrier/native-behavior/inventory-operations/feature-audit，当前gateway/entry.py、pet_snapshot.py。入图完整性仍使用成功68屏障；本报告不改变它。

|来源|本次只读路径|SHA-256（本轮实际核验）|
|---|---|---|
|C，原EXE|`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|D，C的既有反汇编|`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
|Z，服务端ELF副本|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`|`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`|
|A，Z的既有反汇编|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm`|`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`|
|S/h004.sct|C目录下`data/script/h004.sct`|`f4cadcec3e04c2d032c2b576aab969d61ecb3d3529836280bb2772e5b98c971e`|
|S/h012.sct|同上|`02c62ff88a363fecee8a0d35eb5423fc7189e719a070afd93d5491b5e8e35e81`|
|S/h014.sct|同上|`8455969a3837bc128363d031dd953956b7fe7e492ced63877540ac39788c6b4f`|

S用现有`protocol.crypt(raw,123,TABLE[500])`内存解密、GB18030解码。Z与历史运行映像一致引用既有current-server-fingerprint证据；本轮未连接运行服务，不能声称已重验实时映像/配置。临时副本可失效，长期证据为下文地址、机器码锚点和显式来源校验；不依赖把/tmp视为永久归档。

## 原入口和选择

- S/h004行2–7明确：快捷键T或右下角“宠物”按钮打开所持宠物信息栏，双击可以装备宠物。D `48395c–483ba6`计算5列口袋格，检查slot<20、存在、忙状态、宠物状态，再扫描三个空出战槽；`483b71–483ba1`选第一个空槽发送。全满直接退出，不自动召回另一只。
- D `48b053–48b199`拖放路径检查拖入宠物、源<20、目标出战槽空，按控件ID减0x8c得到槽，调用`46cff0`。D `483918–483957`与`48b4ad`调用`46d0d0`收回指定出战槽。没有找到原客户端一次“占用出战槽互换”请求；8D服务器也明确拒绝占用目标。
- S/h014行4–9：反引号选角色及3宠；1选角色，2/3/4分别选第一/二/三宠。S/h012行2–6：左键地面移动；已装备宠物可右键拖动选择后移动。这是原帮助文字，不冒充Windows按键焦点/按键扫描实测。本轮未完全追完T与数字键的硬件按键分派。
- 召唤的8F接收器末尾`414070 → 41d2d0`将现有三出战槽选择字节`d25374+slot`以及角色`d25377`置1，故不能假定召唤后仍只选角色。选择本身为本地标记，随后移动/攻击携带实际参与者；未找到“选择宠物”独立网络请求，亦不把选择等同召唤。
- `450e50`清当前选中指针（若指向待清实体），清运动/显示占用字段；`41b990`撤除自己出战实体。这说明收回时需要清选中目标、动画/移动与战斗引用。完整框选、焦点、Shift组合和快捷栏尚未复原。
- 请求构造器会检查界面0x183的可见状态；调用端还检查其他窗口及全局忙标记。文案/全部控件语义未逐一还原，不能擅自命名为“交易确认窗”。取消拖动/取消选择应保持本地，不生成请求；发送后无已证明的取消8C/8D协议，关闭面板不能撤销已发送操作。

## 容器及身份

|概念|已证实内容|实现约束|
|---|---|---|
|随身口袋|storage=1，slot0..19，`hero+1214+slot*4ac`|不得叫仓库；独立于物品80槽|
|出战栏|storage=0，slot0..2；内部battle对象步长554，嵌入完整4ac核心|槽可复用，不是永久宠物ID|
|真正仓库|`Store_Hench@80b8bf0`访问`hero+6f88+slot*4ac`，检查slot≤3b；有NPC/store会话与容量控制、F8子协议|只确认独立60槽地址域，不开放仓库；完整入/出库协议不在本任务交付范围|
|永久serial|`XHENCH_INFO+4..+b`的u64；`U_DB_HENCH::SetDBSaveData@8056810`搬运到DB结构+4/+8|在服务端存档存在；本次未执行任何SQL|
|个人67|120字节record从内部+c/+d开始写storage/slot，随后resource等；`MakeHenchPacketData@8095210`不输出内部+4/+8 serial|不能用resource、名字、raw_hash或槽作为永久身份；同种543至少已有三只|
|世界实体|kind=出战槽0..2，id=主人当前zone实体ID；静态6B packed=`slot<<13 | owner<<3 | direction`，6D低3位改为原因|不是serial，不跨epoch继承；同一slot换宠必须换本地generation|

8C/8D/83均复制完整4ac内部记录，包括serial；随后只修改位置/槽与时效等运行状态，不调用重新分配serial。`MakeUHenchQuery@806a330`使用`812aa04`的SQL模板，字段顺序含`serial, position, hench_order, monster_type`，serial格式`%llu`，并保存成长、HP/MP、装备serial和时效。`DB_Save_MyGameData@8086ec0 → SaveGameDB@8082dc0`属于异步保存链；收到8E/8F不等于数据库已落盘。后续验收需要正常下线/重登与主任务安排的只读serial核对，且应保持serial字符串以免JS精度丢失。

## 精确请求和回复

下表全为解帧后的正文，不含外层长度/加密；所有多字节小端。均没有request_id、serial或expected hash字段。

|方向|正文|长度及依据|
|---|---|---|
|C→Z召唤|`8D pocket:u8 active:u8`|3；C46d043/46d068/46d079 AddByte；Z8D分派8088910→80e0170，连续ExtractByte，pocket≤19、active≤2|
|C→Z收回|`8C active:u8`|2；C46d123/46d148；Z8C分派80888f9→80e0200，active≤2|
|C→Z口袋移动/交换|`83 01 source:u8 target:u8`|4，无普通物品数量u16；C48b5b4/48b5d0；Z83→80dc560，type1→80a9940|
|Z→主人召唤成功|`8F pocket:u8 active:u8 duration[n]:u32`|服务器3+4n，n来自宠物装备槽总数；普通3槽为15。C413fb0固定读3个u32。**非3槽兼容性未闭合，不放宽解析猜测**|
|Z→主人召唤等级拒绝|`90 pocket:u8`|2，只有等级不足分支；C403a40读pocket并显示所需等级文案|
|Z→主人出战槽清除|`53 active:u8`|2，C403b10；通用RemoveMyBattleHench也发，不能单独归因召回|
|Z→主人收回转换|`8E active:u8 pocket:u8 duration[3]:u32`|15，Z80abc86..80abd53；C414080固定三u32|
|Z→主人记录更新|`67 record120`|121，已有解析器；收回尾随完整storage1记录；83更新非空槽|
|Z→主人口袋清除|`91 pocket:u8`|2；SendRefreshPocketHench空槽路径，C403ae0；83移动空出原槽时使用|
|Z→其他可见玩家|6B新增，6D移除（原因3）|注册/注销广播，排除主人；不得要求自己的广播作为成功凭证|
|Z→主人属性|`BC active:u8 stats[14]:u16 synergy:u8`|31；XBATTLE_HENCH::SendRefreshSTS@8092b90；属性由服务端计算|

主客户端分派经`415024[opcode]`再`414e3c[index]`：53→403b10、67→402ef0、8E→414080、8F→413fb0、90→403a40、91→403ae0。本轮已用原EXE字节复验。Byte写/读分别4515c0/4516c0，u32读451700。

### 召唤正常路径及拒绝

`Make_CoreToBatleHench@80b3c70`检查口袋存在、内部state(+2a)≠1、目标出战不存在、hero状态+b8≤2、+1d839==0、当前格`GetBlock(...,1)==0`。state=1是本分支禁用值，本报告不把所有状态值命名为死活；现有variant=record30正是此原字节。等级条件为16位`hero.level + global_byte[825bba4] >= pet.level(+2e)`；原UI用+16，而错误文案用pet.level−15。服务端配置值本轮未读取，不能写死允许高16级。

时效type1/2先检查/更新时效，剩余duration=0静默返回。通过后Reset目标battle对象，memcpy4ac，storage=0、slot=active，InitZonePos到角色权威当前格，更新宠物装备时效；排8F；清口袋内部记录、出战数+1/口袋数−1；RegistHench；Refresh；BattleOnHench；SendRefreshSTS(BC)。这里没有常规成功67或91。8F接收器从原口袋对象复制属性到出战对象，创建本地主人宠物，撤原口袋对象，位置设角色位置，再全选。

参数越界8C/8D调用Make_ZC_Disconnect(1,7,7)，不是普通可重试拒绝。合法范围内空源、占用目标、state1、hero状态/忙标记、阻挡、到期多为静默返回；仅等级失败排90。无通用“成功/失败布尔确认”。+1d839被AlarmCreatureSale、StartCastleGodMake、Dead等共享路径使用，本轮仅称共享活动状态，不把它等同一种窗口。

### 收回正常路径及拒绝

`Make_BattleHenchToCore@80abac0`检查出战存在、hero+b8≤2、活动标记+1d839==0，扫描0..19第一个occupied=0口袋槽，20槽满静默退出。没有客户端指定目标口袋槽；不自动交换口袋占用槽。宠物/装备时效分支可能提前退出或调整时效，禁止以原record逐字节不变作为转移成功条件。

先BattleOffHench撤效果/协同，可能产生其他属性消息；复制完整4ac到口袋；RemoveMyBattleHench注销实体（对旁人6D reason3）并Reset出战对象、减出战数、向主人排53。成功后设置口袋storage1/slot、加口袋数，向主人排8E，再SendRefreshPocketHench发送完整67。主人转换主序列是**53→8E→67**，其前可有效果/属性刷新；不是“67→实体移除”。53不应永久销毁pending预像，否则8E到达时无法对照源。C53只撤实体/存在状态，完整属性仍可被后续8E复制；网页不应机械地把其实现为把全部历史身份数据抹掉。

### 口袋内部移动和交换

`MoveMyPocketHench@80a9940`限制source/target≤19，source必须存在；若hero+1aed7非0或hero+b8非0则改为枚举已有3+20记录返回（没有显式拒绝）；空source也走类似枚举。正常空target复制4ac、清源occupied、改slot；非空target在80a9d7e用三次memcpy交换两条4ac并各改slot。处理时效后，**依次刷新source、target**：非空67，空91。数量不改变，不合并同种宠物。不能把失败路径的重复67当操作成功，也不能以任一67作为快照结束屏障。

Put_Core@80e0100是93请求，不能凭名字把它当仓库或收回；本报告不开放其语义。真正仓库Store_Hench是另一路，未交付可发请求契约。

## 移动、战斗、确认和最小实施建议

原服务器召回调用BattleOffHench，召唤调用BattleOnHench；这两者操作宠物效果与COptionSynergyTable，可能影响角色及其他宠物数值。不能把它们当单纯隐藏/显示sprite，也不能沿用被收回宠物的运动目标/攻击计时。自己宠物从8F初始化在角色当前格，此后再依权威移动/攻击包更新。`native-behavior.md`的72三宠队形和独立速度证据继续适用，但只遍历当前有效的出战槽；归约器应使撤除立即停止参与自动战斗/队形。当前“三宠共同参战”开关不能替代原版单独选择。

最小下一步只交付**纯解析器+状态归约器+离线合成测试**，不接实服按钮：53/8E/8F/90/91，以及8F普通3槽范围与原67跨槽迁移。模型分开保存权威记录（含原始record）、槽generation、主人自有actor、pending源预像及选中集合；不伪造“服务器发来的67/raw_hash”。8F只搬移已有权威源并标明来源为转换回复，后续BC用于权威属性。未理解的装备槽数/时效组合保持禁用；未知长度拒绝并重同步。

后续意图必须共用现有资产锁和request_lock，epoch/client/world/flow代际、请求ID去重、expected完整源和目标占用版本。8D仅空出战槽，8C仅至少一空口袋，83首阶段可只开放整只→空槽。输入选择可取消；发出后pending不会因关闭面板消失。未知、partial、发送异常、超时只同步，不重发、不本地回滚。53单独、8E缺67、8F缺必要属性确认都应保留未完成证据。8E核对原active、服务器选定原空pocket及随后对应67；8F核对pocket/active、先前源存在/目标空及合法尾字段，不要求自己的6B。接收到90只有唯一相关pending且pocket匹配才判等级拒绝。

不建议首期“替换出战宠物”自动串联8C→8D：没有原子交换协议；口袋满会卡首步；第一步成功第二步失败会改变配置；没有跨两请求rollback/取消。若以后实现组合交互，需要显示独立阶段并在每一步按新权威槽重新校验，绝不偷偷召回重要旧宠物。

必要离线覆盖：空/满3与20槽、同种不同实例、83非空交换、83拒绝回全量但未成功、53后断线、8E后缺67、8F前后断线、重复/旧epoch/乱序应用事件、不匹配槽与源版本、90误归因、到期字段变化、广播排除主人、actor槽重用、选择失效、属性协同更新、截断/尾随长度。测试不得自动运行已有live脚本。

尚缺：8C/8D/83宠物请求的真实白名单包、非3装备槽的8F长度实况、所有state值/共享忙标记/等级配置语义、T/数字键硬件分派及Windows显示对照、完整仓库操作、当前账号可授权的非保护样本。**当前8只全受保护，没有可用测试宠物。** 本轮不能安排召回旧宠物腾出空槽，也不能把自然419默认视为可消耗样本。最小纯模块工作不依赖这些真实操作。

## 归档机器码锚点

地址均为VA；每条12字节，脚本通过PE section/ELF PT_LOAD映射到文件偏移，不把VA误当文件offset。机器码仅支持定位，语义需结合上面的控制流；默认archive-only不会独立认证它。

|来源|VA|机器码|
|---|---|---|
|C|0x0046d043|`688d0000008d4c2404c78424`|
|C|0x0046d123|`688c0000008d4c2404c78424`|
|C|0x0048b5b4|`68830000008d8c24f0000000`|
|C|0x0048b5d0|`6a018d8c24f0000000e8e25f`|
|C|0x00403b1a|`3c0388042473220fb6c869c9`|
|C|0x00483b71|`33c9b8f46d89008038007412`|
|C|0x0048b172|`8d8374ffffff8bd069d2f801`|
|Z|0x080e019a|`80fa1377043c0276300fb7c7`|
|Z|0x080e0216|`3c0276290fb7c3c744240c07`|
|Z|0x080b3cc7|`807808008945d4751280beb8`|
|Z|0x080b3ea0|`c74424048f000000c70424c0`|
|Z|0x080b3fc1|`e8fa0703006945e854050000`|
|Z|0x080b400c|`e82f260200893424e8c7ddff`|
|Z|0x080b404b|`c744240490000000c70424c0`|
|Z|0x080abb41|`837d90140f841f0200000fb6`|
|Z|0x080abc21|`c7442408ac0400008d1c168d`|
|Z|0x080a1da6|`c744240453000000c70424c0`|
|Z|0x080abc86|`c74424048e000000c70424c0`|
|Z|0x080abd53|`e8688a03008b4d908b450889`|
|Z|0x080abd65|`e83617ffff81c48c0000005b`|
|Z|0x080d0350|`0fb7431039f8740f8b550c89`|
|Z|0x08056829|`8b46048b56088943040fb746`|
|Z|0x080dc617|`e824d3fcffeb87669055b901`|
|Z|0x080a9b96|`e80539ffff8b853cfbffff8b`|
|Z|0x080a9bab|`e8f038ffffe9bbfdffff8b4d`|

复验入口：`python3 -B tools/research_pet_summon_storage.py`。完整源核验额外传`--client C --server Z --client-asm D --server-asm A`，使用上表实际路径。仅访问这四个显式源和本报告，无自动探测配置、网关、数据库、网络或写文件；临时源消失时应恢复同SHA来源，不跳过校验冒称通过。具体运行结果见T103任务交付。
