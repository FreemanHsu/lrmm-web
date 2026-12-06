# T045 · 已有技能与角色自疗的有限调查

2026-12-06，研究起点 `fe51664`，只读原 1707 EXE、已定位 ZoneServer 副本、原 SCT、历史非认证 fixture 与本地离线 ext 快照的四个静态技能表文件。没有登录、SQL、实服连接、新抓包、管理命令、施放或消费。只写本报告、复验工具与 T045 交付单。

结论：**已经有足够静态证据实现“技能只读列表”和隔离的“角色 6 号治愈术→自己”codec/意图候选；还没有真实施放结果，不能直接宣称可用或将按钮投入实服。** 历史 `entry-packets.json` 明确持有 18 项角色技能，包括治愈术 5 级，技能点 90。当前八宠角色是否仍为同一技能状态必须以后正常入图被动确认；本轮不补登录。

## 入口清单与范围

原 `h003.sct` 写明 I 键/右下技能按钮；窗口包含英雄与装备宠物 1/2/3。`h008.sct` 写明角色技能、宠物技能及药水拖入快捷栏，F1–F10、Tab 换页共 20 格。对应资源 `skillwin.an`、`skillwin_New.an`、`skillinfo.an`、`maindown_skill.an` 已存在。这是原资源入口证据，**没有运行 Windows 确认实际键盘焦点/拖放/保存行为**，本轮不把文字当作完整热键实现证据。EXE `0x40283f–0x402875`、`0x402930–0x402990` 会在技能列表变化时检查两页共20个快捷记录，清除不再可用的角色技能项。

以下完整列出本轮定位的角色/宠物战斗技能协议族与邻近易混淆入口；“列出”不等于所有分支已还原，也不声称排除了未知版本扩展。地址为原虚拟地址，关键机器码在文末归档。

|入口|角色/宠物及依据|本轮深度|
|---|---|---|
|S→C `4A`|角色全量技能；`XHERO::MakeAllSkillInfoPacket@0809ca60`、`SendSkillInfo@080a9eb0`；client dispatch `414867→4027e0`|严格结构/历史样本已确认|
|S→C `46`|角色可用技能点 u16；`SendSkillPoint@0809c3f0`；client `414894→4029a0`|3B；历史 `465a00`，不等于属性分配点|
|C→S `48` / S→C `47`|角色技能分配升级；dispatch `080886c9→C_Skill_Level_Up@080dc380→SkillLevelUp@080a4bb0`；client `414885→4029c0`|仅索引。48含计数/标志和技能/投入SP组；47有状态分支，不能复用4A parser|
|S→C `49`|新学习单技能8B；`LearnSkill@080b91a0`、client `414876→40c140`|仅索引。学习可能经NPC/Lua，不能发一个猜测的“49学习请求”|
|C→S `98`|统一施放：caster=3角色，0/1/2出战宠；server dispatch `08088955→080dfee0`；hero `41cbc0` / pet `41b6b0`附近|角色自疗深入，宠物仅协议入口|
|S→C `99`|本施放者 alarm：成功、失败/拒绝共用；`080ce400`；client `414ba0→404090`|8B parser；无真实样本|
|S→C `9A`|单目标施放广播，角色/宠物/怪共用；`080ce380`；client `414baf→40f4b0`|11B parser；无真实样本|
|S→C `95`|范围技能广播；`MakeCreatureUseAreaSkillPacket@080cfe80`；client `414b82`|9B首记录+u16数量+循环效果记录，仅索引，不用于自疗|
|S→C `45`|持续技能效果启动，`SendStartEffectSkillPacket@08079c40`；client `4148a3→40d4c0`|仅索引；与效果结束/刷新族须另立任务|
|S→C `BD` / `BC`|自己/出战宠属性增量/全量；`SetAsyncSTS@0809c720`；技能HP/MP实际结果在此同步|自疗只使用角色3的HP index10、MP index11，绝不按动画减加|
|宠物 `67` +资源/等级/状态|120B核心记录并不是角色4A列表；`SetUsableMonsterSkills@0807ab70`、`SetSkillIdx@08091e50`、`UseSkill@08094040`、`UseAutoSkill@080923e0`、`IsAutoSkill@080942e0`|宠物手动/自动技能另有资源类别/等级/覆盖技能推导；不能从4A推断宠物已会技能；本轮未给宠物可用列表parser|
|S→C `44`|`SendMixSkillInfo@0809c0c0`：10项u16的合成技能成长|排除：不是战斗技能，也不是宠物技能快照|
|`4B/4C/4E`、C→S `4D/4F`|client `402d40/402c40/402b80` 和 server `C_Hench_Item_Equip_Off@080dc490` / `C_Hench_Item_Euqip@080dc3a0`|排除：宠物物品穿脱族，邻近4A不代表技能|

`skillinfo.sct` 共31行；角色名字索引1–13、23–31，宠物技能候选14–22。同名并非同ID：角色治愈6，宠物治愈17。`SetUsableMonsterSkills` 默认分类映射到14–21并允许显式覆盖；不能仅凭行号断言每只宠物拥有这些技能。只深入 **6/lv5 对自己**，不包括学习、升级、宠物施放、群疗12、伤害技能、PVP或装备效果。

## 角色入图列表：已被历史样本证实

`4A count:u8 { skill:u8, level:u8, allocated_sp:u16LE, opaque:4B } × count`，总长严格 `2+8*count`。server循环32槽；入口索引检查上限31。client `4028e0` 每次读8B，只使用前4B。server `809cabc–809caf3` 仅给局部结构的前4B赋值就 AddStruct(8)，所以后4B必须保留为不解释的原始尾部；**没有初始化保证，不可认作剩余CD、技能经验或指针身份，也不显示其数值。** 此历史包所有尾部恰为 `06180618` 不是业务常量。

server `LearnSkill@080b9248` 初始 level=0，把 learningSP 写入+4；升级路径对投入SP处理，因此该u16为已投入SP，不是MP消耗。严格解析保留 level0（已学但尚无可用级别），不把0级当可施放。当前资源级别上限各不相同；研究parser保守允许0..9，生产应额外按已验证目录判可用。拒绝重复ID、未知ID、截断、尾随和计数不符，原子应用完整列表。server32槽与client20个显示槽的上界差异保留；不要凭client20槽截断服务器列表或假造成功。

历史列表（仅旧fixture，不是本次实时状态）：

|技能ID|等级|技能ID|等级|技能ID|等级|
|---|---|---|---|---|---|
|1|7|2|7|3|5|
|4|6|5|7|6|5|
|7|5|8|5|11|1|
|12|2|13|2|23|3|
|24|3|25|3|26|2|
|27|3|28|3|29|2|

`gateway/standalone.py` 已把4A/46列为 REQUIRED，但目前只保存 `initial_sections` 元数据，不解析技能；捕获白名单也没有4A/46/99/9A。不能从新日志“没有技能包”推导角色没技能。默认工具仅审核仓库两份固定 fixture，二者均无98/99/9A/95；不是扫描所有本机原始抓包。`entry-packets.json` 是已审核非认证入图样本，可以直接成为只读parser验收输入。

## 唯一深入机制：角色治愈6/lv5→自己

### 请求与目标

原client `41cc33–41ccf2` 逐字段写：

`98 caster:u8 skill:u8 target_kind:u8 target_entity:u16LE target_owner:u32LE target_character_slot:u8`，共11B。

自疗固定 caster=3、skill=6、target_kind=3，entity取当前66自己的裸实体ID。最后5B来自当前角色的身份字段；client自己/自己宠物分支 `41ccc5` 使用本人identity，远端分支 `41cca4` 使用远端identity。server `80dfefd–80dff32` 按相同宽度提取；target0..3调用 `CheckClientInfo(target_entity,owner,character_slot)`，target4走怪物索引上限1023分支；caster3调用 `XHERO::UseSkill`，0..2调用宠物 `UseSkill`。

**实施依赖**：`GameClient.connect` 中已有认证响应的uid和选择的slot，但只保存为局部变量/zone私有envelope。下一实现应在该client实例私有持有当前身份（并随连接销毁），由网关生成目标，禁止从HTTP参数取owner/slot、禁止把其值写入SSE/日志/fixture。不需要新认证抓包；本研究没有打印真实identity。短矢量 `9803060316007856341202` 的owner=`0x12345678`完全虚构，只验证编码，不可发送。

### 范围、消耗、冷却

`s_SkillData` 的 `.frm` 明确字段顺序 `skill_index,level,consumedMp,maxTargetDistance,targetRange,requireSP,continuityTime,coolTime`。`loadSkillData@08080b20` 将它们写入16B运行结构，`CallSkill`实际读取同表。离线MYD每16B固定记录（首字节FF是记录标识，后15B对应字段）；只归档治愈1–5级短行，5级偏移576：

`ff 06 05 46 08 00 4600 00000000 a00f0000`。

因此此静态表的5级：**70 MP，最大目标距离8，targetRange=0，requireSP=70，持续时间0，coolTime=4000**。字段时间与client `404151` 调 `KERNEL32/GetTickCount` 后加技能u16冷却、server tick比较链对应毫秒。这里只证明原快照值，未重新核对当前运行内存表；不能把它伪装成实时配置证据。原 `spl154.sct` 首行末项也是4000；其第12个字段为65，尚未逐列还原SCT，**不能用这个65替代已经有字段名证据的server MP70**。

`chkPrecondToUseSkill@080a37a0` 检查禁止状态、已学技能、当前MP >= consumedMp，并比较当前server tick与 **角色全局最后技能时间+上次coolTime**。因此不是每个技能独立冷却；`807cee7–807cf0a` 存角色共享时刻和duration。`807c677–807c691`算扣MP，角色分支 `807ca02–807ca27`以stat11调用SetAsyncSTS，最终发 `BD 03 0B value:u16`。这是MP实扣，不是道具/金币消费。没看到自疗分支消耗物品；不推广到其它技能。

距离检查 `807c27e–807c2ba` 调 `xGetTileDistance`与表最大距离比较，超距返回code3。`GetBattleRelation`返回0的相同目标分支直接跳 `807c2c0`，自疗无寻路/跨实体目标依赖；本轮无需冒险为其它距离目标复用普通攻击自动接近。地图/PK/状态检查仍属于server权威，不能因为自疗就在网页硬判永远合法。

治疗公式定位 `CActiveSkillFormula::GetPositiveValueByHealing@0804e140`：读取施放者属性，计算恢复量，并以目标当前HP与maxHP夹取；满HP可得到0恢复量。结果仍有MP路径，UI应明确显示消耗并允许本地关闭未发送选择；不能把“HP没增加”当拒绝，也不能本地决定回血。技能效果图/动作/音效的资源序列与Windows时序未研究，不承诺完整表现。

### 回复、拒绝与权威属性

|消息|严格结构|解释边界|
|---|---|---|
|99（8B）|opcode; packed:u16; result:u8; skill:u16; value:u16|packed=`caster_kind<<13 \| target_kind<<10 \| target_id`。没有施放者ID/事务ID；只可关联本连接唯一pending，自疗还须目标kind3/id相同且skill6|
|9A（11B）|opcode; source:u16; target:u16; result:u8; skill:u16; value:u16; level:u8|source/target=`kind<<13 \| entity`，这里是13位entity形式，**不能套用99的10位目标布局**；别人广播不证明本请求成功|
|BD角色（5B）|`BD 03 index:u8 value:u16`|index10 HP、11 MP；属性逐包即刻权威同步，与intent确认分开|

`XHERO::UseSkill@080b3a78` 调driver后，返回非1会生成99；成功路径driver `807c77b–807c885`也发99并广播9A。在本机静态分支中：1=driver成功，2=MP不足，3=超距，4=共享冷却未到，5=目标关系/条件不允许，6=施放者禁止状态，9=技能不可用；其余结果保留raw，未经逐分支验证不翻译成某个具体中文错误。`404135–404177`原client对0、1、14都设本地冷却，说明通用技能结果枚举比“1成功/其它全无效果”复杂；首个自疗实现只把确证的1视为成功，其余未知进入不确定状态，不猜回滚。

拒绝99的value不是“剩余冷却毫秒”：`UseSkill`局部value地址交给driver，某些早退尚未写它，拒绝时可能没有有效业务意义。禁止根据它算重试时间。成功value也不能一律叫“恢复量”：driver传入99/9A的是局部`-0x10`一路，治疗的正向变化另有`-0x12`/SetAsyncSTS路径，HP取BD。无效身份/目标在server若干分支直接return，可能完全没有99；超时必须重取完整状态，绝不自动重复98。正常自疗的实际发包顺序、HP=0/满HP、恢复值、MP变化、99与9A是否都被本连接观察到，还没有真实样本。

## 最小 parser / intent / UI 契约（下一实施提案）

1. **被动先行**：新66清空skills及complete；严格4A原子设置完整列表，46单独技能点；epoch/client/stream隔离沿现有契约。收到合法4A才可将其入图屏障完成。49/47尚未实现时不能静默保留旧可用状态，先失效并重新同步。未知结构不部分应用。UI只读I/技能入口展示名称、级别、可用点、缺失状态；不附带“学习/升级”按钮。
2. **仅自疗意图**：建议 `/api/skill/self-heal` 接收epoch、request_id、expected={skill:6,level:5}；不能接任意target/owner/bytes。当前ready+技能快照完整+HP/MP已知+活着+无移动/普通攻击/NPC/资产未决，MP至少70、共享CD已过。这些是首版保守门禁，非所有原版许可的完整复刻。唯一request_lock内再次确认；同ID不重复发；跨epoch不重发。当前身份必须从同一GameClient私有状态读取。
3. **状态**：pending→confirmed/rejected/unconfirmed/conflict。自身99 result1证明技能处理成功，但资产/生命显示只取BD/BC；初版确认应等自己的99(1,skill6,target=self)及本次收到的HP/MP权威同步，不能按“HP比之前大”或“恰少70”归因（自动恢复可能交错）。9A用于表现/辅助核对，不再扣血/回蓝。缺一、未知结果、意外技能快照变更或发送异常保持不确定并重同步，不重发。所有同epoch迟到回复的归属窗口必须封闭后才放下一次；单pending也不能单独解决超时后迟到包。
4. **UI**：只暴露“治愈自己（70 MP）”与预计共享4秒CD；以server拒绝纠正，不能伪造server剩余CD。满HP仍可能耗MP，明确提示。未发之前可取消选择，发送后不能提供“取消并退款”。刷新/重连恢复快照不重放技能；热键绑定不能在输入框焦点或菜单未决时偷偷施放。正式F栏/拖放持久化另立范围。
5. **结果来源**：工具中的strict parser是研究矢量，不导入production模块；不为了通过测试给gateway新增可发送入口。本报告可供下一codec/被动UI有限任务直接评审。

## 还需的真实样本与验收界限

- 首先在主agent下一次已安排的正常入图中，仅被动解析4A/46，确认现角色确有6/lv5和MP；不要额外登录、读DB或创建技能。
- 若主agent另行授权一次有MP消耗的自疗，最小非认证白名单应包含4A、46、99、9A、BD、BC以及epoch/时间，**不记录认证包、owner/slot或含身份的原始98请求**；可记录固定skill、target=self、长度与发送次数。先取得正常成功、满HP值0、MP权威同步，再讨论拒绝样本。
- 冷却/MP不足/禁止状态拒绝优先自然观察，不为覆盖率耗光MP或攻击制造伤害；没有真实样本的拒绝分支保持静态/合成等级。断线时pending已发不重试、旧epoch回复、SSE恢复、同ID幂等可先离线验证。
- 真正施放前还需确认server当前静态技能数据与离线表适用性；目前仅服务器二进制历史指纹关联可信，不能把旧静态MYD称为当前运行值。无需为此开放任意SQL/API。
- 本轮不验学习/升级/所有技能、宠物技能、其它目标/范围、多角色/PVP、图像声音、真实冷热状态恢复、持久化。研究结果不改变C03/C04为已实现，不标完整客户端。

## 复验方法和归档

默认只读仓库：`python3 -B tools/research_skill_basics.py`。验证两个fixture的SHA、18项技能和90点、机器码片段各自SHA、5条静态行结构，以及合成98/99/9A和畸形输入；不需要/tmp或原版文件。归档片段自校验仅证明归档内部一致，不声称重新验证了原二进制。

完整原文件复验：

```sh
python3 -B tools/research_skill_basics.py --full-source \
  --client '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe' \
  --server /private/tmp/lrmm-growth.eTFN7n/ZoneServer \
  --script-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script' \
  --root-image /Users/jun/Documents/lrmm/server-test/run/root-read.raw
```

`--server`仅示例研究现场位置，可换成同SHA持久副本。工具无默认临时路径、不写缓存、不执行原程序、不连接数据库；full-source对PE/ELF整文件和关键VA、SCT整文件、四个静态表整文件与行偏移逐项复验。原反汇编文字散列沿 `research_inventory.HASHES` 记录，机器码归档来自PE/ELF本身，结论不依赖反汇编文本仍在/tmp。

下面归档仅非认证历史4A、原程序机器码和静态技能数据。每个anchor含来源/VA/语义索引/原bytes/SHA，便于离线反汇编复核。

<!-- T045-ARCHIVE -->
```json
{
  "source_sha256": {
    "client": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a",
    "server": "5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb"
  },
  "fixtures": [
    {
      "path": "tests/fixtures/entry-packets.json",
      "sha256": "b6231da1921141e97d115f110cf9e413300187c1eb11e3691fdaaebd148da63a"
    },
    {
      "path": "tests/fixtures/gameplay-fixture.json",
      "sha256": "94d789eb788b79cbea5ba6de00cd8f3bc27fb8b8255f5babdd0403bb85c2217f"
    }
  ],
  "historical_4a": "4a1201073c000618061802073c000618061803052d0006180618040669000618061805074b00061806180605460006180618070532000618061808054100061806180b011400061806180c022d00061806180d022d000618061817034b000618061818034b000618061819033f00061806181a024100061806181b033f00061806181c033f00061806181d02410006180618",
  "historical_skills": [
    [
      1,
      7
    ],
    [
      2,
      7
    ],
    [
      3,
      5
    ],
    [
      4,
      6
    ],
    [
      5,
      7
    ],
    [
      6,
      5
    ],
    [
      7,
      5
    ],
    [
      8,
      5
    ],
    [
      11,
      1
    ],
    [
      12,
      2
    ],
    [
      13,
      2
    ],
    [
      23,
      3
    ],
    [
      24,
      3
    ],
    [
      25,
      3
    ],
    [
      26,
      2
    ],
    [
      27,
      3
    ],
    [
      28,
      3
    ],
    [
      29,
      2
    ]
  ],
  "sct_sha256": {
    "h003.sct": "b66ba7adeeb49adfbabf45e2f2d8923679775d23ca5b2f4ccf80c06c0a8f3e0e",
    "h008.sct": "151048e3da241bba803e20bee3d605fe60038aaba6ddeb1bb1ffce1151e0908e",
    "skillinfo.sct": "ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899",
    "spl154.sct": "c6fb33196a96304292cb7c3ce1a1cc7c457c3c45c5c5bad6d583fdbbe394651d"
  },
  "table_sha256": {
    "s_SkillData.frm": "9f4bf2563f0bf8269510253dc9993031daaade0ff3ae376fbe3ebc32900c0835",
    "s_SkillData.MYD": "5d1e9b9d12dd39de495010fcc305ea26f8399567246d8c2ffd408a127dfac9fd",
    "s_SkillProperty.frm": "3cf2b4ec7c827d37cd1ec66daec5b8824086071c7418fdd8fc0e5136dcecdb60",
    "s_SkillProperty.MYD": "412ff925becf4b2eaf231577a8010a6d890b8f8efa10dc5dfc21d304918afea9"
  },
  "healing_rows": [
    {
      "offset": 512,
      "hex": "ff060110080004000000000070170000",
      "sha256": "49ac2bd0d038368fb4b0247a629c75296efc4735637511cbff5741dedda036f5",
      "values": [
        255,
        6,
        1,
        16,
        8,
        0,
        4,
        0,
        6000
      ]
    },
    {
      "offset": 528,
      "hex": "ff06021e08000d00000000007c150000",
      "sha256": "67f4710af11a38183625f15be704895b785f4ef82fcafd28a9bc2e9ad8527b11",
      "values": [
        255,
        6,
        2,
        30,
        8,
        0,
        13,
        0,
        5500
      ]
    },
    {
      "offset": 544,
      "hex": "ff06032808001b000000000088130000",
      "sha256": "88cda2fb2d4959a5d886f762c077cb40b9e385c42b3ebc447c25937c831ffc1e",
      "values": [
        255,
        6,
        3,
        40,
        8,
        0,
        27,
        0,
        5000
      ]
    },
    {
      "offset": 560,
      "hex": "ff06043c08002e000000000094110000",
      "sha256": "55dd63601aa471c291796b6a854a8d042f1beb972b2298ab4197389fa3e665b9",
      "values": [
        255,
        6,
        4,
        60,
        8,
        0,
        46,
        0,
        4500
      ]
    },
    {
      "offset": 576,
      "hex": "ff0605460800460000000000a00f0000",
      "sha256": "3f61abaaa245d4d6968208a653a19113234b9ba9d5aa84a31097c591c29b2a08",
      "values": [
        255,
        6,
        5,
        70,
        8,
        0,
        70,
        0,
        4000
      ]
    }
  ],
  "anchors": [
    {
      "source": "client",
      "va": "0x4028e0",
      "label": "4A reads 8B, applies first 4B",
      "hex": "6a088d542414528bcde872ee04000fb64424108a4c2411894603668b442412880e6689460b6689460966895e07c646ff0183ee1c4f75c9",
      "sha256": "fafa4846f7d810992aeafe980f2c0a14e510eb9d2d460ec3917842333f3589e4"
    },
    {
      "source": "client",
      "va": "0x40281c",
      "label": "native 20 skill slots",
      "hex": "b8ad1a890089580388186689580b66895809668958078858ff83c01c3ddd1c89007ce2a0",
      "sha256": "2ba6d274ddf8f1d084049598f19ef30f4719b101fb4e0176182c13a90ff3eeb8"
    },
    {
      "source": "client",
      "va": "0x402930",
      "label": "20 shortcut entries invalidated",
      "hex": "33d23bf37e4eb9b01a8900eb038d49003859fd75358d0417c1e00380b8057063000275268b293ba800706300751c889804706300c78000706300ffffffff88980570630088980670630083c11c4e75c08b7424104283fa0a7ca883c70a83ff147c9e",
      "sha256": "aa1125b0286bda1f19c202c661d07e77df55b85b89e8346cf05d2bf73e9ffcd3"
    },
    {
      "source": "client",
      "va": "0x41cc33",
      "label": "hero 98 encoder and identity branches",
      "hex": "68980000008d4c2410c784240416000000000000e8744903006a038d4c2410e8694903008b842408160000508d4c2410e8584903008b462c508d4c2410e84b4903008b4628508d4c2410e85e4903008d8f685600003bf174398d97605800003bf2742f8d87585a00003bf074253bf774218b86d8000000508d4c2410e84c4903008a8edc000000884c24088b54240852eb1f8b87d8000000508d4c2410e82b4903008a87dc000000884424088b4c2408518d4c2410e8d34803008d54240c52e8e974ffff",
      "sha256": "d7170431cb5e00c601931086ca51f3a6f3ea52589687d41f90fe09d03eda5a7a"
    },
    {
      "source": "client",
      "va": "0x41b6e1",
      "label": "hench 98 encoder",
      "hex": "68980000008d4c2410c784240416000000000000e8c65e030033c08a87e40000008d4c240c50e8b45e03008b8c2408160000518d4c2410e8a35e03008b462c508d4c2410e8965e03008b4628508d4c2410e8a95e030081fed86d8900743981fed06f8900743181fec8718900742981fe7017890074218b86d8000000508d4c2410e8995e03008a96dc000000885424088b44240850eb198b0d48188900518d4c2410e8785e030033d28a154c188900528d4c2410e8265e03008d44240c50e83c8affff83c404",
      "sha256": "c15bcdcd3d403a5fd19decff3ea382db2c07c1771533d172824de0a8943eac37"
    },
    {
      "source": "client",
      "va": "0x404099",
      "label": "99 seven-byte extraction and bit fields",
      "hex": "6a078d44241450e8bbd604008b4424108bd88bc8c1eb0dc1e90a80e30780e10725ff03000080fb03884c240c8bf875158b54241352b970178900e8b87c010088",
      "sha256": "86151ebc8ff87c035244822bbfbdd3bd4f299a3169e4c6c19947c5cf48cc109b"
    },
    {
      "source": "client",
      "va": "0x404112",
      "label": "native 99 codes 0/1/14 set cooldown",
      "hex": "0fb75424130fb644240b6bd23203d08b0c958ccbd2000fb64424128bd169d27802000083e80056668bb2de769800740848740583e80d752d66890ddc755300ff1520b2510080fb03750c0fb7ce03c1a3fc0e5500eb0f0fb7d60fb6cb03c289048d000f5500",
      "sha256": "ea05d249e76a29d689143863d2d5db452adabe036cf7392c643f29a7cff47f05"
    },
    {
      "source": "client",
      "va": "0x40f4b9",
      "label": "9A ten-byte extraction and bit fields",
      "hex": "6a0a8d44241850e89b2204008b4424148b5424188bd825ff1f0000894424088b4424168bc8c1e90d80e10725ff1f00006a00c1eb0d5280e307884c24148bf8e8",
      "sha256": "07b81dd10896804598f009d175a8008f3b7b9941874eba87393e79f683f51eed"
    },
    {
      "source": "server",
      "va": "0x809ca60",
      "label": "4A entire builder, opaque last four bytes",
      "hex": "5589e557565383ec1c8b7d0c8b7508893c24e819fd0200c74424044a000000893c24e849fd02000fb686d8870100893c2489442404e836fd020080bed887010000745d31dbeb0b83c30c81fb80010000744e80bc33dc8701000074eb0fb68433dd8701008845ec0fb68433de8701008845ed0fb78433e087010083c30cc744240808000000893c24668945ee8d45ec89442404e8b808030081fb8001000075b283c41c5b5e5f5dc3",
      "sha256": "92581e7ef10f9d4fd867ed1d5ab95b4970fb1ee8004a3c527a1fc142eb8f5464"
    },
    {
      "source": "server",
      "va": "0x809a460",
      "label": "single skill info first four bytes",
      "hex": "5589e50fb645108b4d0c3c1f77328b55080fb6c08d04408d9482d0870100807a0c00741c0fb6420d88010fb6420e8841010fb7421066894102b8010000005dc35d31c0c3",
      "sha256": "415cc00658bac859913fc75be3227e5735729dfda7f1d9d8a5e427de3cf08db6"
    },
    {
      "source": "server",
      "va": "0x80dfefa",
      "label": "98 extraction widths",
      "hex": "891c24e8eec8feff891c248845eee8e3c8feff891c248845efe8d8c8feff891c2489c6e85ed4feff891c2489c7e834d4feff891c248945f0e8b9c8feff89f280fa040f879e",
      "sha256": "8fa40743d1d4ea3c00f90222eea361856a55e5e8b05d328d5bc658f7c4545db4"
    },
    {
      "source": "server",
      "va": "0x80dff44",
      "label": "target identity and caster/skill bounds",
      "hex": "0fb6d88b45f0895c2408894424040fb7c7890424e883aafaff84c00f84eb000000807def1f7715807dee03900f8407010000807dee020f8688000000",
      "sha256": "d6fa92bcb20ad1d206bf09e193ca404c4a4a0d5db4960a3800df9a315e26119e"
    },
    {
      "source": "server",
      "va": "0x80e0008",
      "label": "98 pet dispatch",
      "hex": "0fb7c789f28944240c0fb6c20fb755ec894424080fb645ef69d290da0100894424040fb645ee0315dc05100969c0540500008d841080020000890424e8f73ffbff",
      "sha256": "e9a499e061a33b92c3d4749087fb6cc3686702d7709e04b8d239f99e65af584d"
    },
    {
      "source": "server",
      "va": "0x80e007d",
      "label": "98 hero dispatch",
      "hex": "0fb7c789f18944240c0fb6c1894424080fb645ef894424040fb745ec69c090da01000305dc05100983c06c890424e8f0",
      "sha256": "75722fdcfe4107e0a2ff7f32b159ff8b49d961803c017944901c83b797bd27b3"
    },
    {
      "source": "server",
      "va": "0x80ce400",
      "label": "99 builder",
      "hex": "5589e583ec280fb74d14895df40fb6450c8975f88b5d20897dfc8b75186681f900048b7d1c0fb655107753c1e00d09c8c1e20a09c289f08845ef8b4508668955ed66895df266897df0890424e83fe3ffff8b4508c744240499000000890424e86ce3ffff8d45ed894424048b4508c744240807000000890424e832efffff8b5df48b75f88b7dfc89ec5dc3",
      "sha256": "46cfea27a7c6dd330f663e1407f5eff0d690e5f7ce3170b051719c2be2449d45"
    },
    {
      "source": "server",
      "va": "0x80ce380",
      "label": "9A builder",
      "hex": "5589e55383ec240fb6450c8b5d08c1e00d660b4510891c24668945f20fb64514c1e00d660b4518668945f48b451c8845f68b4524668945f98b4520668945f78b45288845fbe8c6e3ffff891c24c74424049a000000e8f6e3ffff8d45f2891c24c74424080a00000089442404e8bfefffff83c4245b5dc3",
      "sha256": "2134d17659b615dcb38c8c6927b644946ecd56a2f4dda7fb80a30c835eced043"
    },
    {
      "source": "server",
      "va": "0x80b3a78",
      "label": "UseSkill failure alarm",
      "hex": "e8f380fcff3c0189c20f84a00100000fb745f2895c2414c744240403000000c70424c0092508894424180fb6c289f2894424100fb7c78944240c0fb6c289442408e842a901008b4d08c7442404c00925088b81d0ae01000fb74002890424e8e50c0300",
      "sha256": "d8376b416177964056d7d9c1c263696fc1b6b98c45d7daf09ec653539c4b8f6c"
    },
    {
      "source": "server",
      "va": "0x80a37a0",
      "label": "hero MP/known skill/global cooldown preconditions",
      "hex": "5589e583ec18895df48b5d088975f80fb6750c897dfc0fb77d10e891c3fdff80bbd7ae0100007412b8060000008b5df48b75f88b7dfc89ec5dc380bb39d801000075e580bb9c8901000075dc89f03c20773989f20fb6c28d044080bc83dc87010000742766397b68b80200000072be8b8308d801000383a08a01003905f405100919c083e00383c001eba2b809000000eb9b",
      "sha256": "d47e13d8798c6a745502f3a97d29c25946982782d4ecb497895eefe3c5523278"
    },
    {
      "source": "server",
      "va": "0x807c27e",
      "label": "distance comparison",
      "hex": "8b85d8feffff0fb65dc88944240c8b85d4feffff894424088b8560ffffff894424048b855cffffff890424e8324c0100660fb6d3be030000006639d00f87e7f9ffff",
      "sha256": "4eba1c69f7dce9591c8d037cb2e8827a3b1a74d582a158d6e30cc469905bf748"
    },
    {
      "source": "server",
      "va": "0x807cee7",
      "label": "shared hero cooldown update",
      "hex": "698d34eeffff90da01008b15dc051009a1f405100989b4110c8b010089841174d80100e908f4ffff",
      "sha256": "f9d80c92703bd624b94ce8cb7e96934ba5432017e8f8bcb40af62c3f74cd0b39"
    },
    {
      "source": "server",
      "va": "0x807c677",
      "label": "MP subtraction",
      "hex": "0fb79552ffffff660fb645c789d16629c16639c219c0f7d021c180bd69eeffff03",
      "sha256": "f79c0c4c79edcafdd048264e4f2b24bfa766b82721bf3bb3db776ea0e190ccf4"
    },
    {
      "source": "server",
      "va": "0x807ca02",
      "label": "hero MP stat11",
      "hex": "0fb7c189442408698534eeffff90da01000305dc051009c74424040b00000083c06c890424e8f4fc0100",
      "sha256": "5084f2135669230a2cab0f05b2bce3a0442386066ed760392c9bda90f19332b8"
    },
    {
      "source": "server",
      "va": "0x809c769",
      "label": "BD actor3 index value",
      "hex": "c7442404bd000000c70424c0092508e853000300c744240403000000c70424c0092508e83f000300895c2404c70424c0092508e82f000300897c2404c70424c0092508e8af0c0300",
      "sha256": "6e081f1b5a3e3669fa5fb851b814e1a6dad9d67977bae7adabccecdc50945dd3"
    },
    {
      "source": "server",
      "va": "0x804e140",
      "label": "healing formula and max HP cap",
      "hex": "5589e583ec0c8b4d148b4520891c248b5d1889742404897c24080fb75108c600010fb741060fb77b140fb74b1801c2b856555555f7ea0fb6450c8d72110fb7d10faff00fb7c78d040639d07e066629f90fb7f189f08b1c248b7424048b7c240889ec5dc3",
      "sha256": "a3cfdc3fc765608d7603b65681a80ea55783a45c6e760e9947f33160d0f1bc87"
    },
    {
      "source": "server",
      "va": "0x807c77b",
      "label": "success alarm and broadcast",
      "hex": "e8d03300000fb78566eeffff8b8d3ceeffff8b9554eeffff893c24894424180fb68565eeffff894c24148b8d44eeffff89542408894424108b8538eeffff894c24048944240ce83a1c05008b8548eeffff897c2404890424e8e87f0600893c24e8b0ff04000fb68558ffffff8b953ceeffff8b8d38eeffff893c24894424200fb78566eeffff895424188b9548eeffff894c24108b8d44eeffff8944241c0fb68565eeffff89542408894c2404894424148b8554eeffff8944240ce8451b",
      "sha256": "f9d9c3545c1cf972e88d8c3bbccd9186d3f12d5b413087ec6128e5121aa3c14a"
    },
    {
      "source": "server",
      "va": "0x8080bf5",
      "label": "SkillData field mapping",
      "hex": "0fb6c30fb6d98d048089fac1e00503450cc1e304c60403018945d488540301884c03028b45dcc74424080200000089342489442404e8d19bfdff8b55d4884413038b45dcc74424080300000089342489442404e8b39bfdff8b55d4884413048b45dcc74424080400000089342489442404e8959bfdff8b55d4884413058b45dcc74424080500000089342489442404e8779bfdff8b55d466894413068b45dcc74424080600000089342489442404e8589bfdff035dd48b55dc894308c74424080700000089542404893424e83b9bfdff89430cc645e301",
      "sha256": "8cf9c248523d5ff46d7a2f20184121913e06391c2e4a02be7b379f0fec51ad74"
    },
    {
      "source": "server",
      "va": "0x80b9248",
      "label": "learn level0 and allocated SP",
      "hex": "8d9c98d08701008d4b0c885101c64102008b55dc66897104c6430c018b5de08951088b4d080fb7819c8a0100662b43346689819c8a0100",
      "sha256": "7dd396047d98f5907d04715f237e8ca98f84d754b1585593af4ed68e1d905641"
    },
    {
      "source": "server",
      "va": "0x8079c72",
      "label": "45 persistent effect",
      "hex": "c744240445000000893424e84e2b0500c744240403000000893424e83e2b05000fb7db895c2404893424e8bf370500c744240400000000893424e81f2b0500c744240401000000893424e80f2b050089fa0fb6c289442404893424e8fe2a05000fb685e3efffff89342489442404",
      "sha256": "4892e4f97127a48175ae9fae6d0fe0c8c4f1e1aa194aade1dc7e597c3604bf57"
    },
    {
      "source": "server",
      "va": "0x80cff15",
      "label": "95 area header",
      "hex": "c744240495000000893424e8abc8ffff8d45eb89442404c744240809000000893424e874d4ffff8b55e089342489542404e815d5ffff",
      "sha256": "706dfad2879092ce62e7d0d9878d35f78e3e349039a9d9b408528ce952314a3c"
    },
    {
      "source": "server",
      "va": "0x809c414",
      "label": "46 skill points",
      "hex": "c744240446000000893424e8ac0303000fb7839c8a010089342489442404e829100300",
      "sha256": "2f4de267d757ffb2ca8c02f5ab0639d0cca86b21e26ed838d396a61aee81c8be"
    },
    {
      "source": "server",
      "va": "0x809c0db",
      "label": "44 mix skill count10",
      "hex": "c744240444000000c70424c0092508e8e1060300c74424040a000000c70424c0092508e8",
      "sha256": "34052777089eecf36a3ef122bad035f444e6d9ac9c328af522b85e8b6f1db225"
    },
    {
      "source": "server",
      "va": "0x80886c9",
      "label": "48 level-up handler",
      "hex": "8d85e2efffff89442404893c24e8a53c0500e970fcffff",
      "sha256": "d4943ac8527d7d7081609637dd8e8281c08d8c38036f093dad527a75b6f2fb65"
    },
    {
      "source": "server",
      "va": "0x80886e0",
      "label": "4D 4F hench item handlers",
      "hex": "8d85e2efffff89442404893c24e89e3d0500e959fcffff8d95e2efffff89542404893c24e8973c0500e942fcffff",
      "sha256": "222d1b715090e04859e5e3d629e88bb4db5e82e426e63c02b271923e0fb64618"
    },
    {
      "source": "client",
      "va": "0x415069",
      "label": "RX 45 dispatch index",
      "hex": "1a",
      "sha256": "58f7b0780592032e4d8602a3e8690fb2c701b2e1dd546e703445aabd6469734d"
    },
    {
      "source": "client",
      "va": "0x414ea4",
      "label": "RX 45 dispatch target",
      "hex": "a3484100",
      "sha256": "a48300fb0ce4e812e839742de2083bda76c49fec5452338a22f89cbd2b866c8b"
    },
    {
      "source": "client",
      "va": "0x41506a",
      "label": "RX 46 dispatch index",
      "hex": "1b",
      "sha256": "77adfc95029e73b173f60e556f915b0cd8850848111358b1c370fb7c154e61fd"
    },
    {
      "source": "client",
      "va": "0x414ea8",
      "label": "RX 46 dispatch target",
      "hex": "94484100",
      "sha256": "27f918d112562fdbe0f7ef76687cb5bc6fcae572e0f4b6d2a159e1fda63720f3"
    },
    {
      "source": "client",
      "va": "0x41506b",
      "label": "RX 47 dispatch index",
      "hex": "1c",
      "sha256": "bd4fc42a21f1f860a1030e6eba23d53ecab71bd19297ab6c074381d4ecee0018"
    },
    {
      "source": "client",
      "va": "0x414eac",
      "label": "RX 47 dispatch target",
      "hex": "85484100",
      "sha256": "0df7b661e1ec53b1ee20a88695ae1719cf88be75981471bdb422fbdbefc13938"
    },
    {
      "source": "client",
      "va": "0x41506d",
      "label": "RX 49 dispatch index",
      "hex": "1d",
      "sha256": "1f18d650d205d71d934c3646ff5fac1c096ba52eba4cf758b865364f4167d3cd"
    },
    {
      "source": "client",
      "va": "0x414eb0",
      "label": "RX 49 dispatch target",
      "hex": "76484100",
      "sha256": "4ef383b8e7a983fdcfd1649fff8aa84de1df247c549dc6d2a376703ae9e97878"
    },
    {
      "source": "client",
      "va": "0x41506e",
      "label": "RX 4A dispatch index",
      "hex": "1e",
      "sha256": "9652595f37edd08c51dfa26567e6cd76e6fa2709c3e578478ca398d316837a7a"
    },
    {
      "source": "client",
      "va": "0x414eb4",
      "label": "RX 4A dispatch target",
      "hex": "67484100",
      "sha256": "26f5fc3d0fb5c019b29b3dd74ea6b28ab7f364a37a3e031132fd6598cd2db3b0"
    },
    {
      "source": "client",
      "va": "0x4150b9",
      "label": "RX 95 dispatch index",
      "hex": "4a",
      "sha256": "6da43b944e494e885e69af021f93c6d9331c78aa228084711429160a5bbd15b5"
    },
    {
      "source": "client",
      "va": "0x414f64",
      "label": "RX 95 dispatch target",
      "hex": "824b4100",
      "sha256": "fc9b1f746670b3cd2ca064fd9b69f8cdcd53af50452f8bd8e5b264c54ca91bfd"
    },
    {
      "source": "client",
      "va": "0x4150bd",
      "label": "RX 99 dispatch index",
      "hex": "4c",
      "sha256": "72dfcfb0c470ac255cde83fb8fe38de8a128188e03ea5ba5b2a93adbea1062fa"
    },
    {
      "source": "client",
      "va": "0x414f6c",
      "label": "RX 99 dispatch target",
      "hex": "a04b4100",
      "sha256": "cd4625fc5b7afe7f1fec0ccc39a21f2dc84508419e6a57a298f3992cf821a3a6"
    },
    {
      "source": "client",
      "va": "0x4150be",
      "label": "RX 9A dispatch index",
      "hex": "4d",
      "sha256": "08f271887ce94707da822d5263bae19d5519cb3614e0daedc4c7ce5dab7473f1"
    },
    {
      "source": "client",
      "va": "0x414f70",
      "label": "RX 9A dispatch target",
      "hex": "af4b4100",
      "sha256": "decc7788a8d13800eee69a3ea943e2991ace67c1e74c365d5d69f3b31c74864d"
    },
    {
      "source": "server",
      "va": "0x812cdfc",
      "label": "TX 48 dispatch target",
      "hex": "c9860808",
      "sha256": "056d9d3e2d05a35e5c752faff070d4a7447e9a8db06ed9f08e29b3c4da55c4ad"
    },
    {
      "source": "server",
      "va": "0x812cf3c",
      "label": "TX 98 dispatch target",
      "hex": "55890808",
      "sha256": "06353fcc19374651cafb6bdc52036cb2e6c33ce2f0eaf73dd34d4961a51f217a"
    }
  ]
}
```
