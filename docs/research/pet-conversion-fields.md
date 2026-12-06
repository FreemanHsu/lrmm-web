# T116 · 宠物转换字段与原始记录边界

2026-12-07，基于分派版本fd1e304的有限静态研究，待root审查。只读T103白名单四源；没有生命周期代码、网关接入、网络、18800、游戏、SQL、配置/凭据或system.dat读取；没有修改原目录或操作原八宠。

**8F/8E只能提供转换槽与三个装备duration，不能提供新的120字节67记录。** 派生视图继承当前源视图，保留收到的原67作为origin；转换更新位置/装备时效，BC更新14项属性及synergy。收回后的完整67才能替换origin record并产生新的record hash。BC的synergy对应record[100]，不是record[91]或budget[61]。

## 来源核验

先实际运行T103四源完整核验，SHA、25机器码锚点、9分派均PASS，再开始本任务读反汇编。仅使用以下四个显式源，没有自动扫描其它文件。

|标记|只读路径|SHA-256|
|---|---|---|
|C|`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|D|`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
|Z|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`|`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`|
|A|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm`|`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`|

下文C/Z地址都是VA；record offset为十进制、从67正文去掉opcode后的120字节起算；object/internal offset使用十六进制。不能把这三种偏移混用。Z的XHENCH_INFO基址记为H，XBATTLE_HENCH基址记为B，其嵌入H=B+4；因此BC的B+0x334与67的H+0x330是同一字段。

## 67字段到原客户端对象

C `402ef0..402f29`读取0x78字节后调用`41d360`，局部record起于`esp+0x10`。Z `XHENCH_INFO::MakeHenchPacketData@8095210`先清零120字节，随后逐字段写入。

|record offset /长度|源/客户端落点|转换投影含义|
|---|---|---|
|0/1，1/1|H+0xc/+0xd；C41d38c..41d3f2按storage/slot选择对象|8F设派生位置storage0/active；8E设storage1/pocket；不改origin字节|
|2/2|H+0xe；C41d3f2写object+0xe2|resource由源继承，8F/8E/BC不携带|
|4/25|H+0x10；C41d4e2..41d4fd拷贝名字到object+0x109|名字由源继承；不生成身份|
|29/1|H+0x29；object+0x140|现有sex由源继承|
|30/1|H+0x2a；object+0x108|现有variant由源继承；不补猜死活枚举|
|31/2，33/2，35/2|H+0x2c/+0x30/+0x2e；object+0x142/+0x144/+0x146|继承；35是服务端等级，33序列化上限200，其余业务名本任务不命名|
|37/8，45/8，53/8|H+0x34、+0x44、+0x3c；object+0x148..+0x15f|继承原值；不通过转换更新/命名成长和经验域|
|61/1|H+0x4c；C41d3f7→416b40写object+0xe5|budget继承；宠物BC没有budget字段|
|62/28|H+0x5e起14个u16，index7/8由H+0xaa/+0xac覆盖；object+0x160..+0x17b|stats继承；后续BC权威覆盖整个14项|
|90/1|H+0xa8；object+0x124|原字节继承；本任务不命名|
|91/1|H+0x52；object+0x125|现有record91继承；不是synergy|
|92/4，96/4|Z809566a..809566d写临时时效结构两个u32；C只把record92写object+0x1a0，+0x1a4使用本地time|宠物自身时效相关域，与三个装备duration分开；不由8F/8E三u32覆盖，也不假定转换后服务端值不变|
|100/1|H+0x330；C41d447..41d451写object+0x19e|synergy；BC末字节权威覆盖此视图字段|
|101/1|H+0x428；C41d5b3..41d5c1写object+0x1f0并夹到3|装备槽总数；保留原始值，不能因为客户端夹值便宣称服务端非3槽可兼容|
|102/2，108/2，114/2|H+0x42c/+0x454/+0x47c各装备结构+4低16位；C41d5fd..41d615|三个装备item索引；8F/8E不携带item，不得根据duration=0清item|
|104/4，110/4，116/4|上述三个装备结构+0x20；C41d5e0..41d5fa|三个装备duration，可由8F/8E按顺序提供新值|

装备记录仅在H装备结构首字节occupied非0时写item/duration，否则保留清零结果，依据Z8095684..80956d5。客户端按min(record101,3)初始化装备，每个内部装备对象24字节：存在+0、item+2、duration+8、本地接收time+12。三个对象基址为pet+0x1a8、+0x1c0、+0x1d8；8F/8E的写入点分别是pet+0x1b0、+0x1c8、+0x1e0及相邻time字段。空装备duration=0不代表宠物过期；装备item=0与装备槽总数也不是同一概念。

## 8F/8E实际复制步骤

C8F入口`413fb0`：读取pocket、active；`413fd5`调用本地time；`413fea..414009`对**源口袋对象**三个装备duration写包内u32，同时写本地time。接着`414013`调用450e50清源实体运行状态；`414018..41402a`调用`413d70(dstActive, srcPocket)`；创建主人出战对象、撤口袋对象，最后把角色位置写入出战对象并全选。这里没有读取record120。

C8E入口`414080`：读取active、pocket；`4140a5`调用time；`4140ba..4140d9`对**源出战对象**执行相同三duration/time覆盖；`4140e3`清实体运行状态；`4140ed..4140fa`调用同一复制器把active复制到pocket，再建立口袋、撤出战实体。53虽已撤实体存在状态，原对象属性仍供此复制器使用；网页应保留源视图/预像贯穿53。

复制器不是“修改67缓冲区”或单纯memcpy120：`413d70`先调用基类复制`413be0`（再调用409290），继承resource、budget、variant、25字节名字及其它运行字段；然后复制对象+0x138..+0x15c若干标量、14个u16 stats（413e17..413e2f）、+0x17c..+0x18c九个u16辅助属性、+0x190..+0x19c、synergy（413ee1）、+0x19f、宠物自身时效+0x1a0/+0x1a4（413ef9..413f0b）、三组24字节装备（413f11..413f98）、装备槽数+0x1f0。辅助属性/容器/渲染字段的全部业务语义未复原，不纳入网页公开投影契约。

Z8F `80b3f29..80b3f43`从B装备+0x430+0x28*i存在位及+0x450+0x28*i的duration发u32；空装备发0；循环总数来自H+0x428。Z8E `80abcc0..80abd36`固定三个装备，发口袋H+0x44c/+0x474/+0x49c的duration或0。这与67三个duration偏移一一对应。**本任务继续仅支持15字节的三槽8F/8E；不放宽未知长度。**

## BC权威覆盖范围

C分派BC→`403180`。active≤2时，`4031ab..4031b4`指定object+0x160，`40320b..403219`读28字节并读末u8到object+0x19e。原客户端不会因BC重写resource/name/sex/variant/record91/budget/装备信息/宠物自身时效。

Z `XBATTLE_HENCH::SendRefreshSTS@8092b90`：先将当前HP(B+0x76)、MP(B+0x78)夹到最大HP(B+0x7a)、MP(B+0x7c)；复制B+0x62的14个u16到包，index7由B+0xae、index8由B+0xb0覆盖；发BC、active(B+0x11)、28字节、synergy(B+0x334)。与67来源完全对应（B=H−4）。

可更新公开字段：

- `stats`：全部14个u16替换，包括相同值；index10=current HP、11=current MP、12=max HP、13=max MP。其余索引无需为生命周期额外命名。
- 既有派生`hp=stats[10]`、`max_hp=stats[12]`必须同步；如以后公开mp/max_mp，同步11/13。只更stats会留下旧的hp/max_hp。
- `synergy`：完整u8，不转bool；若尚无字段，从原67 record100可初始化，BC覆盖。不得误写`record91`。
- 不生成或改写origin `record_hex/raw_hash`。BC不是67，不包含完整记录，也不是永久身份。

BC还可更新其他出战槽；协同变化不只影响刚转换的宠物。既有玩家BC03是另一布局，不能套用宠物31字节布局。本任务不把某一次BC当成“全部协同刷新完成”的屏障。

## 下一纯模块的窄契约

建议模型分离`origin_record`（真实67、hash、原storage/slot及来源revision）与`view`（当前位置、继承字段、转换duration、后续stats/synergy）。字段名是建议，不要求当前公开API立即改名；关键是证据不能与派生值混淆。

1. 接收合法67时，保存恰好120字节原文（无opcode）。当前`pet_entry`的`raw_hash = sha256(body[1:])`边界正确，包含所有120字节，含storage/slot、未知字节、装备时效和未用槽零值；不包含0x67、外层帧、加密、JSON或接收时间。不为“只读字段变化”缩小hash边界。
2. 8F必须有已知同代源口袋视图/预像，目标空、槽合法、完整三duration；继承源当前视图，设置storage0/active及`equipment_durations`，标明conversion来源和stats待BC。既有stats可作继承显示，但不得声称为出战加成后的新权威值；本地actor从角色权威位置开始，不能沿用旧移动/攻击引用。
3. 原67保存为origin（包括原pocket位置、旧stats和旧duration）；若兼容字段暂仍叫record_hex/raw_hash，必须明确它们描述origin，不能把当前位置的新view与旧raw_hash当成“当前完整67版本”。不要patch bytes[0:2]/duration/stats再计算新raw_hash，也不要制造`67 + patched120`喂pet_entry。
4. 8F后的BC覆盖view stats、hp/max_hp和synergy，记录来源为BC。不会使origin变成active67；不能从BC补齐新的完整120字节。
5. 53仅撤active可用/actor/选择与运动战斗引用，保留pending/retired源视图，8E复制时应继承源的**当前已收BC投影**，不是重解析最早origin而丢失后续属性。8E建立storage1/pocket转换视图并覆盖三个装备duration；等对应完整67替换它，才更新origin/raw_hash。缺67保持partial/待同步。
6. 转换不改变“此宠由哪个源证据派生”的关系，但不建立永久serial。resource/名字/位置/hash都不是永久ID；相同record hash也不能当跨代宠物身份。对外操作并发版本应采用生命周期revision/generation及origin证据，不能单靠转换后仍未变化的origin hash。

仅用既有公开字段即可创建有限视图：storage、slot由转换；resource/name/budget/sex/variant/record91由源继承；stats先继承、后BC覆盖；hp/max_hp由stats派生；synergy从record100/最新BC继承、后BC覆盖；equipment_durations从转换。装备item/count与其它原字段可留在origin证据中，没有必要把未经实现的字段全部公开。

## 未确认与明确不推导

- 非3装备槽的服务端8F与原客户端固定3项读取差异仍未闭合；record101>3不因客户端夹值而获准兼容，record101<3也不直接猜包尾。
- 宠物自身时效92/96的完整模式语义、时间单位、转换时服务器可能调整的值未闭合；客户端使用本地time的行为不能变成网页伪造服务端time的依据。装备duration仅保留原u32，不推算到期或命名单位。
- 8F/8E不更新等级、经验、成长、宠物自身时效、装备item等线上的完整记录；继承是客户端派生视图，不承诺这些服务器内部字段严格不变。收回新67可以不同，禁止全120字节相等作为成功条件。
- synergy是完整公开字节的来源闭合，不是协同位图/枚举业务解释闭合。record90/91、stats0..9及复制器辅助属性仍保留未知命名边界。
- BC/8F/8E不携带永久serial、request_id、旧hash；不能单凭匹配槽把外来或旧代事件归因当前操作。没有证明“BC就是事务结束”，也未交付生命周期归约器/确认实现。
- 本报告为固定二进制静态证据，非实服包捕获、Windows视觉测试、存档落盘或当前运行实例核验。

## 固定机器码锚点

以下每条12字节，复验器按PE/ELF映射读取VA。短锚点用于定位，语义需结合上述范围；四源SHA校验支持对应反汇编基线。

|源|VA|机器码|
|---|---|---|
|C|0x00413ff5|`8b4424148bcd894604e8fdd6`|
|C|0x00414018|`0fb674241069f6f801000057`|
|C|0x004140c5|`8b4424148bcd894604e82dd6`|
|C|0x004140ed|`69c9f80100005681c1c07389`|
|C|0x00413e17|`8d86600100002bceba0e0000`|
|C|0x00413ee1|`8a8f9e010000888e9e010000`|
|C|0x00413f11|`8d97a80100008b0a8d86a801`|
|C|0x0041d447|`8a44247489955c0100008885`|
|C|0x0041d45b|`8dbd60010000b9070000008d`|
|C|0x0041d4cb|`888525010000898da0010000`|
|C|0x0041d5b3|`8a4424753c038885f0010000`|
|C|0x0041d5e0|`8b57026a00c6460400c60600`|
|C|0x004031ab|`6a1c8d8e6001000051eb553c`|
|C|0x0040320b|`8bcfe84ee504008bcfe8a7e4`|
|Z|0x080952c0|`0fb6464c8d565e88433d8b46`|
|Z|0x080952f4|`0fb786aa0000006689434c0f`|
|Z|0x0809530a|`0fb686a800000088435a0fb6`|
|Z|0x0809566a|`89536089435c0fb686300300`|
|Z|0x08095670|`0fb686300300008843640fb6`|
|Z|0x0809568d|`8d862c0400008b50048b4020`|
|Z|0x080956a9|`8d86540400008b50048b4020`|
|Z|0x080956c5|`8d867c0400008b50048b4020`|
|Z|0x08092be7|`0fb786ae000000668945ea0f`|
|Z|0x08092c49|`0fb68634030000c7042480e9`|
|Z|0x080b3f29|`80bb300400000074ce8b8350`|
|Z|0x080abccd|`8b8360160000c70424c00925`|

复验：`python3 -B tools/research_pet_conversion_fields.py`为archive-only；加`--sources`核验上表四个固定白名单路径、26机器码锚点及BC分派，并在内存破坏副本验证SHA拒绝。不存在的源或SHA不符直接失败，不降级通过。脚本不写文件、不连接任何服务。完整语义以本报告明确的控制流与字段范围为准，锚点存在性不代替语义验证。
