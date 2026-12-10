# T1179 · 已有8115是否可作宠合成材料

**不能。8115不是本项目1707原合成辅助材料；不应给它新增合成能力或把背包六张当作下一合成材料的可执行前件。** 8115的原配置为type4、唯一效果(6,11,0)，客户端拖入合成材料与配套服务器CheckMixItem均明确要求type8。在物品效果、随机判断及材料消费之前即被拒。8114是type8、效果(9,3,110)，两者没有可互换规则。本结论来自完整原配置和双端控制流，不依赖物品中文名或测试数量。

本轮只读主库与`/Users/jun/Documents/lrmm`原源，全部产物仅本目录；没有修改旧t1166树、主库、产品、配置、缓存，没有网络/凭据/SQL/浏览器/服务/游戏操作。读取CURRENT、CONTRACTS有效头与FEATURES双队列/D07/D08/D10；T1155没有独立匹配的tasks文件，实际归档任务报告是`docs/evidence/t1155-synthesis-material-source/REVIEW.md`，已全文读取并引用。相应有效原合同T646全文及当前codec/model/session/UI已核。

## 完整配置与准确区别

|原字段|8115|8114对照|
|---|---:|---:|
|s_item.MYD 行起始偏移|420591|420462|
|type|4|8|
|maxCnt|999|0|
|equip_type|5|1|
|require_level/type/value|均0|均0|
|duration/duration_type、make_synergy两项|均0|均0|
|restrict_type|262|262|
|唯一有效效果(type,subtype,value)|(6,11,0)|(9,3,110)|
|s_ItemEffectiveData.MYD 行偏移|183189|183157|

`source-evidence.json`保存每个原50字段（名称+49数值）、行hex、唯一样本效果行hex、完整item.sct列。8115除idx/type/maxCnt/equip_type/ech_type0=6/ech_typenum0=11/restrict_type外，其他全部数值0；8114除idx/type/equip_type/ech_type0=9/ech_typenum0=3/ech_x0=110/restrict_type外全部数值0。效果语义来自新效果表唯一行，旧ech字段只作交叉核对，不据旧列猜运行规则。

client item.sct零基列7/9/13：8115=999/4/5，8114=0/8/1。8115说明的是对自己宠物的复活；8114说明的是合成增率。aux/count是否普通、当前持有几张，不会把type4变成type8。不存在“8115消耗一张后给合成保底/保护/增率”的原证。

## 原控制流（区间末端不含）

八段精确字节、各段SHA与汇编见`precise-windows.json`，父函数完整复用窗口见`source-evidence.json`。

- **客户端材料拖入** `004a0894..004a08ae`：从实际背包物品取配置，`004a08a1 cmp byte ptr [edx+0xd2e6db],8`，不等在`004a08a8`跳`004a09b2`返回；未到后续选材料位或发送查询。8115的type4直接拒。
- **服务端材料检验** `080cafb7..080caff0`：先要求材料槽<80、槽已占用，再取item配置；`080cafe3 cmp byte ptr [ecx+0x83ccfb1],8`，`080cafea jne 080cb14e`。`080cb14e..080cb15a`将返回值设为-1，结束CheckMixItem。8115不能靠手工填C1/A0绕过原UI门。
- **查询调用点** `080cc4a6..080cc4b4`：CheckMixItem返回-1时`add eax,1; je080cc55a`，不进入正常GetMixSuccessRate/修饰率路径。不能将未知/无有效C2伪造为8115支持。
- **执行调用点** `080cb624..080cb641`：CheckMixItem必须返回1才跳入后续，其他值直接返回false。8115因此不能进入后面的随机裁决或消耗；本研究不假造通用失败A3/退款语义。
- **材料效果入口** `080cb036..080cb081`只在上述门通过后取`GetEchData(9)`及材料jump table。8115实际只有(6,11,0)，不是该效果族。8114则到type9/subtype3分支`080cb0df..080cb0f7`，系数增加10；仍由实际C2作页面率值权威，不倒算精确随机概率。
- 随机裁决在较后`080cb81f..080cb83a`（GetRandom(10000)+1比较）；合法材料消费在`080cbd12..080cbe10`（每个非80材料槽RemoveMyPocketItem(slot,1,false)）。这些是合法type8分支的共享路径，不是8115执行证明。

8114与其他合法材料既有非原子界限仍保持：宠物成功/失败效果→金币BE→实际材料85→完整A3；Remove失败可能仅日志后继续A3，不能用A3补消费。8115在前件已失败，不应为了“验证消费”实际发A0。

## 现有网页行为与可否独立扩展

当前`gateway/pet_synthesis.py:synthesis_query_request(npc,main,sub)`固定C1尾80/80；`pet_synthesis_execution.py:synthesis_execute_request(npc,tax,main,sub)`固定A0尾80/80。真实查询session/API/UI没有材料选择或前像；PetSynthesisIntent与执行全资产守卫也没有材料85的合法变更。这个缺口确实存在，但**可扩的是已证type8辅助材料，不是8115**。

现8115正常玩法已在D10：`C3 01 petPocket itemPocket`、实际A4→85、只耗1张、无GP费用，沿`pet_revive_scroll.py`/session/UI；T348原证早已区分mode1功能道具与强化/合成，subtype11直接复活状态/HPMP，没有随机或经验写入。该已有机制不能重新包装成新增合成覆盖，本任务也不授权重演它。

因此本次不建议8115新profile、新API、新intent、UI候选或执行驱动；保持现所有材料位置无8115候选，未来type8扩展的有限反例应明确8115被拒且零C1/A0。不会把这个不支持结论标成整个合成不可用。

## 下一个最小公开接口与玩法验收条件

如继续D07/D08辅助材料，仍推荐T1155的**单一普通8114一件**，扩原合成family与共享锁，不另建机制。下一合同可固定query/execute一个`expected_material`字段：null沿旧[80,80]；非null只完整八字段普通8114/count1/aux0，线槽固定[M,80]。可信material profile由服务端提供/验证，不让客户端提交type/effect/成功概率。C2唯一pending需绑定双宠、完整材料前像、服务/epoch；选源变化必须让旧结果失效，不能借旧无材料查询执行。

执行模型新增实际85归属并保留BE→85→A3顺序及全库存守卫；成功和随机失败都必须实际消费原材料，缺85/错槽/错量/部分结果/跨entry不能confirmed，恢复只展示权威现状不补ACK。正常页面可不选材料、可预览取消零POST；一次真实查询→明确GP及材料/失败风险→一次A0→实际宠物/BE/85/A3→恢复与正常退出，任一随机结果即结束，不追成功。

**尚无可马上执行的8114前件**：本轮不证明当前角色持有8114，也不证明当前部署行与原行相同。最小配置核对仅8114完整49数值及其全部效果行/计数（必须唯一9/3/110）；取得必须有fresh合法完整背包或先前已证正常取得入口，不能将8115替代。T1155原sale中8114无行、正常取得未闭合，本轮未扩大调查。合法双宠/原配方/异性/存活/技巧/税100/无主人和宠物装备也须fresh核；当前slot0有主人装备，现查询门本身禁止装备，此处不授权为合成自动脱装、召唤、消耗或换角色。没有这些前件就保留依赖，不用配置检查或离线测试代替玩法。

8115当前部署本轮未查询；原机制排除已足以停止8115新合成实现。若未来声称服务改版，应先取得明确当前item/type及完整effects与加载来源的受控证据，而非改网页白名单迎合未知部署。当前已有6张为root任务提供的历史库存信息，不是本次fresh操作依据。

## 来源与验证边界

- `/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe` SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`；原asm SHA `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`。
- `/Users/jun/Repos/lrmm-web/var/research-sources/ZoneServer`（现原源副本）SHA `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`；配套asm SHA `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`。旧research_inventory工具的临时路径未沿用。
- 静态镜像 `/Users/jun/Documents/lrmm/server-test/run/root-read.raw`仅rb读白名单`/var/lib/mysql/S_Data/s_item.frm/MYD`、`s_ItemEffectiveData.frm/MYD`；每个逻辑文件全SHA核同T011，记录在finite-checks.json。没有计算/声称整镜像SHA，也没有读取账户/存档/凭据表。item.sct完整SHA `57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323`。
- `research.py`在原T1155脚本基础仅替换对照ID为8114/8115，核四原源SHA、既有14窗原字节、两张jump table、四静态表SHA、两完整配置与client行，首轮成功；`finite_check.py`再核完整49字段、唯一效果、双端type门、现默认80/80 codec，八小窗口。无全域数学、无原二进制执行、无产品测试套件或实服包注入。
- 本轮只读定位出现缺少独立T1155 task及旧`pet_synthesis_intent.py`名字的rg失败，已改读实际归档报告与`pet_synthesis_execution.py`，不属于产品/实服失败；保存于定位说明。结论的核心是原type门与配置，不是“5项检查通过所以可用”。

完成停止，供root择下一实际可得机制；不实施8115合成。
