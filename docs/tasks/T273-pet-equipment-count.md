# T273 · 宠物装备槽数与转换报文长度

2026-12-07；分派基线a79129b。有限离线研究完成，待root独审；没有修改公共codec/view/lifecycle/observer/API/UI或默认unit，没有提交。仅新增本报告、`tools/research_pet_equipment_count.py`、`tests/fixtures/t273-pet-equipment-count/evidence.json`，完成后停写。

## 结论

**当前仅支持三装备槽的门禁会阻断新六宠复活后的召唤；不能把equipment_slots=0解释成宠物不可召唤。** 原版新核心生成明确把该字段置0，NPC单只复活不改变它。0表示当前开放的宠物装备槽为0，既不是已装备件数，也不是口袋/出战容量、宠物状态或缺失值。普通召唤前置没有要求它等于3。

原版服务端两个方向不对称：

|原67 record101值n|主人8F召唤正文|8F实际duration数|主人8E收回正文|8E实际duration数|
|---:|---:|---:|---:|---:|
|0|3B|0|15B|3|
|1|7B|1|15B|3|
|2|11B|2|15B|3|
|3|15B|3|15B|3|

正文含opcode、不含外层帧。8F=`8F pocket:u8 active:u8 duration[n]:u32LE`；8E=`8E active:u8 pocket:u8 duration[3]:u32LE`。n不另在线上传输，必须结合当前已归属源记录严格匹配。n是开放槽数，空槽也在循环内写一个0，不按实际非空装备件数压缩。

原客户端确实固定读三个duration；进一步追踪证明它从固定packet对象无边界检查地读到本报文未传输的缓冲区尾部。这是原客户端实现差异，**不能据此把8F规定为固定15B，也不能把缺少的duration补0并称为服务器值**。网页应按服务端实际字段长度严格解析，保留真实origin与未传输部分的继承来源。

## 已读取范围与来源认证

已读CURRENT/CONTRACTS宠物段、T103/T107/T116/T206/T215/T228/T270、对应字段研究、四个公共纯宠物模块及T266公开记录。本次沿固定原源读函数与有限常量；没有读取system.dat、凭据、journal、账号数据库或缓存，没有网络/HTTP/SQL/console/进程探测，没有运行原程序或操作任何宠物。T248/T251无需补读认证或运行资料：本问题的实际字段输入以root指定T266公开before_public为限。

|来源|固定路径|SHA256|
|---|---|---|
|C|`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|D|`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
|Z|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`|`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`|
|A|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm`|`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`|

先实际运行`python3 -B tools/research_pet_conversion_fields.py --sources`，四SHA/26原映像锚点/BC分派及内存破坏拒绝PASS，再核本任务控制流。H=XHENCH_INFO，B=XBATTLE_HENCH，H=B+4；record为去67后的120B。地址均VA，结构偏移十六进制。

## record101的来源与含义

|路径|精确来源与结果|
|---|---|
|67|Z`809567a..8095681`将H+428写record+65即101；后面三组装备item/duration由各自occupied位决定，和count分开。三组固定存在于120B记录，不能按n缩短67。|
|新核心|`XHENCH_INFO::MakeMeCore`成功出口`809a070..809a085`无条件H+428=0；`Reset@8094bda`也置0。T206已定位六宠奖励调用该生成器。这里不是从s_monster某资源配置取槽数，不能以同种类配置猜补3。|
|加载|`U_Hench_Handle@80625f3..8062623`读取DB结果第36列（零基，字符串步长0x20、偏移0x480），转换后写H+428并检查大于3走异常分支。原ELF字符串`8129bfc`的字段36明确`item_slot_total`；本次只读静态SQL文本，没有执行SQL。|
|保存|`U_DB_HENCH::SetDBSaveData@8056940..8056947`把H+428写保存对象+64；随后另按各装备occupied保存其ID/serial/duration。不以三件占用数量重算count。|
|增槽|`AdditionHenchItemSlot@8091c40..8091cbc`接受增量≤3，已有3直接失败，累加并夹3；不依赖装备occupied。`RemoveHenchItem@8091c00`先检查index<count，再清该槽occupied，未减count。两者证明是开放槽容量，不是已装件数。|
|其他通知|`OnAddHenchItemSlot@809eda4`调用上述增槽，`809ece9..809ed79`发送A5/04、pocket、当前H+428及结果字节。它是独立增槽业务，不能把它推成复活或召唤的必需前置；本任务不开放该操作。|
|客户端67|C`41d5b3..41d5c8`将record101写object+1f0并夹3，`41d5ce..41d635`仅初始化前n格装备；`413f9b..413fa2`转换复制时保留这个count。服务端原值>3仍是未知/异常，网页不可照客户端夹值来隐瞒原文。|

单只复活`XHERO::ReviveCore@809c2c0..809c349`只置H+2a=0并将H+76/+78复制到+72/+74，然后发两字节A4，没有H+428写入、装备槽扩展调用、67或BC。客户端A4亦见T215已证状态/HP/MP写入。故A4后count仍0；不能等待一次复活自动生成3槽记录。

`docs/evidence/t266-pet-revive-read-01/report.json`中before_public.pets的1:0..1:5本轮逐条检查：每条record_hex恰120B、SHA与raw_hash一致、record30=1、record101=0、record102..119全0，资源208/208/208/341/327/278。仅称非认证真实公开记录/内部一致性，不把JSON摘要当独立网络抓包或数据库身份认证；没有复制姓名、serial或其它资产到新fixture。

## 8F与8E真实序列化

8F完整函数`Make_CoreToBatleHench@80b3c70..80b4103`归档。源存在/state、目标空、角色状态、活动标记、格阻挡、等级和时效前置见T206；没有count必须3的门禁。`80b3d8f`复制整个4ac H，包含H+428，之后改storage/slot而不改count。

`80b3e94`Clean后顺序AddByte三次写8F/pocket/active。`80b3ee1`读hero+active*554+640，即新H+428；0直接跳`80b3fac`排队。n>0的循环从`80b3f29`检查B+430+28*i即H+42c+28*i的occupied：占用取B+450+28*i即H+44c+28*i，否则`80b3f00`写0；每轮恰调用一次AddDWord。`80b3f1d..80b3f23`以count作为停止上界，不按装备件数结束。0..3因此分别3/7/11/15B。随后清原口袋、注册出战/Refresh/BattleOn并发送BC，count0不会单独跳过这条成功尾链。

8E完整函数`Make_BattleHenchToCore@80abac0..80abeff`归档。`80abc86..80abcbb`顺序AddByte写8E/active/pocket；`80abcc0..80abd36`及三个占用/空分支`80abe15..80abe5d`，分别无条件选择三次AddDWord，取口袋H+44c/+474/+49c或0。这里不以H+428循环，故count0也15B。`80abd53`排8E，`80abd65`立即SendRefreshPocketHench；结合T270的53→8E→67确认，不能遗漏末尾完整67。

字段长度是**实际累计序列化长度**，不是XPACKET的存储容量：Clean`80cc790`把word[this]=0；AddByte`80cc7d0`每次+1，AddDWord`80cd440`每次+4；UpdateHead`80cd480`把同一长度写head+3；AddTo_ZC_SendQ`80e47c0`调用UpdateHead然后排队。固定结构内存可大于正文，但没有把8F自动补齐15B的序列化步骤。没有增加其它包去补未传输duration的证据。

## 原客户端固定三次读的解释与限制

C8F`413fb0..414075`在读两槽后`413ff0 mov ebx,3`，三个`451700`直接写源口袋装备duration和本地接收time，再复制到active；C8E`414080..414125`对active做同样三次读再复制到pocket。均没有按object+1f0或本报文长度分支。`451700..45171b`只从packet+6+u16(cursor@15e4)读u32并cursor+=4，没有长度校验或不足返回0分支。

接收路径`401276..401307`把本帧长度剩余字节拷入packet+6，设置head、按head长度解密、放入接收队列；清理`4515b0`和构造`451530`仅清length/cursor，不清整个payload。分派`414623..414675`从队列取packet，并用`0x579`个dword加一个word（0x15e6B）整块复制到固定对象535db0，再提opcode分派。因此count<3时，8F处理器额外读取的是该packet缓冲区中**本帧正文外的字节**，并非另一个网络字段；其值未由本帧定义，不能宣称总为0或精确来自哪个旧包。后续队列元素按包独立处理，不能把这次cursor越过正文误说成必然吞掉下个网络包。

`413d70`复制三组设备内部结构以及+1f0 count，客户端可能把这些尾值带入对象；这不为网页重现未定义尾值提供权威数据。没有运行Windows客户端，未验证这种尾读对显示/计时的全部影响。当前研究只解决通信字段契约，不据此宣称原客户端所有非3槽行为正常。

## 提交给root协调的最小适配约定

以下是建议，**本任务未实现**。root已明确另派适配工作。

1. codec仅8F放开精确3/7/11/15B，返回线上实际0..3个u32 tuple；8E仍精确15B及三个u32。槽地址域保持不变。拒绝所有其它长度，不使用宽松截断或自动补零。
2. lifecycle取得已知源/retired源后要求原生整数count0..3；8F要求len(durations)==源当前count，8E要求len==3。count相同但来源代/上下文不符仍拒绝，不能只按长度判成功。
3. view保持现有三格equipment_items/equipment_durations公开形状和真实origin；8F只覆写前n格，其余继承先前投影，不能记作本包传入的零。8E覆写全部三格。count、items不因duration0或短包而清空；conversion仍stats_current=false，BC才更新完整属性。
4. summon纯意图、session和UI把equipment_slots==3统一改为严格0..3支持范围，其余variant0/HP>0、空active、expected完整行、generation、资产锁、8F→BC双证不放宽。三层若只改一层仍会阻断新宠。
5. T270收回候选的三槽准入和count比较同步扩到0..3；8E三duration确认与随后67的全部三个item/duration比较保持。record101必须等于当前源count，不能因新宠0而忽略字段或缩短67。
6. 不把支持非3槽等同装备增槽/穿戴已完成；独立A5业务、未知>3状态和未实现并发装备更新应维持原保守同步边界。当前count0实际样本三尾为0，但不能把这种样本事实提升为所有count<3都可猜尾值为0的规则。

建议验收应覆盖四count×两方向；错配长度/源count原子拒绝；n=0保持未传尾值而不伪造；n=1/2仅更新前缀；8E对每个n固定三值；A4→8F→BC、死亡→53→8E→67→A4循环，origin不变直到真实新67；API/UI和T270候选的所有三槽门禁。合成测试不代替真实样本。

## 有限归档与实际检查

归档12,780B，26窗口，原映像字节仅有限函数/字段/固定SQL列名字符串；SHA256 `b1a5459f383097425fe8ac084791f326d585cd139163e01e48c2b92aee7f219a`。工具默认archive-only，固定整体SHA/尺寸/窗口数和7条指令锚；显式`--sources`只读上述四固定源做完整SHA与PE/ELF窗口复核，缺源失败不降级。工具不导入gateway、不自动探索源、不写缓存或文件。

本轮实际执行：`python3 -B tools/research_pet_equipment_count.py` PASS（26窗口/7指令锚，原源认证0，归档截断/追加/改首字节三项拒绝）；`python3 -B tools/research_pet_equipment_count.py --sources` PASS（同26窗口/7锚、四完整源重认证，加原server内存追加字节共四项拒绝）。脚本内存compile和三个交付文件末尾换行/无尾随空白均PASS。四组长度算术是明确合成向量，没有执行原指令或发送数据。未运行默认unit及应用全套测试，以保持root正在冻结的实际工具边界。

仍缺真实8F（尤其n=0/1/2）与对应BC、真实53→8E→67、等级拒绝90、静默拒绝/中断和正常保存重登证据。六新宠当前只有复活前公开记录；该静态研究既不授权消费，也不称召唤、收回、战斗/跟随或持久化已经实服通过。

root审查：2026-12-07复核三交付SHA、完整报告/复验器，实际 --sources 输出26窗口/7锚/四原源认证/四负向拒绝通过（var/t273-root-source-01.json）。接受有限静态契约，未接受实服转换。另派T275独立worktree实施，主工作树生产代码暂冻结。
