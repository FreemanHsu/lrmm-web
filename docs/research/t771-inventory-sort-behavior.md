# T771 · E06背包整理有限原版行为确认

2026-12-09；分派基线 `93f1aed`。状态：**有限静态调查完成，待root验收；独立自动排序未证实**。只读本地原文件，未联网、实服、API、SQL、Chrome或控制进程；未改生产、缓存、配置、原目录或提交git。

结论：原版已明确支持的“整理”是玩家指定源/目标的拖放、交换、自动容纳合堆和数量拆合，复用T003/T102及现有E03/E04/H09即可。此次未发现可据以实施的独立“一键整理/排序”按钮、快捷键、独立协议或连续move队列。**这不是证明1707不存在自动排序**；不能把有限阴性搜索写成不支持，也不能自行选物品类别/编号排序，再批量发送83冒充原版。当前无需新增生产接口或重跑既有经济验证。

## 已复用证据与原操作

已读README、CURRENT、CONTRACTS背包段、FEATURES E01–E06，以及[原背包协议](inventory-operations.md)、[T102拆合](inventory-split-merge.md)与对应研究工具。T003的旧副本版本疑问已被文首后续指纹澄清，本轮不重复调查部署版本。

|原行为|入口与条件|消息、权威结果、取消/恢复|
|---|---|---|
|打开背包|原`h002.sct`：U或右下[道具]；右键查看详情|开面板不等于资产操作；没有自动排序快捷键说明|
|整堆移动/交换|UI总分发`48a520`；拖放`48b8df`开始；`48b9a1–d2`拒绝同槽及任一槽pending；目的槽由鼠标格与滚动页计算|`83 00 src:u8 dst:u8 count:u16LE`，原整堆路径`48bb9b`。网页当前有限普通范围已有实现/验收，不能据静态原版泛开全物品|
|同item自动容纳|`48ba34–bb69`读maxCnt和目标数，选择源量或剩余容量；这是**一次拖放的数量计算**|`48ba94/48baed`各一个83构造分支，没有由此证明自动遍历背包或自动压紧空槽|
|数量拆合|`48b9d8`键索引0x2a+拖放，源量>1，目标空/同item；数量窗模式0x1a；通常左Shift扫描码，Windows实测欠|`48defd`发83；`1f4/200→48dc46`发送前取消/关闭不发包。Esc/Enter精确绑定欠证，不声称自动排序可取消|

服务器`ZC_Request_Move_Pocket_Object@80dc560`与`XHERO::MoveMyPocketItem@80a6940`继续采用T102契约：source/destination 0..79、type0读取count；正常源85再目标85，没有独立事务ACK；目标空移动/拆分，不同item交换，同item按maxCnt分支合堆或交换。超容量可无变化仍双85；空源/特定内部状态可68，零量/越界/其他内部条件可静默。不根据两个包存在判成功，必须核精确前后像；68不倒填旧操作ACK。数量及完整属性只跟服务器，已发送取消不能撤销；中断不重发，以新epoch全量恢复。当前资产保护、共享意图锁和已验普通范围继续使用，不因名称“整理”改变。

## 本轮新增有限定位

1. **字面push83普查**：原反汇编共有10处`push 0x83`，全部用原PE机器字节`68 83 00 00 00`复核。五处后续调用`AddByte@4515c0`：`48b5b4`明确type1宠物；`48ba94/48baed`普通拖放自动容纳；`48bb9b`普通整堆；`48defd`数量窗确认。另五处`403bde/409509/470e01/47127f/4881c6`上下文为消息/控件查询等，不能仅因常数83归为协议发送。已定位物品四处分支均是既有一次源→目标动作，本轮没有找到批量调度器。
2. **脚本文本范围**：对`data/script/*.sct`共2118文件使用既有`crypt(raw,123,TABLE[500])`解码，全部GB18030成功；搜索“整理/排序/排列/Sort/sort/Arrange”，零命中。清单逐文件SHA在产物中；仅说明这些词在该范围未出现，不证明图片按钮/其它语言/隐藏入口不存在。
3. **实际UI资源范围**：`game.ace`中34个`ID_*INVENTORYINFO*`名称，文件偏移109486–132788。列有关闭、滚动、角色/装备格、ALLSLOT、GP、ITEM_SELECT、SPARE、TOP/BOTTOM；无具名SORT/ARRANGE控件。这里只核原字节字符串与相邻标识，未完整解析ACE记录/运行时注册可达性。
4. **排除误导文件名**：`item_Clear`资源名偏移473430，紧前控件名`ID_SUB_CREATEITEM_RESET`在473184；`QSortComplete/Progress/All`偏移181773/182479/183185，紧前分别为`ID_SUB_QUESTINFO_COMPLETE_BUTTON/PROGRESS_BUTTON/ALL_BUTTON`。故这些名称对应制造重置/任务分类的资源上下文，不能作为背包排序入口证据。没有把文件名直接映射为网络行为。
5. **服务端符号范围**：sort/arrange/tidy/align/order与item/pocket的组合命中仅`ItemOrderMatch(lua_State*)@8076640`及三个携`XSORTDATA`的掉落函数；未见直接命名背包整理handler。符号搜索不是分发表完整排除，未审`ItemOrderMatch`全控制流，更不能把名字Order误解为排序。

尚无证据决定排序键、稳定顺序、是否压紧空格、自动合堆规则、整包批量原子性、排序中取消、断线后续跑或独立拒绝码。本轮不能交付任何这些假设。

## 来源hash与复现

|来源|SHA-256|
|---|---|
|`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`|`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`|
|同目录`ZoneServer.asm`|`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`|
|原客户端`data/interface/game.ace`|`1c3a62ac22b85b35f9669b2d2fbc056fae26e48a881c4e872d217b417642b7ca`|
|原客户端`data/script/h002.sct`|`58a354a3945fa85f65d4f43583c8ec775468c4a1dc8f03c15615550165b1e8da`|
|本轮工具`tools/research_inventory_sort.py`|`842d495a02312df228ec8946f7c32fd99e9d03ea205ac3b05f3488811e5f5744`|
|产物`var/t771-research/static-evidence.json`|`b87ef3a0762fae6208672741fdc664b2020d748cc496cd8842a06ecdc84d7c12`|

```sh
python3 -B tools/research_inventory_sort.py > var/t771-research/static-evidence.json
python3 -B tools/research_inventory_split_merge.py
```

工具支持`--server-dir DIRECTORY`，其中应包含上述同SHA的`ZoneServer`与`ZoneServer.asm`。未指定时优先使用主库`var/research-sources/`中完整的这两个文件，再回落历史tmp目录。root可归档同SHA副本后运行：

```sh
python3 -B tools/research_inventory_sort.py --server-dir var/research-sources > var/t771-research/static-evidence.json
```

本代理未复制来源；最终工具显式使用`--server-dir /private/tmp/lrmm-growth.eTFN7n`复跑通过，产物SHA不变。归档路径进入JSON的sources.path，root使用持久目录重跑时产物hash会改变，应另记新hash，四个来源内容hash必须相同。

本轮两条均成功。新工具只读指定源，四个原映像/反汇编与game.ace固定hash不符即失败，打印10处上下文、全部SCT清单/命中、背包ID及候选资源归属；无账号配置/数据库/网络导入，无缓存写入。旧T102工具通过四SHA、十机器锚、UI/83分发表、三SCT及两未发送合成向量。静态检查不等同Windows交互或实服排序验收。

## 最小后续安排与停止点

- E06建议写为“有限静态调查；独立自动整理入口未证实，手动整理复用E03/E04/H09”，不要写已完成、不可用或已新增功能。无需单独添加泛称“整理”的新API，已有网页区域标题也不是原版证据。
- 若后续确需消除E06欠项，下一最小只读调查是从`game.ace`的背包34控件中，**仅**`SPARE1/2、TOP1..5、BOTTOM1..4`等不具业务名项映射到原控件ID和`48a520`事件表，结合背包打开后的Windows静态界面确认是否有额外菜单/按钮；若仍无具体候选即记录范围结束。不进行新一轮全量反汇编，不发猜测opcode。
- 只有找到明确的自动操作入口，才追它的单请求或逐槽调度、取消与确认机制。字面push普查未覆盖动态计算opcode、寄存器传参、所有快捷键和其它ACE布局，不应以这次普查给出绝对否定。
- 本任务到此停止待root验收；root继续新增可玩机制覆盖。生产无修改、无需实服操作。必要清理时保留本报告/工具和上述产物hash；产物可按命令重建，临时服务端源若消失须恢复同SHA副本，不能静默换版。
