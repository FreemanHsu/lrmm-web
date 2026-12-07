# T270 · 宠物收回纯意图确认

2026-12-07，有限离线研究与候选实现，待root验收。分派基线398bee1；共享目录其余推进不归本任务。root为T266实际只读服务冻结公共源码，因此当前候选暂存 `var/t270-recall-work/pet_recall.py`、`var/t270-recall-work/test_pet_recall.py`，尚未移入正式gateway/tests路径；root释放后才整合。最终独占交付仅这两个新文件及本任务单，不改已有共享模块。

## 结论与可审范围

可以实现普通三装备槽的纯 `PetRecall(request_id, active_slot, actual_lifecycle)`，只生成不可变 `8C active`，以已应用的 **53→8E→完整67** 及字段对应作为本地通信证据。首空口袋由构造时当前生命周期推导，不接受用户指定目标。53/8E独立、其他67、重新入图都不完成意图；没有server事务ID或永久serial，不能把confirmed解释为存档、永久身份或任意旧包都可被识别。

已读CURRENT、CONTRACTS宠物段、T103/T107及研究报告、pet_control/pet_lifecycle/pet_view/pet_summon及对应unit；补读T116字段研究。未连接运行实例，未读取system.dat、凭据、运行journal，未读写SQL/console/网络/HTTP/进程/Chrome，未触公共缓存或操作任何宠物，未提交Git。

## 67重建与8E字段关系

下表offset为去掉67 opcode后的120字节record；H为服务端XHENCH_INFO，B为XBATTLE_HENCH，H=B+4。**8E转换视图不是新67**，不能生成猜测record再重算hash。

|record范围|确认比较及依据|
|---|---|
|0/1|新67必须storage1/构造时首空pocket，8E必须指定相同active/pocket；精确回放验证新目标代和原active/retired消失。|
|2..29|与源origin原字节相同，含resource、原名字25B和sex。`8095247..8095265`从H+e/+10/+29序列化；整条4ac复制，收回局部写入不改这些字段。比较原名字字节避免错误编码被decode替换成同一字符串。不是用名字/resource识别永久身份。|
|30|与当前projection.variant相同，不能回读origin30，因为主人状态可在构造前已经更新。variant0/1受支持，HP不设alive门禁；其他状态是当前确认器未知profile，不宣称原版禁止。|
|31..60|与源origin原字节相同：H+2c、min(H+30,200)、H+2e，以及H+34/+44/+3c三个8B域。依据`809526f..80952bd`与收回4ac复制、时效/Refresh路径。没有给未知域新增业务名，也没有声称这些域在其他协议/任意时长永不变化；无法保留这一窄前置时保守conflict。|
|61|**不要求相等**。基础序列化`80952c0..80952c7`取H+4c，active67包装器`809580d..8095845`另以B+4c1覆盖并夹31；尾随pocket67经普通XHENCH_INFO包装，不走active覆盖。8E未提供新base budget，不能用旧battle budget拒绝合法记录。|
|62..89、100|14项stats与synergy必须等于最新转换投影。`BattleOffHench@80ab620`清源synergy标记、Refresh/RefreshEffect，`80ab748`在复制前发源完整BC；不能冻结构造时stats。观察器允许原源同代BC/BD更新，53退休预像也保留已应用属性。BC与67同字段映射含index7/8覆盖，见T116。|
|90..91|与origin原字节相同，来源H+a8/+52（`809530a..8095318`），本任务不扩展名称；本收回/时效/Refresh路径未给它们引入新的转换值。|
|92..99|**不要求相等**。宠物自身时效独立于装备三个u32，`CheckDurationToType@8094710`及`MakeHenchPacketData@8095609..80957be`处理duration/time；8E没有携带它们。本任务不计算时间或判定到期/有效性。|
|101、102/108/114各2B|count必须3且与当前投影相同，三个item值与源投影相同。H+428及三装备occupied/index经`809567a..80956d5`序列化。`GAME_ITEM_DATA::CheckDurationToType@80652b0`更新+1c/+20/+24时间域，没有因duration0清occupied或item；duration0不清item。未知/并发装备改变不猜对应。|
|104/110/116各4B|必须逐项等于实际8E的三个u32；8E在`80abccd/80abcfa/80abe2e`取口袋H+44c/+474/+49c（空装备为0），随后67在`8095696/80956b2/80956ce`取相同结构+20。8E排队后直接SendRefreshPocketHench，无另一次装备时效更新。|

最终比较覆盖120B中的111B（地址、基础原字节和最新投影字段），仅排除budget1B及自身时效8B。新67的真实origin完整保留全部120B且得到新generation；不改hash边界，不丢未知字段。若比较项有真实但未被本模型解释的变化，结论是conflict/待同步，不能任意放宽成为成功。相同可见111B但不同服务端serial无法通过这套协议区分；有序真实owner归属与共用资产锁是caller必需条件。

## 来源复验与新增静态锚点

`python3 -B tools/research_pet_conversion_fields.py --sources`本轮实际PASS：T103四白名单源SHA、26映射机器码锚点、BC分派、内存损坏SHA拒绝。只读取该脚本固定四源，不自动寻找配置；本任务新字段判断直接阅读其同SHA服务端反汇编。

- ELF：`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`，SHA256 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`。
- ASM：`/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm`，SHA256 `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`。

下列本轮实际用既有`research_inventory.virtual_read`按ELF PT_LOAD映射读取12B；短锚点为定位，不能替代上述控制流解释。

|服务端VA|12B机器码|
|---|---|
|`0x080ab700`|`c643080089854cffffff8904`|
|`0x080ab748`|`e84374feff8b45088b550805`|
|`0x080abc46`|`e87d0efaff8b45848b550889`|
|`0x080abc65`|`c64710010fb64d8f884f118b`|
|`0x080abccd`|`8b8360160000c70424c00925`|
|`0x080abcfa`|`8b8088160000c70424c00925`|
|`0x080abe2e`|`8b80b0160000c70424c00925`|
|`0x080abd65`|`e83617ffff81c48c0000005b`|
|`0x08095222`|`c744240878000000c7442404`|
|`0x0809566a`|`89536089435c0fb686300300`|
|`0x0809568d`|`8d862c0400008b50048b4020`|
|`0x0809580d`|`0fb683c10400003c1f8845b9`|
|`0x08065318`|`c7432000000000eb0d8b4320`|
|`0x0809476a`|`29d0894354908973588b5df8`|

关键新增路径为BattleOffHench`80ab620..80ab8b0`、收回`80abac0..80abefa`、MakeHenchPacketData`8095210..80957cd`、battle67包装`80957e0..809588x`、SendRefreshPocketHench`809d4a0..809d534`。辅助读取两个CheckDurationToType、XHENCH_INFO::Refresh(false,false)、XBATTLE_HENCH::Refresh和RefreshEffectOfHench，确认字段更新来源与装备用时不清item。未仿算全部原属性/装备/时效业务。

## API和状态边界

- 构造器严格原生int active0..2，request_id为1..80 ASCII字母数字/下划线/连字符，只接受type恰为PetLifecycle的实际对象。源存在、retired全空、口袋至少一空、equipment_slots3、variant0/1；不按hp拒绝。完整entry/ready、expected源、五坐标context与实际发送归属由未来adapter负责。
- public深拷贝 `{kind:'pet_recall',request_id,active_slot,pocket_slot,source_generation,epoch}`；payload只读bytes 8C，无任意目标参数。首空槽之前每一占用记录作为前置，任一更换/释放均conflict；不改已选目标去追逐另一空槽。
- `observe(body,before,after,epoch,sequence)`在真实生命周期apply后调用；before可`copy.copy(lifecycle)`保存。两者必须是实际PetLifecycle，epoch相同，post.revision恰pre+1，post.sequence恰本包sequence；另在浅副本重放收到的**原始body**并比较整个snapshot。ValueError先于任何证据累计，不能以一包描述另一个合法状态变化。
- 必须观察每次成功apply/状态变化；pre必须精确等于上次观察后snapshot，跳过任何生命周期事件保守conflict。receive序号允许跳过非宠物包，旧epoch/旧seq在解析前忽略。旧revision配新seq拒绝，snapshot字典冒充模型拒绝。此点比PetSummon更严格，封住目标占用→清空且最终空的隐藏复用；后续adapter不得只转发三个确认opcode。
- active阶段允许原源BC/BD更新；匹配53必须把实际源移到retired。removed阶段重复53冲突；匹配8E只能迁入构造时首空口袋。converted阶段只允许完整目标67通过上述字段比较后confirmed；其他宠67/属性不会完成。所有阶段来源、目标代或所需占用变化均冲突。
- 返回None/confirmed/conflict；8C没有已证明确拒绝包，不能把90召唤等级通知当拒绝收回。`finish_unconfirmed()`锁存unconfirmed。终态先于所有参数校验返回既有值，迟到数据仍由外层生命周期处理；本对象不回滚、不重试、不跨epoch补成功。

## 离线验证

当前候选命令：`PYTHONPATH=tests/unit:gateway:var/t270-recall-work python3 -B -m unittest discover -s var/t270-recall-work -p 'test_pet_recall.py' -q`：28项PASS。全部为明确合成字节，不使用运行journal/认证fixture。

邻接纯模块回归 `PYTHONPATH=tests/unit:gateway:var/t270-recall-work python3 -B -m unittest test_pet_control test_pet_view test_pet_lifecycle test_pet_summon test_pet_recall -q`：123项PASS（0.240秒）。两个候选Python内存compile通过、三交付文件无尾随空白；没有运行应用默认全套或live脚本。

覆盖3 active×20首空位置、满口袋/空源/retired/未知profile、死宠和当前状态别名、来源为真实8F派生视图、BC/BD最新属性、正常53→8E→67、各缺段/乱序/重复、非首空目标、每个被比较record字节变异（包括同decoded name不同raw）、预算/自身时效变化允许、源/目标复用及隐藏占用周期、无关宠穿插、旧epoch/seq/revision、错误前后模型/错误body/截断/多余字节、bytearray和深拷贝独立、所有终态锁存、超时不回滚。

尚无公共adapter/API/UI、发送write guard、实际8C、实际拒绝/中断/保存验收。root负责后续集成和授权实服验证；本任务不称收回功能完成。

## root集成（T275之后）
2026-12-07：root复验原四源/26锚及本报告14新增ELF锚，审查完整候选并复跑原邻接123项。原候选SHA f56e1346ac5ad44ba2d367d4ee4b74abad4c572f0bf0c8d5f35030a4457da7b1 / d2435ee19d092fbfe1b449125793d66100f010133801a2426573becd98489a76。T275集成e3452d0后移入gateway/pet_recall.py及tests/unit/test_pet_recall.py，按已审T273契约将唯一准入改为严格0..3，8E始终三duration，完整67 count仍须一致。新增四count正常/变化拒绝参数化用例。前文“三槽候选”保留为历史研究边界，正式代码支持0..3。仍没有收回adapter/API/UI或实际8C证据。
