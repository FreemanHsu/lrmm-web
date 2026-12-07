# T348 — 8115 宠物复活卷轴最小使用合同

2026-12-07；主库基线368cca2；有限静态研究，已交付实施依据，真实消费待主agent安排。本任务只新增本文；无联网、游戏连接、console、SQL、秘密读取、原目录写入或物品消耗。复用T011/T107/T125/T336的物品刷新和A4生命周期，不重新启动已完成验证。

## 可直接实施的结论

8115针对**自己的一只口袋宠物**，不是出战槽，也不是全体复活。启用背包卷轴进入选宠模式，再点击口袋宠；正文固定4字节：

`c3 01 pocket_slot:u8 item_slot:u8`

目标口袋槽0..19，源物品槽0..79。当前源槽2对目标槽1的**未发送合成向量**是`c3010102`。不携带item ID、数量、宠物resource、NPC或事务ID，不发84/9F。0xC3虽然在服务端命名为Enchant，mode1承载宠物功能物品；网页首实现只能开放经证8115，不能变成通用强化API。

成功静态路径：目标occupied且variant==1 → variant=0、HP=maxHP、MP=maxMP → 排入`a4 pocket_slot` → 返回true → 源8115固定减1 → 排入`85 item_slot 01 record12`（还剩物品）或`85 item_slot 00`（清槽）。只有一次单宠调用，没有遍历所有宠物，没有扣金币。静态预期顺序为A4→85；尚无8115真实响应样本，不把预期当实服观测。

当前六只storage1/variant1、满HP的宠物**均符合此分支的宠物条件**；HP是否为0、等级16/35/38均不构成此分支判断。使用仍受当前地图/角色内部状态/源物品有效性约束，不能只凭历史六宠快照保证下一次请求一定成功。

原客户端文案“经验值有损”必须保留为原文事实，但**8115对应的subtype11完整分支没有经验写入、扣经验函数、等级重算或随机调用**，只有状态与HP/MP写入。不能臆造额外扣经验；也不宣称解决了死亡时此前已经发生的经验损失。相邻其他subtype分支另调OnHenchRessurection，不是8115分支。

## 固定资源与玩家入口

使用与T011同一1707资源，全文件SHA已重新核对：

| 输入 | SHA-256 |
|---|---|
| MixMaster.exe，1306624B | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| ZoneServer，2302642B | `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` |
| client-disassembly.txt，9761426B | `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` |
| ZoneServer.asm，11712355B | `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea` |
| item.sct | `57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323` |

精确路径复用`tools/research_inventory.py`的CLIENT/SERVER/CLIENT_ASM/SERVER_ASM及`tools/research_hp_item.py`的SCT/ROOT_IMAGE。静态表只用既有RawExt以rb读取root-read.raw中的s_item.frm/MYD与s_ItemEffectiveData.frm/MYD四白名单文件，各自全SHA严格匹配T011 TABLE_HASHES，未读任何账户/存档表。此为静态快照配置，不冒称本轮已查询现服加载内存或当前SQL配置。

- s_item.MYD偏移420591，50个长度前缀字段：idx8115，名称宠物复活卷轴，price0、barter_price0、type4、maxCnt999、require_level/type/value均0、equip_type5、duration/type均0、restrict_type262，旧ech列6/11/0。旧ech列本身不作有效效果来源。
- s_ItemEffectiveData.MYD偏移183189，唯一8115行：`8115 / 物品名字 / 6 / 11 / 0 / 暂无`。加载器按T011已证GetEchData读取新效果表；不是用旧ech列猜语义。
- item.sct按既有crypt解码：零基列7=999、8=1、9=4、13=5、22=功能道具、23=“能让死掉的宠物不去合成助手也能复活的卷轴。经验值有损，只有自己的宠物能复活。”、26=0。
- EXE `0048404b–004840e1`记录源槽到019ec168、item ID到019ec164；equip5走`004840a2`，置019ec161=4并调用宠物界面相关入口。这里只证明进入选宠状态，不凭静态代码猜必须双击还是右键。
- EXE `0048717d–00487241`计算宠物口袋格号（五列、格距0x25），要求<20且占用。`00487279–004872d8`检查选物模式、type4及equip3/5，写C3和01。`00487642–00487681`写目标口袋槽、源物品槽后Send；发送后清选择模式。没有数量选择或全宠循环。

## 服务端调用与失败边界

| 原函数/位置 | 8115有关的已证行为 |
|---|---|
| Handle_Client_Packet `080885b6–cb`；表`0812cdd8+4*(c3-3f)=0812cfe8` | C3表项`ec8a0808`指08088aec，后call080dd300 |
| HZC_Request_Enchant `080dd31a–34b`、`080dd3f0–41f` | 依次ExtractByte(mode,pocket,item)；mode1调用UseItemToCorePocket(pocket,item) |
| UseItemToCorePocket `080bd15b–18d` | 地图flags的0x08拒绝并走系统提示5；角色死亡标志+1aed7==1、+b8>2、+1d839!=0静默返回。后两字段不猜业务名 |
| 同函数 `080bd210–2e6` | pocket<=19/item<=79，目标occupied；源occupied且IsValid(false)，要求type4；restrict bit4若为1才额外要求variant1；8115该位0，后续subtype11仍严格检查variant1。require_type2才检查宠物种类；8115为0；equip5进入功能效果 |
| GAME_ITEM_DATA::IsValid `08064620–468c` | item ID<=19999，配置存在，非零堆叠物品数量1..maxCnt；8115是1..999 |
| UseItemToCorePocket `080bd389–429` | GetEchData(6)，本物品唯一subtype11/value0；以源槽、subtype、目标槽、value调用UseFuncItemToHench；至少一效果返回true才消费 |
| UseFuncItemToHench `080a9536–9540`，表`0812de54+4*(11-6)=0812de68` | 表项`3f970a08`指080a973f，绝非相邻080a97f6的OnHenchRessurection |
| subtype11 `080a973f–97f6` | pocket<=19、occupied且variant1；否则false不消费；成功写variant0与HP/MP=max、发送A4、返回true |
| UseItemToCorePocket `080bd549–565` | RemoveMyPocketItem(source,1,false)；T011已证该函数减量与85格式 |

subtype11写入位置：`hero + pocket*0x4ac + 0x123e = 0`；word1286←word128a、word1288←word128c。这与已有ReviveCore@0809c2c0/A4生命周期一致，适配现有`PetLifecycle.apply(a4...)`与`PetView.revived()`，不能直接修改缓存或原record_hex。完整分支无call ReviveCore，但行为及输出相同。

其他失败：空源、源已变化、非variant1目标、目标消失、状态不符通常没有通用ACK；不能按超时判“未消费”。F3提示无事务ID；部分A4或85到达不能替代双证。此分支没有NPC距离/税/余额检查，也没有等级需求比较；不复用9F的付费前置。外层统一会话/CheckClientInfo门禁继续有效。

补充count1→0的精确路径：`080a72bf`减1，`080a72c9`零分支；8115 duration_type0避开type2管理，`080a72e8`清occupied、`080a72fe`减背包已用格数，`080a7316`调用SendRefreshPocketItem(slot,false)。`0809fa24–fa62`明确组出**3字节`85 slot 00`**后入队，不是86、68或85/mode2；该路径不会另发全量68。目标不合格时UseFuncItemToHench返回false，外层`080bd418`跳过Remove，静默无A4/85；地图限制例外为F3提示5。无另一个通用失败码可供精确归因。

价值边界：已定位s_item行price=0/barter_price=0/rarity=0、restrict_type=262（0x106，置位1/2/8），当前使用路径没有收费操作。本文没有研究这些限制位在交易/出售/绑定系统中的命名，不能宣称“无绑定”“可交易”或“无价值”；零数据库价格不取消奖励卷轴的重要资产保护。

## 交给实现的最小确认与恢复合同

1. 新独立8115意图；固定item8115/普通字段duration、option、option_level、synergy、synergy_level均0，源count1..999；参数epoch/request_id/source_slot/expected_item/pocket_slot/expected_pet。完整当前宠物projection与generation/来源连续，variant1、stats_current；完整背包与宠物快照就绪。
2. 同一现有经济操作锁内重验当前epoch/ready/源物品/目标，禁止与召唤、交换、拾取、支付等并发；本研究任务没有实操权；root须按用户既有资产保护边界判断是否需要对这批奖励卷轴的具体消耗确认，不能把研究任务自身权限当成用户总授权结论。不得以读API或浏览器预览隐式发C3。
3. 发送前建立单pending，严格编码C3/01/目标/源，仅发送一次。请求ID与完整payload防重；刷新恢复公开收据，不自动重发。不要复用9F的BE扣款确认。
4. 同epoch发送后的目标A4必须从冻结前像经现有生命周期重演得到合法revived结果；同时源85（或明确权威全量）需恰少1且其它源字段不变。收齐两者才confirmed；generation不被误当永久ID，不要求HP增加。前端显示“已消耗1张，宠物复活状态已同步”。
5. 若目标发生其他变化、源数量异常、只有一半结果、发送不明或超时，conflict/unconfirmed并保留资产锁至同步/重入；不返还卷轴、不猜拒绝、不自动改variant。A4→85是静态顺序，公共确认机制应妥善处理重复/迟到事件及snapshot恢复。
6. 完成复活后由用户正常召唤入口另发原召唤请求，并以其权威结果确认，不在卷轴响应前自动召唤。复活与召唤是两个操作的连续可玩流程。

后续最小真实验收：root先重新确认当前源/目标/配置适用性和重要资产授权；正常UI一次卷轴使用，保留A4/85实际顺序与前后资产；普通召唤/收回及正常退出重登核持久化。已有奖励、交换、区域、报价验证不重跑。本文没有真实C3、真实8115拒绝/恢复/持久化或原Windows交互样本。

## 可复验机器码窗口（右端不含）

以下完整窗口SHA已从上述固定EXE/ELF重新读取；不是仅信任反汇编文字。运行仓库内代码即可复验，不联网、不写文件：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
import sys, hashlib
sys.path.insert(0, 'tools')
from research_inventory import CLIENT, SERVER, CLIENT_ASM, SERVER_ASM, HASHES, virtual_read
data = {}
for n, p in [('client', CLIENT), ('server', SERVER), ('client_asm', CLIENT_ASM), ('server_asm', SERVER_ASM)]:
    data[n] = p.read_bytes()
    assert hashlib.sha256(data[n]).hexdigest() == HASHES[n], n
rows = [
 ('client',0x48404b,0x4840e1,'ff8c0b841954ec02d07f93b52955a4d02e7a52285e4c2c95bdaa23df0f9fad82'),
 ('client',0x487279,0x4872d8,'7243b466cc3975ac751f27c7a667e2aceb233a68e94d281d78c951944d062617'),
 ('client',0x487642,0x487681,'4c784b8f985e955457117b13cbdb02a8de7b399b1dc02287198298c3fd9a2999'),
 ('server',0x812cfe8,0x812cfec,'37ca39b90099015c8d48924d5b84b905c52278107993d7dca4c440d9c2362aeb'),
 ('server',0x812de68,0x812de6c,'3535844d79c422a8b14bfd6b06721a0c991a654e6f0bebd3f4d7fc26fa7ea09a'),
 ('server',0x80dd31a,0x80dd34b,'f1432ded7d456e8fa69869971f7acf85eef3d60ebc34be8e09960821391e4d21'),
 ('server',0x80dd3f0,0x80dd41f,'16395f11380bbbb63c9354259985ffd5c7fea14245e0aaba958b9377164a1bcc'),
 ('server',0x80bd15b,0x80bd18d,'db7303228702e74da8ed43dc8980c25c7733cd8214e3e055250e1fbeab457a59'),
 ('server',0x80bd210,0x80bd2e6,'b17bd0b987716c2ce5ef105630cbf2eb305139af8e7fe0ceac00553f20fcc461'),
 ('server',0x80bd389,0x80bd429,'ec8449b219f11bdea87772c4e0aada283e40d4dcc693f5866b666cae4084c3af'),
 ('server',0x80bd549,0x80bd565,'9347f75efb5f0e5e007acd940ab1043a5df1a451618d7b5d1c82b146e1c9069b'),
 ('server',0x80a973f,0x80a97f6,'4ed8a2f01a0800af328fe2a2986a7f848d63afbcbd3ffeb3e079619ce19d1e2b'),
 ('server',0x80a72ac,0x80a7320,'280a6a46a1bdefc77858b00758a9726cca538cc8478f73efc7e23e64f9cce79b'),
 ('server',0x809fa24,0x809fa64,'9c01cd6c4d574e148c61d4dea258a487788e6595cbf099e234efceee0b84a18b'),
]
for n, lo, hi, sha in rows:
    assert hashlib.sha256(virtual_read(data[n],lo,hi-lo)).hexdigest() == sha, hex(lo)
print('PASS: 4 fixed sources / 14 exact windows; static only, no game action')
PY
```

有效效果表原行hex：`043831313508ceefc6b7c3fbd7d60136023131013004d4ddcede`；s_item行与上述字段可通过T011 RawExt、相同TABLE_HASHES在420591顺序解50个一字节长度前缀字段复验。无需新通用研究框架或生产修改。

root主审追加：已读完整合同并独立运行文内复验，4固定全源SHA/14机器码窗口通过。价格0/rarity0不被解释为资产无价值；研究与实现阶段均未实际消耗。
