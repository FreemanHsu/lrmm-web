# T409 · 已有角色技能 SP 分配契约

2026-12-07。仅离线只读原 1707 客户端、同 SHA ZoneServer、既有原配置快照及历史公开报告；没有登录、网络请求、SQL、凭据、进程操作或资产变动。本任务仅新增本文和 `tools/research_skill_allocation.py`。不含 NPC 学习、宠物技能、重置技能或完整技能树。

**可以实现现有技能的单项 SP 分配；不能把主角色现有 90 SP 当作有可升级技能的证明。** 正常成功回复是 **46 → 47**，不是 47 → 46 → 4A。4A 是入图/重新同步全量；本次升级函数没有发送4A的调用。47 成功项本身携带新的权威等级与累计投入。

## 48 请求与服务器算法

完整明文 body：`48 count:u8 flag:u8 {skill:u8 additional_sp:u16LE} × count`；长度 `3+3*count`。它使用项目既有连接封装，不能另造 envelope。原客户端 `4829c0` 确认回调扫描最多20个技能显示记录，只打包本地暂存改动，正常请求 **flag=0**。单技能首版固定count1、flag0，示意 `480100010100` 表示给技能1再投入1SP，仅合成矢量，未发送。

server `C_Skill_Level_Up@080dc380 → XHERO::SkillLevelUp(XPACKET*)@080a4bb0`：

1. 先读count/flag及所有组，把各投入相加到u16局部变量；若总和大于当前可用SP，立即排队`4701`，不改技能/点数。
2. 逐组处理；技能ID须<=31、配置存在且角色已经学会。未学不变成学习。投入必须>0且不超过当前剩余SP；当前等级须小于配置`maxLevel`。
3. 从当前等级+1向上比较`allocated_sp + additional_sp`与每级`requireSP`（**累计阈值**），直到不满足或到maxLevel。新等级可保持原等级，也可一次跨多级。
4. flag0通常消费全部请求SP，允许“已投入增加而等级不变”；若算出的新等级是非0的maxLevel，则只消费到该等级累计阈值所需差额，余数保留。flag1对算出的任意非0等级都裁减到该等级阈值；这甚至可能使未达下一等级时消费为0，不能把flag1解释为简单“升一级”。本客户端正常UI不走flag1，首版禁止开放。
5. 先扣权威SP并调用SendSkillPoint排队46，再写新等级/累计投入，向47成功记录列表追加8B。每成功一项都会有一个46；最后发送一个47，批量不是事务，前面成功不会因后项失败回滚。

此函数没有校验角色等级、距离、MP、冷却，也没有扣物品/金币；不要移植98施放规则。只读配置的 `upgradeType`/`rquireUpdateType` 不在这个分配函数里判定，不能凭字段名增加门槛。网页可以沿现有统一未决操作互斥做保守门禁，但须注明那是实现的互斥规则。

**严格实现边界**：仅接受真实整数，ID1..31、投入1..65535、count1/flag0；禁止重复项/任意bytes/任意flag；额外验证`allocated_sp + requested <= 65535`、请求不超过当前可用SP、未满级及配置完整。原server这里没有可见的count数组边界检查、总数/累计使用u16；不能利用或探测这些边界。原UI20项不是4A的32槽限制，不能凭UI截断完整列表。

## 47 结果与拒绝

|情况|完整body|处理|
|---|---|---|
|总SP不足|`47 01`，严格2B|全局明确拒绝，不等46；无成功项|
|正常处理|`47 00 n:u8 {skill:u8 level:u8 allocated_sp:u16LE opaque:4B}×n m:u8 {skill:u8 reason:u8}×m`|严格长度`4+8*n+2*m`；status0本身不等于成功|

逐项reason：1=当前SP不足或请求投入0；2=当前已达配置maxLevel；3=ID超界/配置不存在/角色未学。未知全局status、未知reason保留原数值并进入不确定恢复；不得套99枚举。单项正常回包必须恰有一个对应技能成功项或拒绝项，不能两者都有、不能缺项/重复/其它技能。成功项level0仍合法；尾4B与4A相同，只前4B赋值，禁止解释、展示、归档成业务字段。

原client `4029c0` 在status0读成功数量和8B项，写该技能等级/累计投入；清暂存点。它不会可靠处理server的全部失败尾部，且非0状态分支期望额外count，与server仅`4701`不一致。**网关采用server实际发送布局，不能复制原client的越界/忽略行为。** 此处未将未知status2/3猜成某种布局。

`46 SP:u16LE`本身只是余额同步，无事务ID。单项成功须同上下文、提交后序号内同时有本项47成功记录及相符的46余额；依据当前配置算法判断差额，不能仅看等级上升。正常顺序静态为46在47前，观察器可累计二者，缺任一不确认。独立4A只刷新权威快照，不能补造旧操作ACK。拒绝若已观察到本操作相关变化则视矛盾/不确定，重取全量。

## 原版操作入口与确认

T045的I/技能面板入口继续复用。原client `48bd79–48bf08` 的加减按钮只改暂存：加1要求已学、无该行阻塞标记、暂存可用SP>0，且暂存累计低于资源本级允许上限；减1只撤销本轮已加点。不是点一次就发48，也不是撤回已消费SP。`48bf0d–48bf47`检测有改动后显示确认，回调`4829c0`：选择1发送，选择2重置所有暂存与显示余额、无发送；关闭相关技能面板`48bc6c–48bcc8`也清暂存。

原gamemessage.sct（加密原件SHA见归档），306：`要使用SP吗？@使用以后就不能退还了 @但您可以用[技能重置药]把所有SP点重置`；307：`把SP适用在对应的技能`；308：`取消了SP使用`；309：`[%s]技能已达到[%d]级了`。这里只复原确认/取消含义，不实现重置药。未运行Windows，不声称已验原窗口像素/键盘焦点。

首版网页单项“分配SP”可选数量、显示原等级/累计投入/可用SP和预计结果，确认前可取消，发送后无退款或撤销。区分“分配成功，等级未变”与“升级成功”。禁止本地提前改权威SP/等级；满级显示原因且锁输入。不得因90SP可用就启用所有行。

## 当前候选与配置依赖

`docs/evidence/t407-growth-entry-02/report.json`的5份公开技能快照一致，18项、90SP；与T045历史相同。下表max是原`s_SkillData`**最高已有行级别**，不是当前内存maxLevel的独立证明；原skillinfo.sct资源级别也吻合。必须核对当前s_SkillProperty.maxLevel才正式锁定规则。

|skill|当前level / allocated_sp|原表最高已有level / requireSP|
|---|---|---|
|1,2|7 / 60|7 / 60|
|3|5 / 45|5 / 45|
|4|6 / 105|6 / 105|
|5|7 / 75|7 / 75|
|6|5 / 70|5 / 70|
|7|5 / 50|5 / 50|
|8|5 / 65|5 / 65|
|11|1 / 20|1 / 20|
|12,13|2 / 45|2 / 45|
|23,24|3 / 75|3 / 75|
|25,27,28|3 / 63|3 / 63|
|26,29|2 / 65|2 / 65|

T212专用新角色initial_public/presentation/before_logout_public及T384 prior_after_public/last_owned_observation.public/last_public/reentry_public均 `skills=[] skill_points=0`。**这些已知角色没有可推荐的正常成功候选**；禁止修改角色/配置造候选，不能以已满技能失败测试代替成功验收。当前边界内可以实现协议、UI锁定与合成成功/拒绝/恢复；真实成功需主agent在合法游戏进度中取得已学未满级技能和足够SP，或找到本来就满足的角色。

最小后续只读配置核验（由root独占执行，本任务不读SQL）：对真正候选技能取`s_SkillProperty(skillIndex,maxLevel)`和`s_SkillData(skill_index,level,requireSP)`全部相关级别，记录二进制指纹/数据库来源/读时刻。原loader `8083eed–8083f07`把列8 maxLevel写入property+0x2b，分配函数实际读取该字段；Data+6是requireSP。表值仍不能冒充进程内存值，真实47/46及重登入图是实际结果证据。

## 实施/恢复契约

建议独立`skill_allocation_operation`，不要混入当前self-heal的`skill_operation`/99状态机。API只收 `{epoch,request_id,skill,points,expected:{level,allocated_sp,skill_points}}`，request_lock内重验当前epoch/client/world/zone、ready、完整4A+46屏障、已学记录及配置、共用资产/移动/战斗/NPC/技能互斥。发前guard在Connection写锁中再次核对；256ID上限、同ID原结果、不重复发、迟到HTTP不降级SSE终态沿现有契约。

47成功项是权威**增量**，严格全包解析后按ID原子替换现有记录，不能把n项当新的全量列表、不能清其它技能；未知技能或未归属47保守失效/同步。46正常投影余额，但不得把一次46直接当消费成功。47拒绝reason1/2/3且无变动可明确rejected；发送失败/部分成功/缺46/缺47/格式未知/冲突/超时均unconfirmed或conflict并仅关闭捕获的自身zone恢复。非online锁存，不让旧缓冲回复补确认；终态不被旧epoch、旧zone、迟到定时器改写。恢复读新4A/46，展示当前状态及此前结果不明，不重发48、不按差额补退款、不把恢复后最终状态伪装成旧ACK。

最小验证：单项未达阈值/恰达阈值/跨级/封顶裁减、全局4701/单项reason2/未知码、46先到/47先到/缺一、重复ID/跨epoch/旧zone/发送取消/迟到回包/恢复新4A；UI确认取消零发送、发送一次、余额等级只随服务器更新。合成例子不宣称实服通过。已有恢复证据应复用，不再重验无关98/地图/宠物路径。

## 证据与复验

`python3 -B tools/research_skill_allocation.py`只校验本文持久归档与合成结构；`--full-source`以工具内明确原路径只读复验PE/ELF、机器码片段和4个静态表指纹。没有外部临时产物依赖于默认模式。原路径允许从已有工具继承；全文及下面小窗口足以归档必要依据。完整函数散列覆盖server算法及client确认/结果处理，小窗口定位关键分支，不打印大反汇编。

本轮两种模式均PASS：19个小窗口、3个完整函数、确认SCT、4个静态表与15个阈值行；47成功/拒绝/未知reason及畸形矢量。另核对T407五份技能快照一致，18项等级均等于原skillinfo资源级别数；两新增文件无行尾空白。没有production变更、实服成功样本或恢复新验收。

<!-- T409-ARCHIVE -->
```json
{
  "source_sha256": {
    "client": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a",
    "server": "5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb"
  },
  "functions": [
    {
      "source": "server",
      "va": "0x80a4bb0",
      "length": 1145,
      "label": "SkillLevelUp packet entire function",
      "sha256": "1562e5fcd35203cc7923231160ba45675cb8813b2f69fe175ac8af485154948d"
    },
    {
      "source": "client",
      "va": "0x4829c0",
      "length": 494,
      "label": "confirmation callback entire function",
      "sha256": "e6b7ef8115c97ca1d44720f6cb6cf42a4c579e1326f41d6a666f830bbd568571"
    },
    {
      "source": "client",
      "va": "0x4029c0",
      "length": 442,
      "label": "47 handler entire function",
      "sha256": "91f3c3ea070068ffa26bc187174fd5af4b1618b0427d50d83000d96ace7f4b55"
    }
  ],
  "anchors": [
    {
      "source": "server",
      "va": "0x80a4bc2",
      "label": "48 count and flag",
      "hex": "e8297c0200893c2488854cdfffffe81b7c020088854ddfffff",
      "sha256": "cd4c3e10260e8bc071131af33f7171db07f227875523a4b5de8e7ce7fa6fb014"
    },
    {
      "source": "server",
      "va": "0x80a4c20",
      "label": "48 repeated byte-word and u16 sum",
      "hex": "893c24e8c87b020088442bcb893c24e84c8702006689445d8a83c3016601854edfffff39f375d9",
      "sha256": "f5213c1661707de47cf867e40b0d92ad907d8add48cd67cc3e988c3ff95ed2af"
    },
    {
      "source": "server",
      "va": "0x80a4c67",
      "label": "4701 global insufficient",
      "hex": "8b5d080fb7854edfffff6639839c8a01007358c744240401000000c70424c0092508e8427b0200",
      "sha256": "7050fc8b8febe1bdce5de53d4a9783b5a8d4c2a13825758eb2db112cf6bc760e"
    },
    {
      "source": "server",
      "va": "0x80a4d79",
      "label": "zero or insufficient item",
      "hex": "0fb79d60dfffff66399d52dfffff0f82680200006685db0f845f020000",
      "sha256": "01a0efc959bba3dae2d6b192571faabb1c01a2db2359c0399e0fcd5d08ece624"
    },
    {
      "source": "server",
      "va": "0x80a4d96",
      "label": "maxLevel rejection",
      "hex": "0fb6580e0fb6894b7c2508889d54dfffffbb02000000388d54dfffff888d55dfffff0f835b010000",
      "sha256": "19cfcd63f524ac1b86251ebceb6647381765a93106802bda433f014b9f92563f"
    },
    {
      "source": "server",
      "va": "0x80a4e03",
      "label": "cumulative threshold",
      "hex": "66039d56dfffff663b98468925087234",
      "sha256": "f735966097a898f5bc26875d7b117d009be1fecf25b1ad96561e1bd4b913889b"
    },
    {
      "source": "server",
      "va": "0x80a4e47",
      "label": "flag and max-level clipping",
      "hex": "89cb80eb017435389d55dfffff740980bd63dfffff0175240fb6d30fb78d56dfffff8d04b68d0442c1e0040fb780468925086629c866898560dfffff",
      "sha256": "70edae12e2e63662603468ee3d8cabb56d250a5938e997edd436e6f95bcafefd"
    },
    {
      "source": "server",
      "va": "0x80a4e83",
      "label": "SP debit then46 then skill update",
      "hex": "0fb78560dfffff66298552dfffff8b55080fb78d52dfffff66898a9c8a0100891424e84675ffff8b55088d04768d8482d087010088580e0fb78d60dfffff66014810",
      "sha256": "fb7b04a29a1838beafeba87f3dc2be175103ff6b0c30422552195b73d6fd32b9"
    },
    {
      "source": "server",
      "va": "0x80a4ed8",
      "label": "47 success first4 initialized AddStruct8",
      "hex": "0fb6500d8855ec0fb6500e8855ed0fb74010668945ee8d45ec8d8d70dfffffc74424080800000089442404890c24e8a5840200808550dfffff01eb33",
      "sha256": "f94c0e364ee47fc3551a6231658e97ddba4c80ccbe07409d17b763f1e2ed8465"
    },
    {
      "source": "server",
      "va": "0x80a4f14",
      "label": "47 failure skill and reason",
      "hex": "bb030000008d857eefffff89542404890424e8a57802000fb6c38d9d7eefffff89442404891c24e890780200808551dfffff01",
      "sha256": "83c32721011875a911a22e92233187a24805ff5ccac75f27c61cfc10d14146b6"
    },
    {
      "source": "server",
      "va": "0x80a4f5c",
      "label": "47 success count",
      "hex": "0fb68550dfffff89442404c70424c0092508e85d780200",
      "sha256": "b74efbc8940d220a5b03d9f43e77e43fb9de084cf003cef802abca6d5faef673"
    },
    {
      "source": "server",
      "va": "0x80a4fa6",
      "label": "47 failure count",
      "hex": "0fb68551dfffffc70424c009250889442404e813780200",
      "sha256": "0dfaeace664efff258be4726ba46cd1de0b7d8faccb4a8e81a65bcbc75727134"
    },
    {
      "source": "server",
      "va": "0x8083eed",
      "label": "property field8 maxLevel",
      "hex": "8b45d08d4dd8c744240808000000890c2489442404e8f968fdff88432b",
      "sha256": "b942f249068c678a461a8c8a85f0904554e92a61042a8222bd9cce6805a4d8be"
    },
    {
      "source": "client",
      "va": "0x482abd",
      "label": "client48 count flag0",
      "hex": "6a488d8c24b400000089b424a8160000e8eeeafcff8b44240c508d8c24b4000000e8ddeafcff568d8c24b4000000e8d0eafcff",
      "sha256": "e4bb3c5e0fafd9da5531135d7e6277b69e754afd50750651932f7eb2b0f14cdf"
    },
    {
      "source": "client",
      "va": "0x482af7",
      "label": "client48 skill and deltaSP",
      "hex": "33c98a4cf410518d8c24b4000000e8b6eafcff33d2668b54f4128d8c24b000000052e8c2eafcff463bf77cd4",
      "sha256": "e1e9fa884be1e014819b51c0ede2d7d4e6e934fd9cfc3fc4c5cfe6875b331ce8"
    },
    {
      "source": "client",
      "va": "0x482a20",
      "label": "cancel clears draft",
      "hex": "668b70fe668930668950fc668b3554698900668935526989000fb635566989004183c01c3bce7cd8",
      "sha256": "59714c8db8bff43e84bfc333833641248100d0805635d5a21111ad3336730ee4"
    },
    {
      "source": "client",
      "va": "0x48bf18",
      "label": "confirmation callback",
      "hex": "66a15269890083c408663b05546989000f840f5d0000803dd8198900010f84025d00006a0168c02948006832010000",
      "sha256": "49dc09160ef95deb37f244e54dfc837deed5b2370aa620df54a800dce363072a"
    },
    {
      "source": "client",
      "va": "0x402a81",
      "label": "client47 success count8B",
      "hex": "8bcfe838ec04000fb6c085c00f8ecf0000008944240c6a088d442414508bcfe8bbec0400",
      "sha256": "b5e900846b8673c5b029410e3a6ea494010e0e979749554c1adc9972ac8d5a20"
    },
    {
      "source": "client",
      "va": "0x402b30",
      "label": "client47 authoritative replacement",
      "hex": "668b442412888ead1a8900668986b81a8900668986b61a890066c786b41a89000000",
      "sha256": "f570f36038e274205b1a8471b0731c5d576b10217f859747498eb277c73e6a8e"
    }
  ],
  "table_sha256": {
    "s_SkillData.frm": "9f4bf2563f0bf8269510253dc9993031daaade0ff3ae376fbe3ebc32900c0835",
    "s_SkillData.MYD": "5d1e9b9d12dd39de495010fcc305ea26f8399567246d8c2ffd408a127dfac9fd",
    "s_SkillProperty.frm": "3cf2b4ec7c827d37cd1ec66daec5b8824086071c7418fdd8fc0e5136dcecdb60",
    "s_SkillProperty.MYD": "412ff925becf4b2eaf231577a8010a6d890b8f8efa10dc5dfc21d304918afea9"
  },
  "threshold_rows": [
    {
      "offset": 0,
      "hex": "ff01010708000300b80b000088130000",
      "values": [
        255,
        1,
        1,
        7,
        8,
        0,
        3,
        3000,
        5000
      ]
    },
    {
      "offset": 16,
      "hex": "ff01020c08000800b80b000094110000",
      "values": [
        255,
        1,
        2,
        12,
        8,
        0,
        8,
        3000,
        4500
      ]
    },
    {
      "offset": 32,
      "hex": "ff01031208001000ac0d000088130000",
      "values": [
        255,
        1,
        3,
        18,
        8,
        0,
        16,
        3500,
        5000
      ]
    },
    {
      "offset": 48,
      "hex": "ff01041908001800ac0d000094110000",
      "values": [
        255,
        1,
        4,
        25,
        8,
        0,
        24,
        3500,
        4500
      ]
    },
    {
      "offset": 64,
      "hex": "ff01052108002300a00f000088130000",
      "values": [
        255,
        1,
        5,
        33,
        8,
        0,
        35,
        4000,
        5000
      ]
    },
    {
      "offset": 80,
      "hex": "ff01062b08002e00a00f000094110000",
      "values": [
        255,
        1,
        6,
        43,
        8,
        0,
        46,
        4000,
        4500
      ]
    },
    {
      "offset": 96,
      "hex": "ff01073708003c009411000088130000",
      "values": [
        255,
        1,
        7,
        55,
        8,
        0,
        60,
        4500,
        5000
      ]
    },
    {
      "offset": 512,
      "hex": "ff060110080004000000000070170000",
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
    },
    {
      "offset": 912,
      "hex": "ff0b016e040414009411000070170000",
      "values": [
        255,
        11,
        1,
        110,
        4,
        4,
        20,
        4500,
        6000
      ]
    },
    {
      "offset": 928,
      "hex": "ff0c014608040f000000000070170000",
      "values": [
        255,
        12,
        1,
        70,
        8,
        4,
        15,
        0,
        6000
      ]
    },
    {
      "offset": 944,
      "hex": "ff0c026408042d000000000088130000",
      "values": [
        255,
        12,
        2,
        100,
        8,
        4,
        45,
        0,
        5000
      ]
    }
  ],
  "evidence_sha256": {
    "docs/evidence/t407-growth-entry-02/report.json": "1162a34c207421c6c23f9a5c10a62be1fd58eabd877ceacfadc4adf4ea70de84",
    "docs/evidence/t212-created-character-reentry-live-01/report.json": "1128cab2e0b281245d9ce28aeaa2c8e6af917437ae00bb2c0d8a8bc683c83203",
    "docs/evidence/t384-shop-sale-reentry-live-01/report.json": "472d6e6adacae1157a89f6f1d52941dfcce3da88c0d5f1466de654eb8b50ecae"
  },
  "gamemessage_sha256": "e27e2475cdca1528ced6627eada01fdd8e0ab2dffbba1e0f3d0a952a5114392f"
}
```
