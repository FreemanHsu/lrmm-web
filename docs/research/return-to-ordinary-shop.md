# T085 · 112 返回 057 普通商店的路线证据

2026-12-07，任务基线 `b88bcf0`。本子任务只读取本地资源、历史证据和离线原服务端镜像；没有联网、SQL、登录、真实移动、运行 Lua、生成缓存或修改公共代码。交付本报告、`tools/research_return_shop_route.py` 和任务单，待主验。

## 结论

**现有证据不支持“112 免费返回057”的完整路线。** 原镜像的全部140条有向普通出口中，从112可达集合恰为 `{111,112,113,114}`，没有057；主随后提供的T088现服六条出口完全一致。已审核免费瞬移脚本quest46也没有从这组地图返回057的分支。不能把已实测057→111倒过来使用，也不能把111北出口猜成057。这排除普通出口直达链，不排除尚未审核的任务/特殊服务组合。

存在明确的**原版500 GP候选路线**：112普通出口→111，接近莫纳斯resource281/(133,89)，打开choice1后选择服务器返回的choice5→057/layer253→步行接近普通道具商人resource90/(100,104)。原脚本要求背包持有物品170和金币≥500，成功分支扣500 GP，但没有减少物品170。它不是免费路线，当前 `npc_policy.py` 只允许281打开，不允许choice5；本任务不放行、不执行该分支。主可依据独立授权、现服部署核验及操作确认契约另行实施。

## 普通出口与落点

表中触发格来自原XMP逐格metadata，落点来自同文件尾部layer矩形。矩形范围含端点；某些触发包围框包含阻挡格，必须使用真实可走格。落点不是固定单格，不能把触发框当作目的落点。

| 有向出口 | 起图触发属性及范围 | 目标layer/可能落点 | 镜像s_gate.MYD偏移 | 实证与资源 |
|---|---|---|---:|---|
| 112→111 | attr101，x20..24/y174..182，45/45格可走 | 111 layer152，x199..207/y114..129 | 900 | 已有实服往返；两图已构建 |
| 111→112 | attr152，x208..214/y118..132，103/105格可走 | 112 layer101，x25..29/y174..182 | 882 | 已有实服往返；两图已构建 |
| 111→113 | attr151，x159..173/y21..25，75/75格可走 | 113 layer151，x117..129/y224..229 | 891 | 本轮静态，113未构建 |
| 113→111 | attr151，x117..130/y230..234，65/70格可走 | 111 layer151，x160..173/y26..30 | 909 | 本轮静态，113未构建 |
| 113→114 | attr152，x226..229/y57..65，30/36格可走 | 114 layer101，x29..33/y196..204 | 918 | 本轮静态，两图未构建 |
| 114→113 | attr101，x25..28/y198..206，35/35格可走 | 113 layer152，x216..225/y58..65 | 927 | 本轮静态，两图未构建 |

111还有attr101的8格（包围框x182..185/y22..24），全部flag bit0阻挡；原出口表没有111/101条目。057原普通出口为057/101→003/103和057/102→160/101，亦没有到111的普通出口；057→111来自NPC283。

112/(78,89)至112出口仍需按当次权威位置、通行格和可见阻挡规划0x72移动；本研究没有把直线或静态包围框当作当前全程可达证明。已有 `docs/evidence/gameplay-crosszone-validation.json` 的 `on_111.transitions` 明确记录112→111，实际落点曾为(200,122)、(201,115)，都落在上述layer152内。每次新66后采用本次实际落点。112→111的已验免费普通移动不代表后续返057已经成立。

当前 `tools/build_world.py:44` 的MAPS以及 `tools/build_preview.py:10` 仅覆盖057/111/112；本机web中111/112的world.json、world-data.js和两张图集存在。113/114原XMP及物件资源可读取，但没有构建输出，网关的通用交接能力不能代替前端资源。为返057专门构建113/114没有静态出口收益；这两图只是111↔113↔114的最小新增普通出口闭环，不通往057。

## 原服务端如何使用这些数据

服务端副本Z：`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`，SHA256 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`；既有反汇编 `ZoneServer.asm` SHA256 `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`。本轮只读以下有限函数，没有重新全量反汇编：

- `XMAP::Load_Map@080c0550`：`080c0693..06b0`读取每格第2字段u16，`080c06ec..06fa`保存属性；每格总长5B。客户端解析器 `tools/build_world.py:11` 同样使用`<BHH`，X-major偏移`21+5*(x*height+y)`。
- `X_ZONE::ClientMoveZone@080d44d0`：`080d4514..4541`遍历当前图最多16条启用出口，`GetAttr@080bfa90`结果与出口`+4`比较；`080d45b2..45cf`用该条目的目标图/目标layer调用`MoveClient_ToZone`。这证明必须读取有向出口配置，而不是根据XMP属性号猜目标。
- `XMAP::Load_Map@080c0747..08fd`：跳过u32资源数×16B、u32物件数×34B，读取u8 layer_count，然后每条5个u16（10B）。尾部layer列表不是当前build_world导出的导航metadata字段。
- `X_ZONE::GetRandomLayerXY@080cf3f0`：匹配layer ID，`080cf477`从匹配矩形随机选一个；`080cf48e..0523`从矩形的x/y区间含端点随机取值。`CheckArrivalPosition@080d0ea0`于`080d0f41..0f59`按非零arrival layer调用该函数。原XMP落点矩形与历史实服落点相符，但没有本轮服务端XMP哈希核验。

普通出口处理函数本身没有扣金币/减少物品调用。它调用通用地图交接，不能由此声称所有特殊目标图没有额外规则；本路线只有112↔111同时有历史实服依据。

## NPC281：有条件500 GP返城分支

源文件 `/private/tmp/lrmm-pets.a88Xku/script/quest41_传送猪和GP场传送.lua`，SHA256 `4dabc8e6db928c6918d1f1676d9fd3faeb16ef5e21f2f7d5a0d7c857e02b81ae`。Lua5.1字节码静态解析，不执行。`docs/evidence/t014-npc-deployment.json`历史两目录清单包含同SHA；T088新增两台运行ZoneServer对应部署文件同SHA，且当前NPC281仍111/(133,89)、type51。磁盘脚本一致不等于重验其进程内已加载Lua状态，也没有从T088的candidate_295_literals字段推导281无同名覆盖。

| 位置 | 证据 |
|---|---|
| 主chunk PC1、local needGP | `LOADK R0,500`；PC16 CLOSURE helper、PC17 MOVE绑定needGP |
| NPC_QUEST_281 prototype `0x2f5d`，调试行277..301 | choice1只读菜单；PC50..53将choice5映射目标57；PC66..69调用moveuserto(cnum,57) |
| moveuserto prototype `0x46c`，调试行13..33，PC1..8 | `GetItemCount(cnum,170,0)`；数量==0设置缺戒指错误文字；没有取得或消耗戒指 |
| helper PC9..35 | `GetMoney(cnum)`与needGP比较；缺戒指或GP不足则返回错误正文，不传送 |
| helper PC36..40，调试行30 | `AddMoney(cnum,-needGP)`，needGP固定500 |
| helper PC41..45，调试行31 | `MoveZone(cnum,destination,253)` |
| helper全部48条指令 | 唯一外部函数集合为GetItemCount、GetMoney、AddMoney、MoveZone；无物品减量/删除调用 |

因此戒指170为持有前置，500 GP为成功路径的实际花费；文字中的“免费”描述是购买戒指的提示，不能解释成免费传送。扣钱在MoveZone前发生；若传送失败或响应丢失，不能重发choice5来“补传送”。A7是否收到、金币变化、切图必须分别处理。既有NPC请求超时只同步不重发的契约仍适用。

057/layer253来自原057.xmp文件偏移366064（十进制），10B字段为`(253,155,158,99,104)`；可能落点距90/(100,104)约55..58格，仍需继续步行。NPC90占位中心不能直接当目标格，按已审核NPC范围和动态3×3阻挡选择可走接近点。到达后读取9B/9C目录是另一已授权任务，不代表本研究授权9D购买。

当前 `gateway/npc_policy.py:8` 的281 choices为空；仅283的choice2允许transition。不得用283 choice2、任意teleporter接口或伪造resource/index绕过281策略。500 GP候选最小地图闭环仅112/111/057，全部资源已构建；需要的是独立分支审核与接线，不是额外地图。

## quest46及111其他脚本的有限排除

`quest46_移动能手和原PC传送--OK.lua` SHA256 `cd6563c96eb83efd9da579aa66b595ca002dfe94db1fd71c1aad542e0b4c9918`：顶层只定义NPC_QUEST_282/284/285/283。前三者目标75或67；283 prototype `0x8a8`（调试行66..129）有目标111/103/91/95/96/99，没有057返回项。choice2带角色等级<201检查后去111/layer254，这仅解释已有057→111免费传送。

111另一历史NPC271位于(154,106)，对应`quest54.lua` SHA256 `7fed2cb0489a892a40750abb753dbc08caec9cab853f7c8520cb470b70bb5da7`。NPC_QUEST_271 prototype `0x761`（行57..111）外部调用涉及任务开关、碎片交换和物品写入，没有MoveZone；不能把它当免费返城者。未将对有限脚本的排除扩大成全部游戏机制无免费路线。

## 源文件指纹与复验

离线镜像路径 `/Users/jun/Documents/lrmm/server-test/run/root-read.raw`，只读rb访问`/var/lib/mysql/S_Data/s_gate.frm`和`s_gate.MYD`，未挂载、未启动MySQL、未读账号表。成员SHA如下，不声称整个磁盘已哈希：

| 成员/原地图 | SHA256 |
|---|---|
| s_gate.frm | `46c8b52321614576ab6d4ff109e5018ce15c77040dbe87f5ddeafe21568980dc` |
| s_gate.MYD | `d8598e27e92e3fb3fb3de0b523244a1614e57caaf74c7ff0fa1686bd7509735a` |
| 057.xmp | `8d964d7ecbf035e6b6a21e9a315651bdd3f583c90d714c74da4427c1c11d7076` |
| 111.xmp | `1379048beba7012b73763738d78d15cd41c95b00e3d2dc78f3c6c7401707cc76` |
| 112.xmp | `a2bcd3b33481c67d5be04ddc68978436fbc660917467170822ffb3e0f617907d` |
| 113.xmp | `a5667058ede019516293f4f4c1d20aaf5a27691e9f5b54abe0595a4137d316bd` |
| 114.xmp | `6b75af803f470f9d5793a24a47afa67533eaaa53b4424f4ff904b288acb205fd` |

原地图根目录 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/map`。s_gate.frm仅四列from_zone_idx/from_zone_attr/dest_zone_idx/dest_zone_layer，无目的坐标列；MYD为1260B，140条固定9B行，行布局`ff + 4*u16LE`。格式只适用于这两个固定SHA，不当作通用MyISAM解析器。其有向边和历史现服已知112↔111相符，不能据此冒充当前数据库。

```sh
python3 -B tools/research_return_shop_route.py \
  --root-image /Users/jun/Documents/lrmm/server-test/run/root-read.raw \
  --map-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/map' \
  --script-root /private/tmp/lrmm-pets.a88Xku/script
```

已运行通过：输出可达集合111/112/113/114、`route_to_57:null`、六条组件有向边及MYD偏移、五图属性及arrival layer偏移、quest41/46完整选定函数PC/常量/源调试行。不创建文件；`--script-root`可省略。临时Lua来源消失后须提供同SHA副本，不自动抓取或登录。

历史证据SHA：`gameplay-crosszone-validation.json`=`9a450dbb00726b5d3f3c00080bd01846ba10b318099d08a982b3066493016c2b`；`t014-npc-configuration.json`=`cb36909d648b7596d61b259d655ec66757ee1360fb9d3133cd1b0be46511e1c2`；`t014-npc-deployment.json`=`cd7b748e9edd5c152662d9f575078de2a984ffd1bcc25cdc5c745a9fa24f8ebf`。

## 现服最小固定只读核对及未验范围

以下SQL只交由持租约主agent执行，本子任务不执行：

```sql
SELECT from_zone_idx,from_zone_attr,dest_zone_idx,dest_zone_layer
FROM S_Data.s_gate WHERE from_zone_idx IN (111,112,113,114)
ORDER BY from_zone_idx,from_zone_attr;
SELECT idx,type,birth_zone_idx,birth_zone_x,birth_zone_y
FROM S_Data.s_npc WHERE birth_zone_idx IN (111,112,113,114)
ORDER BY birth_zone_idx,idx;
```

若当前有新增出口，按数字目标再有限扩大。现服同名函数覆盖/实际加载状态、当前地图XMP/layer一致性、500 GP分支真实成功/失败、到90的实时路径仍未由本任务验证。金币/戒指须读当次权威快照，不使用旧证据假装当前状态。死亡回城、道具回城、GM命令、任意改DB或人为传送均不属于本任务已证路线。

## T088现服数字证据补充与可实施边界

主agent提供 `var/t088-shop-route-context-verified.json`，SHA256 `1e253a9eeb8c865628a45cf8f658470f9a10e08861c44bf3a1503947ff3d53bc`，观察UTC `2026-12-06T17:12:47.132962+00:00`，`read_only=true`、`console_logged_out=true`。本子任务只读取该产物，没有执行查询。它完整覆盖111..114的所有NPC（没有按type筛掉特殊服务）及全部六条普通出口：

| 图 | resource/type/(x,y) |
|---|---|
| 111 | 25/4/(196,97)；56/2/(105,134)；66/2/(175,120)；75/6/(138,89)；89/3/(134,137)；271/52/(154,106)；281/51/(133,89)；927/1/(97,149)；960/1/(118,89) |
| 112 | 无NPC行 |
| 113 | 300/51/(63,41) |
| 114 | 无NPC行 |

上述六条gate与报告表完全一致，因此当前数据库下的**纯普通出口图不通057**。113的NPC300并未被排除：quest54中另一个prototype `0xa3`（行1..54）含目标116/254及任务StartQuest/EndQuest等调用，完整前置、是否消费、后续返057链尚未审核；不得将“未发现免费链”写成“所有免费机制都不存在”。111的其他原生NPC服务同样没有经过本任务全面审核。

主提供的资产历史被本子任务复读：`docs/evidence/t063-selfheal-live.json` SHA256 `ff5587b08f2e68a0d792071c68aecc9c8552d58b21502b40971d132e05e4269d`，`before.assets.items`包含`[170,0,10,1]`，即口袋slot10的170×1；主报告T082又核对全部资产一致。它支持原版281条件候选，不授权消费或替代执行前快照。

当前可实施分两种目标：

1. **必须回NPC90/057：** 已证普通112→111段，随后281 choice5固定500 GP、170仅持有检查、落057 layer253，再步行接近90。尚缺281 choice5的公共策略/结果确认实施和真实验收；不称当前网页可直接完成，不自动支付或重复请求。
2. **只为验证普通商店目录：** 112→111后可有限研究当地56或66的普通type2服务，不必为了90先开放500 GP传送。此处只有当前放置/type证据，商品/客户端menu type/网关白名单/营业状态交由主另查；不把它们宣称销售3704，不扩大到全部商店。

主已指示本路线任务于此收尾，采用当地商人候选的研究由主处理。免费回057仍是明确未证边界，500 GP返057条件及全部路径来源已经具体化；本任务不提交、不移动角色、不修改公共策略。
