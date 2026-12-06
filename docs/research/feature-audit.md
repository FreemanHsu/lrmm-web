# T001 · 原版入口与协议覆盖首轮调查

> 主agent后续核验（2026-12-06）：当前两个ZoneServer运行映像SHA与该参考副本完全一致，见[evidence/current-server-fingerprint.json](../evidence/current-server-fingerprint.json)。此前NPC“字段宽度差异”是关联到错误处理函数：0xA6分发表跳到HZC_Request_NPC_Quest@0x080dcc70，连续读两个u16，符合1707；读两个u8的Npc_Contact是0x9B。见[npc-dispatch-evidence.txt](npc-dispatch-evidence.txt)。下文保留首轮调查过程，不能继续把此线索当版本不一致证据。


状态：待验收。调查日期：2026-12-06。代码基线：`143063a1a999fe590d74010ddf374dbb3346bd84`。

本轮仅静态读取仓库、原资源、已有反汇编与历史证据；没有登录、发包、移动、查询数据库、操作现有网关或生成缓存。此文的候选 ID 是研究索引，由主 agent 决定如何纳入 FEATURES，不是已交付功能清单。

## 首轮结论与证据分级

1. 已有底座足以承接通用 NPC 对话：客户端请求/响应已有明确静态依据及历史实服验证，当前网页却只允许 057 的资源 283、选项 1/2。可先实现只读对话展示和受验证选项的分派，不能把任意对话选择视作无资产影响。
2. 登录已有服务器与角色列表解析，但网关自动选第一个 enabled 服务器及配置名称角色；缺少正式选服/选角、创建/删除角色和细分拒绝原因。
3. 原帮助资源直接证明角色、背包、技能、宠物、社交、任务、地图、设置、聊天及 20 格快捷栏入口；不能把资源文字直接当作运行时按键处理已确认。
4. 任务、好友/组队、公会、交易、仓库、制造、宠物合成在带符号 ZoneServer 中有可定位入口；本轮没有足够的 1707 请求/响应字节依据，不生成或猜测这些 opcode。
5. **现有旧 ZoneServer 与 1707 客户端存在至少一处字段宽度差异线索。** 该二进制只可作为语义定位参考，需逐协议交叉确认；详见下文。

分级：`历史已验证` 是已有报告而非本轮重测；`静态确认` 是实际读到资源、代码或函数实现；`候选` 仅证明有入口/语义；`未知` 没有足够证据。所有原资源中的功能在当前测试服是否启用，除历史实测范围外均未知。

## 来源索引

- `C`：`/Users/jun/Documents/lrmm/client-test/猎人mm客户端`；`S/name` 指 `C/data/script/name.sct`。SCT 行号是以现有 `gateway.protocol.crypt(raw,123,TABLE[500])` 解密、GB18030 解码后的行号，不是密文文本行号。算法与 `tools/build_gameplay_assets.py:14` 相同，读取不执行构建。
- `D`：`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`，原 `MixMaster.exe` 的已有反汇编。这里只追读相关地址。
- `Z`：`/tmp/lrmm-growth.eTFN7n/ZoneServer.asm`，对应同目录 `ZoneServer`。本轮未核对它与现运行服务的版本/哈希一致性；临时目录不是长期稳定来源。
- `T`：`docs/research/transition-evidence.txt`，NPC 与切图原客户端摘录。
- `B`：`docs/research/combat-packets-evidence.txt`，战斗/物品已有摘录。
- `V`：`docs/VALIDATION.md`、`docs/PROGRESS.md`，历史实服验证及明确未覆盖范围。

## A–I 候选缺口矩阵

“请求/响应”中的未知包含 opcode、字段宽度、条件、拒绝/失败响应和更新顺序，除有明确写出的部分外均不得用于发包。入口资产名只证明文件存在，不证明当前界面挂载或测试服启用。

| ID / 范围 | 入口与定位证据 | 请求 / 响应证据 | 网页状态、未知与最小下一步 |
|---|---|---|---|
| A01 选服/选角 | `gateway/entry.py:19,27`；`gateway/client.py:63–84`；`C/data/interface/ServerSelect.ace, selectchr.ace` | 登录阶段 `0x16`列表、`0x1b`选服→`0x1c`；管理阶段 `0x02`列表、`0x06`选角→`0x06`。不同连接 opcode 空间不能混用 | 历史登录已验证；UI 缺失。当前自动选第一个 enabled 服、配置角色名。先将已解析列表作为受控选择状态展示，认证字段继续仅驻留网关 |
| A02 创建/删除/角色管理 | `S/hero` 行1–4四个角色说明；`C/data/interface/newchr.ace, characterselect.an` | 创建/删除请求响应未知，未定位管理服对应函数 | 候选。先查客户端 newchr/selectchr 资源引用与发送函数；不能借用 ZoneServer 管理角色 |
| A03 拒绝/退出 | `S/LoginMessage` 行1–8、15–20；`GameClient.connect` 的 LoginRejected 分支；`Standalone.logout` | 已有成功路径和粗粒度错误；完整拒绝码映射未知 | 退出有历史验证。可先补已有异常的明确UI提示；不能按文案序号推断错误码 |
| B01 全地图与生命周期 | `C/data/map` 当前有228个 `*.xmp`；`gateway/entry.py:36,56,80`；`V` 三图；`docs/research/xmp-evidence.txt` | 已支持 `66/67/6a/6b/6c/6d/6e/78` 的部分结构，其他实体细分仍不全 | 部分实现。228是本地资源数，不是服务端开放地图数；地图尾部、动态占位、全部入离视野规则未验证。优先挑与三图格式不同的室内图离线验证 |
| B02 装备/坐骑/动作/特效/声音 | `docs/research/ina-evidence.txt`；`C/data/effect,bgm,sound` 文件存在；`V` 明示演示造型和默认攻击时长 | 外观字段/装备绑定由 T002 研究；声音与特效触发尚未定位 | 部分实现/未知。三宠与少量怪物资源已有，不代表全世界；完整攻击速率、特效、声音同步与装备坐骑由后续专项覆盖 |
| C01 属性/成长/技能 | `S/skillinfo` 行1–31技能定义；`S/h003` 技能窗；`Z 0x080e0270 HZC_Request_STS_Up`、`0x080dfee0 HZC_Request_Use_Skill` | `bc/bd`属性已部分解析；技能和加点请求响应未知 | 属性展示/普攻部分实现；技能、加点未接。先从原EXE技能按钮/快捷栏发送函数与客户端接收分派建立字段表 |
| C02 死亡/复活/休息/多人规则 | `S/help` 行21、42–43；`C/data/interface/gotovillage.an, pk.an, nonpk.an, pvp.an`；`Z 0x080df3f0 HZC_Request_Dead_Return`、`0x080df410 HZC_Request_Hero_Sit` | 怪物死亡 `0x6e`有历史证据；玩家复活/坐下/PvP协议未知 | 普攻仅 kind4 怪物。不得把怪物状态流程等同于玩家复活，也不能从图标存在推断PvP规则启用 |
| D01 核心/出战/收回/存储 | `S/help` 行35–36、45、51；`S/h004`；`Z 0x080e0170 HZC_Request_Make_Hench`、`0x080e0200 HZC_Request_Make_Core`、`0x080e0100 HZC_Request_Put_Core` | 已有入图宠物与三宠普攻；`0x70`的kind1核心已辨识；核心拾取/转换/储存响应未知 | 当前核心拾取明确拒绝，见 `standalone.py:242`；先拆分核心、背包物品、宠物记录状态，不复用物品新增槽逻辑 |
| D02 宠物成长/技能/复活/合成 | `S/MixSkillBase` 行1–10；`S/N0001` 行1–3恢复宠物；`Z 0x080df7f0 HZC_Request_Mix_Core`、`0x080df950 HZC_Request_Npc_Revive_Core`、`0x080e1bc0 HZC_Request_Npc_Mix_Core` | 请求响应、成功/失败、材料消耗及新核心记录未知 | 候选。先定位客户端合成窗发送/结果分派；资源配方不能代替服务器规则，更不能据之本地决定成功 |
| E01 背包移动/拆合/使用/穿脱 | `S/h002,h017`；`Z 0x080e0410 Use_Pocket_Item`、`0x080e0380 Equip_Item`、`0x080e0310 EquipOff_Item` | 已有 `68/85`全量/槽更新及 `81/87`普通拾取；操作协议由T003调查 | 背包/装备只读。移动、拆合没有在本轮确认独立处理入口，不因UI需求假设已有opcode |
| E02 NPC买卖/仓库/交易 | `S/057` 行8–11；`S/h020`右键交换；`Z 0x080dfc80 Buy_Item`、`0x080dfbf0 Sell_Item`、`0x080ddd90 StoreHouse`、`0x080df600 Trade`、`0x080df490 Trade_OK`、`0x080df460 Trade_Conclute`、`0x080df430 Trade_Cancel` | 1707布局与响应未知 | 候选。交易至少存在请求/接受/添加对象/确认/成交/取消的独立语义；状态机未还原前不可简单设计成一次POST成功 |
| E03 制造/强化/摆摊等经济入口 | `S/057` 行1道具制造者；`C/data/interface/createitem.an, saleshop.an`；`Z 0x080e23b0 HZC_CreateItemSystem`、`0x080dd300 HZC_Request_Enchant`、`0x080dda70 HZC_Request_Sale` | 未知；不把 Sale 符号单独当作摆摊协议确认 | 候选。先将客户端具体按钮与符号关联；拍卖/商城图像另存在但未证明可用，不列已启用功能 |
| F01 通用NPC对话/分支 | `T 0x4609b0`发送、`0x40fed0`接收；`S/N0283`资源283瞬移能手；`gateway/entry.py:86`；`standalone.py:254–266` | `a6 + npc:u16le + choice:u16le`；`a7 + npc:u16le + count:u8`，逐项`id:u16le + 协议字符串`，首项为正文其余选项 | 057特例历史已验证。可实现通用展示，但必须确认NPC当前可见、距离、epoch和选项属于当前对话；未知选项可能触发消费/传送/奖励 |
| F02 任务/活动/副本 | `S/QuestLog` 行1–14世界任务、15起其他任务标题；`S/h006`区分世界/一般任务；`Z 0x080dcc70 HZC_Request_NPC_Quest`、`0x080dc940 HZC_Request_Quest_Item`、`0x08071ea0 CQuest::SetQuestSchedule`、`0x080e35c0 HZC_Advertisement_Event` | 请求响应、任务状态/奖励字段、日程与实例生命周期未知 | 候选。QuestLog标题不是服务器任务清单；先找客户端任务日志接收/显示逻辑，再映射已知服务端符号。没有证据认定副本或活动在当前服启用 |
| G01 其他玩家及宠物 | `gateway/entry.py:56`对kind0–3读取名字；`Z 0x080cf540 MakeNewHeroPacket`、`0x080cf830 MakeMovingHeroPacket`、`0x080cfb40 MakeNormalHeroPacket`及`0x080ceef0 MakeNewHenchPacket` | 已有实体部分结构；其他玩家装备、状态、附属宠物归属和外观更新未知 | 不把能够显示名字等同于完整多人同步；需离线样本和第二角色受调度实测，当前不得自行开会话 |
| G02 普通/密语/公会/队伍聊天 | `S/help` 行25–29；`S/h010`；`Z 0x080e0870 HZC_DefaultChat`、`0x080de260 HZC_Whisper_Chat`、`0x080e0630 HZC_SpeakerChat` | 密语参考函数先两次ExtractString，非1707已确认布局；各频道opcode/编码长度/响应未知 | 未实现。先做客户端发送与接收成对追踪；文案中的好友聊天不能自行等同队伍频道 |
| G03 好友/组队/公会/玩家交易 | `S/h005,h021`；`C/data/interface/rightclick_popup_button_{friendadd,partyin,guildin,trade}_down.an`；`Z 0x080e18e0 HZC_Request_Messenger`、`0x080dea50 HZC_PartySystem`、`0x080e3330 HZC_GuildSystem` | 各子命令、成员快照/增量、邀请/拒绝/离队响应未知；交易见E02 | 候选。原帮助把好友与组队放在同一入口；必须按实际状态和处理函数分开建模 |
| H01 界面/快捷键/快捷栏 | `S/help` 行3–13；`S/h001–h010`；`S/h008` 行6–12；`web/world-player.js:187–190`仅现有画布交互 | 帮助文字：Y角色/U背包/I技能/T宠物/O社区/Q任务/M地图/ESC系统/ENTER聊天，F1–F10，Tab切页共20格；实际按键分派与快捷栏保存未知 | 网页缺少这些正式系统入口。先复刻可用只读面板与焦点规则；有能力的动作才可绑定快捷栏。需追EXE按键处理，文案可能陈旧 |
| H02 小地图/选择/拖放/设置 | `S/h007,h012,h014,h017,h018`；`C/data/interface/minimap.an, worldmap.an, system_window_main.an` | 快捷栏技能/药水拖放为原帮助确认；网络保存/本地设置格式未知 | 当前有点击移动、拖画布、跟随镜头；无完整小地图/多选/道具拖放。不要把画布拖动等同原版拖放系统 |
| I01 恢复/旧请求隔离 | `standalone.py:74,220`；`web/live-connection.js:10,39,63`；`V`恢复证据 | epoch、generation、全量重建已有；失败/资产不确定状态需新功能继续遵循CONTRACTS | 部分历史已验证。未知：所有经济操作确认前后断线、交接中途故障、服务端重启/长离线 |
| I02 多标签/多会话/长时/构建更新 | `gateway/standalone.py`单一服务世界；`README`本机单测试账号；`web/live-connection.js`各页面自行连接SSE；构建脚本与缓存清单 | 未见已验收的标签操作权/多会话隔离方案；资源版本跨更新行为未知 | 未验证。先离线设计标签操作权与状态只读投影，避免多个页共享epoch时并发操纵；资源内存、长时、浏览器兼容需单独验收，不从短时测试外推 |

## 必须保留的兼容性疑点

`Z:160201` 的 `HZC_Request_Npc_Contact@0x080dfd10` 在 `0x080dfd29`、`0x080dfd33` 连续调用 `XPACKET::ExtractByte@0x080cc7f0`。已追读该函数：`0x080cc800` 只把游标加1，`0x080cc803` 读取单字节；不是“名字叫Byte但实际读Word”。

而 `T` 的 1707 `0x4609b0` 发 `0xa6` 后两次调用 `0x4515e0`。`D:120443` 该函数明确写 word 并增加2；现网实现 `struct.pack('<BHH',0xa6,npc_id,choice)` 与历史对话实测一致。

**事实：两个静态处理片段字段宽度不同。未知：** Z是否属于不同版本、对应不同消息，或现服有额外适配/补丁；本轮没有追完整分派或核对运行二进制。因此不声称现服有故障，也不据此改现有已验证请求。后续每个新协议均要先看1707 EXE发送/接收，再把Z用于语义对照，必要时由主agent核对实际服务端指纹。

## 可实施的下一步及通过标准

1. **优先离线补 NPC 通用展示。** 复用`npc_dialog`及当前a6/a7，不先开放所有选项。补离线样本：多选项、空列表、超长/截断字符串、切图后迟到对话、旧NPC选项。通过标准是展示完全由服务器项驱动、旧epoch和不属于当前对话的选择拒绝。非283 NPC首次选择仍须先确认其语义与可能资产影响。
2. **优先完成T003最小背包操作或T002造型映射。** 本报告不重复其字段还原；主agent按已有精确1707证据选择首个实现。通过标准沿用服务器确认/重新同步与真实存档核对，不由请求返回的sent推断成功。
3. **独立小任务：登录选择界面。** 先将已解析列表透出为不含认证信息的投影，再定义当前选择到角色进入之间的状态；创建/删除留到协议确认。通过标准含无可用服、角色不存在、过期选项和明确失败反馈。
4. **下一轮静态协议调查按一族闭环。** 从聊天或任务日志二选一，定位1707发送函数、接收分派、字符串边界/子命令、快照与增量；不要仅凭Z地址一次铺开所有社交API。首轮即可从本表给出的资源/函数定位继续。
5. **可靠性专项单列验收。** 多标签同epoch竞争、浏览器资源代换、长时内存及交接中断有明确测试清单后，由主agent调度；本次完全未操作实服。

## 离线复验步骤与结果

实际执行了 `git rev-parse HEAD`、限定文件的`rg`/`sed`、`python3 -B`内存解密与SHA-256计算。没有运行构建器、浏览器、联网测试或原客户端；不读取配置凭据。`tools/sct.py`路径初查不存在，随后直接采用仓库现存`gateway/protocol.py`的解密函数，未新增脚本。

可在仓库根目录执行以下只读命令重现本文资源证据（不会生成pycache）：

```sh
python3 -B - <<'PY'
from pathlib import Path
import hashlib, sys
sys.path.insert(0, 'gateway')
from protocol import crypt, TABLE
root = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script')
for name in ['LoginMessage','hero','help','h001','h002','h003','h004','h005','h006','h007','h008','h009','h010','h012','h014','h017','h018','h020','h021','QuestLog','skillinfo','MixSkillBase','057','N0283','N0001']:
    raw = (root / (name + '.sct')).read_bytes()
    print(name, hashlib.sha256(raw).hexdigest())
    for line, value in enumerate(crypt(raw,123,TABLE[500]).decode('gb18030', errors='replace').splitlines(), 1):
        print(line, value)
PY
rg -n '^0[0-9a-f]+ <HZC_' /tmp/lrmm-growth.eTFN7n/ZoneServer.asm
sed -n '137340,137355p' /tmp/lrmm-growth.eTFN7n/ZoneServer.asm
sed -n '160201,160247p' /tmp/lrmm-growth.eTFN7n/ZoneServer.asm
sed -n '120443,120448p' /Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt
```

结果：覆盖A–I入口/缺口索引；取得原帮助及脚本定位、服务端候选函数地址、现有网关实现边界及一处字段宽度不一致证据。没有取得新的真实服可用性证据；不宣称穷尽所有入口。`operation.sct`实际是GM命令文案，不能当作普通快捷键清单，本轮仅排除该误用。

## 原文件 SHA-256

以下指纹由本轮实际读取计算。原二进制与脚本只读；界面文件名仅作为存在性辅助，未做格式/内容验收。表中脚本统一位于`C/data/script/`。

| 来源 | SHA-256 |
|---|---|
| C/MixMaster.exe | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| Z binary | `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` |
| Z asm | `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea` |
| D | `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` |
| T | `3b1878b885450083b218d1347a99e1a9d7252e1d6d54a3958e984c280848fa29` |
| B | `9976819700cb77421899844c2ba7c9d2088f08dee162dfcb158d6ac22a83ab17` |
| LoginMessage.sct | `aaa516fe09823a2586729db1864eeb3a73a52b2f671112767bdbc35c8b2ecd67` |
| hero.sct | `9767c65690705261254d2eda9e18977bcebf63a33b5912b7c0b9157b1f4344c7` |
| help.sct | `143e186503247dfa57fcca79e983960e3db9208f8f915c929958ff5fa29c578b` |
| h001.sct | `4c7a988defb6502e096d14ec6f78b4801b5c08eee581ae6e15e14a3cce9df6cb` |
| h002.sct | `58a354a3945fa85f65d4f43583c8ec775468c4a1dc8f03c15615550165b1e8da` |
| h003.sct | `b66ba7adeeb49adfbabf45e2f2d8923679775d23ca5b2f4ccf80c06c0a8f3e0e` |
| h004.sct | `f4cadcec3e04c2d032c2b576aab969d61ecb3d3529836280bb2772e5b98c971e` |
| h005.sct | `d17a58a6d635159087389880953157dcdf898dee331cbf9bbc9e6ce83b773693` |
| h006.sct | `a34974e80498f0d3117e89476da1465d71b76aa22c208aa3f266f26030f94d56` |
| h007.sct | `62e059cb9ccbbf26ce30c7cccdaee454f2655abd2b8b7d8b5177da1317dea59e` |
| h008.sct | `151048e3da241bba803e20bee3d605fe60038aaba6ddeb1bb1ffce1151e0908e` |
| h009.sct | `558c72c69d6a6da1848148beac9ea05547f89bed202e65442e808a0567f65c57` |
| h010.sct | `52651abf73c864e1048134f884308f7031161a30759353bd0fec21f0885fe815` |
| h012.sct | `02c62ff88a363fecee8a0d35eb5423fc7189e719a070afd93d5491b5e8e35e81` |
| h014.sct | `8455969a3837bc128363d031dd953956b7fe7e492ced63877540ac39788c6b4f` |
| h017.sct | `a620fbd2e070de430094312094c9ceb60747622f30ba16a7184553b8a35e7258` |
| h018.sct | `079fde7a2e9da977d8c37846276808ea2a42f0d34fb54bded127049a45f9441f` |
| h020.sct | `d86575877f505bc153f2e12ce2ffc249e7dc59c117752e4acf003312150171f4` |
| h021.sct | `177be36287b4ab286d920007cdbd13418a06b058a5b04859c9ce0e3f4c53e7e6` |
| QuestLog.sct | `bd5724f179ea7d1247cde5424641b9a05ea41b219bed14d2f34833fab9378b53` |
| skillinfo.sct | `ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899` |
| MixSkillBase.sct | `d7cdbed1de37a843ead2a2e5e07a512d79545bf98e2b09a26e51e9f964f047c4` |
| 057.sct | `bb389dc84e0ff62a9c3778ba5fc084c9fe0878fde8f2e8558c57f072125ba88c` |
| N0283.sct | `918a252dd3c3f14bf3b1d7ebefa4000bd1f190dc70ae208fef01ecc91c4cf93e` |
| N0001.sct | `e979ecf7afff7e235a079b3a34fdbea77b4fac3818a16e9fe180382f4ea6b1c1` |
| operation.sct | `c58c3342c62c272db3d49f5f2b919d4fee44470bb1678336e57d8cab01351188` |
