# T1035 · NPC251 任务2完成后 choice1→隐藏 switch10 有限合同

2026-12-10；只读基线 `544116fa`，CURRENT 所记加载产品 `aa052276`。仅产出本文件，未修改产品、主库、缓存、分支或工作树；未网络、SQL、HTTP、登录、实服、服务或 Lua 执行。旧 T1030 工作树没有恢复。已完整读取 CURRENT、任务2现有效 CONTRACTS 条款、FEATURES F04-2/F04-3/F05、T626 任务记录及真实证据；无适用 AGENTS.md。任务3/NPC262只保留边界，不扩展研究或实现。

结论：可以增加一个**用户显式确认、仅一次发出 A6(choice1) 的“向神树询问后续”入口**，保留当前普通 open 的保护。收到精确匹配的单正文 A7 可确认本次对话回复被观察到，不能把它称为 switch10 数值写入确认，更不能称为持久化成功。恢复公开状态不能消除隐藏写的不确定性。重复 choice1 在相同分支前件仍成立时会继续累加 switch10，不是设置为1、不是一次性动作。

## 1. 精确入口、前件与原文字

来源是原镜像 `/Users/jun/Documents/lrmm/server-test/run/root-read.raw` 中 `root/mm2/server/zs1/script/任务quest_251.lua`，本次通过只读 RawExt 定向读取 2524 字节，SHA256 与 T598/T600/T211 记录一致：`7c7cd1dd6f89771a38ee334d6cd355dc7cbfff7ecf9d277f1e5e2ced5dcdbffc`。GB18030 正文正常解码；注释中的韩文混码不作为产品文案。

NPC251 是017神树，原静态放置125,87、原客户端 np030。实际操作须使用 fresh 当前地图权威可见 kind5 实体及其0..63索引；资源251不是网络NPC索引，原坐标也不是本次运行位置证据。

原函数 `NPC_QUEST_251(cnum,reqNumber)` 行5–20的 choice1 路径：

|隐藏条件（按执行顺序）|效果|
|---|---|
|61 < 1，1001 < 1|返回初始正文及choice2；不写10|
|61 < 1，1001 ≥ 1，9 < 1|返回任务2未交叶菜单；不写10|
|61 < 1，1001 ≥ 1，9 ≥ 1|行13调用 `AddSwitchCount(cnum,10,1)`；行14返回下列单正文|
|61 ≥ 1|返回后期菜单12/13；不进入本次10交接分支，本范围不开放其选择|

本分支不读取 switch10，不检查公开任务日志 state2，也不再次检查 switch8。网页可以将 fresh 完整公开任务2 state2作为有限入口资格，但这是产品范围门，不是隐藏61/1001/9的等价证明；不能从历史完成态或历史T626结果推出当前隐藏前态。

原行13–14：

```lua
AddSwitchCount(cnum,10,1) --Switch#10
return 1,0,"很遗憾，我没有能够完全恢复，到马吉利塔 (X:100,Y:100)找占卜师阿娜斯吧，她可以帮助我"
```

正文精确为：

> 很遗憾，我没有能够完全恢复，到马吉利塔 (X:100,Y:100)找占卜师阿娜斯吧，她可以帮助我

这是交接正文，不是之前 choice32 提交叶子的“非常感谢，给你一定的GP作为奖励……”正文。该分支没有 StartQuest、EndQuest、AddItemCount、AddMoney、MoveZone 调用；不会在这里领取任务3或给出可选的新菜单项。正文中另一个NPC的提示坐标不能作为当前实体、可达位置或服务开放证明。

## 2. 包形状、写序与重复效果

使用已有解密正文协议（不含封装、加密、序号）：

- 请求：`A6 npc:u16LE 01 00`，共5字节，npc为当次0..63实体索引。
- 预期回复：`A7 npc:u16LE 01 00 00 <上述正文GB18030字节> 00`，共89字节；count=1、唯一item id=0、无选项。关闭仅本地动作，不发送choice0。
- 合成索引3的请求 `a603000100`；预期回复为 `a70300010000badcd2c5bab6a3acced2c3bbd3d0c4dcb9bbcdeac8abbbd6b8b4a3acb5bdc2edbcaac0fbcbfe2028583a3130302c593a31303029d5d2d5bcb2b7caa6b0a2c4c8cbb9b0c9a3accbfdbfc9d2d4b0efd6faced200`。此向量由原文字静态构造，**未发送、不是实际包**；回复SHA256 `1cbc773cfde1e59448a32e16c4e339206f5bf738a4703c1f9db413a6ededb430`。

先前 choice32 的原源码顺序是 `AddSwitchCount(9,1)` → 扣357×1 → `EndQuest(2)` → 返回提交正文；其中 AddMoney3000 注释不执行。**choice32没有写10**。本次 choice1 在上述隐藏前件成立时，顺序是读取61→1001→9，调用 AddSwitchCount(10,1)，然后返回交接正文，服务器执行完 doQuest 才构造和排队 A7。

本次复核同SHA原服务端研究副本 `/private/tmp/lrmm-growth.eTFN7n/ZoneServer`，未执行二进制：

1. `AddSwitchCount(lua_State*)@08077680` 读取三个数值；有效非零角色索引及switch号时，`0807775e` 调用 `CQuest::addSwitchCount(unsigned short,unsigned short)@08072730`，把其返回bool压入Lua。脚本行13**不检查这个返回值**。
2. `CQuest::addSwitchCount`：目标switch缺项或当前count=0时，建立必要记录并在`080727e2`写入增量1；已有非零count走`0807287b: addw %dx,0x14(%eax)`。因此正常小计数每次加1，16位值不饱和；静态机器语义中65535+1回到0。不是SetSwitchCount、不是max(count,1)、没有once门。
3. 随后`080727f3`调用`AddReplaceList@080725e0`：登记switch号到替换列表、置已登记标志和维护队列计数；已登记时可避免重复入队，但**之前的count累加不会因此撤销**。这一函数没有网络确认、DB提交或保存屏障。新增记录time字段初始化0，已有记录在该加count路径不更新时间；不能把它解释为交接时间证明。
4. `XHERO::onQuest@080a0a80`在`080a0b63`调用doQuest，正返回后`080a0b8b`起构造A7，`080a0c6b`排队发送。A7携带文本/菜单，不携带AddSwitchCount返回值、switch号/新旧count或持久化结果。

所以“再次打开神树看看”不是只读核查；只要分支前件未变，重复打开就再次累加10。同一个HTTP请求去重必须避免第二次A6；用户后来主动再次交谈若产品允许，也是新的写意图，而不是安全重试或恢复验证。不要为了演示重复性而实服重演。

## 3. A7证据强度与恢复可观测性

精确绑定当前epoch/连接/entry、同一NPC身份、唯一pending、实际write后接收水位的上述A7，支持“本次神树交接正文已收到”。在已核静态程序中它位于AddSwitchCount调用之后，可以记录“回复符合已审交接分支”。但它仍不是独立的隐藏值读回：脚本不检查写函数返回，包无count、无保存结果、无事务ID；模板消息不能证明当前值恰为1，也不能确认持久化。

本分支没有 StartQuest/EndQuest，因此不能等待新42/2/2作为成功义务，更不能借一个旧42补证。没有物品扣除，不使用原领取/提交的42+A7+85多证成功模型来伪装隐藏写已确认。若出现非预期公开资产/任务变化，保留事实并按当前共享连续性规则停下，不猜原因、不补发。

恢复包43仅为 `43 count:u16 (quest:u16 state:u8)*count`。本次`XHERO::MakeQuestLogPacket@0809d2e0`确证读取公开任务日志容器（hero+0x1d8，即quest对象+0x28）逐项发3字节；隐藏switch容器是quest对象+0x64，并未在该包中发送。网页`gateway/quest_state.py`与`quest_session.py`也只投影公开任务state。完整新43/66/68、普通GET/SSE、硬刷新、重登后“任务2已完成”都不能观察switch10或补旧交接ACK；资产未变也不是隐藏写成功证据。重新A6(choice1)会写，不能充当隐藏读接口。

T626历史真实证据：`docs/evidence/t626-quest2-save-01.json`和root复核当时记录任务2 state2/end_count1、switch9 present/count1，switch10 **缺行**（不是数值0；count/time为null表示未观察到行）。报告明确 immediate_before_state_available=false、hidden_delta_verified=false、old_action_ack_inferred=false、atomic_multi_table_save_verified=false。本次不将这些旧值搬为当前前态，也没有查询现在的值。

若后续要求证明真实保存，只能另由root在明确授权、fresh身份和独占条件下设计有界只读存档观察；本任务未执行或授权查询。即便将来观察到某个count，也须区分当前已存字段与本次增量归属；没有即时前像就不能声称本次恰好增加1，独立SELECT也不证明原子保存或崩溃耐久。

## 4. 最小可操作入口与诚实结果模型（建议，非原界面事实）

当前 `quest_action_profile.menu_allowed` 明确阻止任务2完成后普通open，`standalone.py`在入口与实际write gate重复检查；`web/quest-action-ui.js`也提示后续神树阶段尚待接入。不能仅放宽menu_allowed，把完成态恢复或普通open变成自动写。

最小扩展建议是正常神树/任务2面板增加**“向神树询问后续”**，先本地预览说明“会更新隐藏任务进度；重复确认会再次更新，公开任务列表不能验证保存”，确认后一个独立handoff意图发送固定choice1；取消零发送。不要在preview前先打开神树，因为“打开”本身就是待确认的写。无需先获得一个不存在的handoff选项；初始choice1属于已审固定入口，而不是用户传任意selector。

执行范围只017当前可见资源251、fresh完整公开任务2完成状态、角色/epoch/entry/NPC代际、权威静止位置/现有距离与碰撞门、共享业务互斥。这些是网页范围和防误写策略，不宣称公开任务2能证明隐藏61/1001/9/10。请求仅有本地request_id和身份/前像，不接受客户端提供隐藏switch值。实际write前重新核身份、前像和独占意图；共享NPC A7通道只允许唯一pending。

按原边界无需新线上协议；可以新增有限本地API/意图类型，具体命名由root决定。既有任务2 accept/submit经济模型保持；不要为了复用其`confirmed`状态而虚构42/85或把状态完成等同隐藏交接完成。结果建议拆为：

|观测情况|可报告状态|仍未知|
|---|---|---|
|预览/取消/写前拒绝|未发送或已取消|未产生本次隐藏写|
|已进入write但尚无回复|pending / may_have_sent|隐藏写是否发生、当前count、持久化|
|收到当前绑定、结构/编码/正文均符合的单项A7|`reply_observed`，显示原正文；`branch=handoff`只表示与静态路径一致|`hidden_count=null`、`hidden_write_verified=false`、`persistence_verified=false`|
|同NPC但返回另一个合法菜单/正文|`unexpected_reply`/范围不符，仅展示并禁未审选项|不猜隐藏前件；不自动choice2、32、12/13|
|无回复、断线、发送异常、迟到/错代A7|unconfirmed / may_have_sent，保留历史|不宣称拒绝、未消费或未写；不自动重发|

只有通用成功HTTP、文本包含“阿娜斯”或任何A7都不够，必须冻结本次身份、水位、唯一pending并完整匹配正文/单项结构。即使匹配，也不把`reply_observed`命名为“隐藏存档已确认”。显示建议：“已收到神树的后续指引；隐藏进度的保存结果无法由公开任务列表核验。”

本地记录至少区分发送前与may_have_sent；相同request_id不可再发。若需要页面/网关重启后仍防误重放，应沿既有耐久操作记录保留角色隔离的may_have_sent/历史回复，而不是把本地记录当服务器已完成flag。刷新、切图、新epoch不能解除隐藏结果未知并触发补发；同NPC迟到A7隔离沿原对话机制。用户显式新的重复意图可作为以后单独产品决策，不能由“同步当前连接”悄悄生成。没有once规则是原事实；限制自动重复是网页适配。

交付边界到此为止：不接任务3/NPC262、不造出生或地图入口、不声称后续任务链已完成；当前普通open保护保留，接入和真实验收均由root另行实施。

## 5. 本次校验和可复核指纹

本次只读定向镜像提取与SHA比对通过；用系统objdump对同SHA ELF作有限窗口反汇编，没有生成额外文件，没有运行服务端。已有完整反汇编副本不存在，因此本次直接读ELF，不依赖失效临时asm路径。

服务端完整SHA256：`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`。窗口均VA半开范围：

|窗口|SHA256|
|---|---|
|AddSwitchCount wrapper [08077680,0807776f)|840fe5492a0a2d6a4f00eeacc9fdb74aaf8304a302e849a05d5d44453fee0681|
|CQuest::addSwitchCount [08072730,080728cd)|ca52fbdfb3f10438e7d26af5a62f1ea3ed377b80d0ec5954bb877f6cbe609fb2|
|CQuest::AddReplaceList [080725e0,08072728)|72f86cb5754ca009ab9b3b7dec2060ec0da652e1721311ae7f78f303ce449271|
|CQuest::getSwitchCount [08071ed0,08071f36)|0cbeb899d3b687548a36deaa6b0f2756c974027e1392c36d0a05cdadef3df010|
|XHERO::onQuest [080a0a80,080a0d5a)|b5827f0f5360921aa39f9040781d374713907985b6cf89c517c67b418e4c43f4|
|CQuest::doQuest [080721c0,0807230f)|92a675392352261eb960de6a4d362e051605b1399b2cfa2da026729ff6e23cab|
|XHERO::MakeQuestLogPacket [0809d2e0,0809d36c)|4a96faf529c997c1e274937957b4ca37c7e35c17ba65500154d7f24f815f4246|

本次读取文档指纹：CURRENT `da2eaf4e010ecbe00d90e64e1c8342c613aee6f0814b3865bfa453944923d1fc`；CONTRACTS `e27231d7f9fe26074692359c226315173eff2cbaaad0dd273a8894ba7bde2ba1`；FEATURES `ea4ee058f816f7f3b3d3e92b5bd5ca7a82556b1835c2db99c2e40151e99a6eef`。T626任务记录 `121643195d0559bed63696e5140c9d6dfa017c874c530eb6fba4271c3003ad63`；T626实际报告 `f7fbc246139de0324aeb01d4f5fd95e085505c604a29507d0f2eb8149680ae4c`；T626 root复核 `769db3bf426b67e2d2bdbfe7a593ab8c7c818ed20373f3435e67a3f1f8d1037e`。T211历史部署记录 `63a2f640bc45137ea03aad8e3e65f41c841eba3602f611426b42be847829f4a9` 内Lua251同SHA；它是历史部署证据，不代替下一次执行时的fresh源码/配置/实体核对。
