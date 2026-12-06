# T219 — 单只宠物复活服务入口、税价与 UI 有限契约

2026-12-07；root 分派基线 `3f3821d`，未运行 Git。独占本报告与 `tools/research_pet_revive_service.py`；已读 README、CURRENT、CONTRACTS、T201/T206/T215、starter-source-evidence.json、research_starter_pet_variant.py 及 shop/shop_session/shop_purchase 现有逻辑。没有生产修改、HTTP、SQL、console、Chrome、Git、进程操作、联网/发包、缓存写入、原程序执行、system.dat/账号配置读取或旧目录广搜。全部结论是固定静态源证据；没有当前 type4 实体、实时税值或付费复活验收。

## 结果

**原单只复活服务用 `9B npc:u8 00` 打开，成功回复严格四字节 `9C npc:u8 00 tax:u8`；随后玩家选一只口袋宠物并按单只恢复控件，发 `9F npc:u8 tax:u8 pocket:u8`。** 服务回复没有宠物列表、费用、货币、NPC类型或资源号；要与当前 type4 服务身份及完整宠物快照组合。这个 mode0 的4B回复不能交给当前 `shop_catalog()`（普通商店最短5B，后面是商品列表）。协议复用9C，业务仍必须分开路由。

**这里 `tax` 是百分比乘数原字节，同时用作提交时的相等校验值，并不是另外一个递增“税版本号”。** 100表示乘数1.0，不是额外加100%；服务器9F比较的字节与9C发送的字节是同一 `zone+0x2ba24c`。独立浮点乘数 `zone+0x2ba248` 不直接上网；已证变税路径把同一字节除100写float32。后续字段宜叫 `tax_ratio_raw`，若兼容接口保留 `tax_version`，必须注明是同一字节的别名，不建立第二个计数器。

**原单只 UI 显示/余额预检用基础费用，服务端用含当前税乘数的费用。** 不把原 UI 的基础价当最终扣款承诺，不将普通商品购买的固定100GP方案搬到复活。完整浮点算法跨平台等价尚未实现；没有当前宠物等级和当次服务税字节，不能承诺具体金额、免费或可支付。

057旧资料能证明有两个“复活魔法师”文字标签区域；N0001能证明资源1的客户端menu_type4及“恢复宠物”选项。**二者没有关联资源号/地图实体的证据，不能把资源1或标签中心当057服务实体。** 当前生产白名单仍没有已核验复活NPC。

## 固定来源和复验

四完整源与 T206 相同，本轮均实算SHA通过：

|源|精确路径|SHA256|
|---|---|---|
|C|`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|D|`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
|Z|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`|`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`|
|A|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm`|`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`|

仅另读既有 feature-audit 明列的两个非秘密SCT：同一客户端 `data/script/057.sct` SHA `bb389dc84e0ff62a9c3778ba5fc084c9fe0878fde8f2e8558c57f072125ba88c`；`N0001.sct` SHA `e979ecf7afff7e235a079b3a34fdbea77b4fac3818a16e9fe180382f4ea6b1c1`。固定SHA通过后按已有 `crypt(raw,123,TABLE[500])` 解密，不执行。未读镜像或额外NPC脚本。

工具内归档32个精确VA窗口，共3341B原机器码；归档JSON有独立固定SHA，各窗口有source/start/end/SHA，验证type4/mode0/控件分派、9个直接call及指数/税常量。默认只验归档，不读外部源；`--full-source` 才验证固定四源整文件SHA、32窗口及两SCT整文件SHA，不搜替代源。归档窗口是本报告的有限证据，不声称覆盖完整原程序控制流，也不证明当前部署。

## type4 菜单和服务打开

|链|精确依据和含义|
|---|---|
|客户端资源菜单|`N0001.sct` 首行 `1\t  凯瑟琳\t3\t5\t0\t4\t1`；正文“欢迎！给你恢复宠物。”，服务项“恢复宠物”。type4、一个本地服务项；不是服务器A7菜单。此文本仅属于N0001，不能泛称所有type4 NPC都用它。|
|菜单选择分派|C `486166..48618e`读取本地NPC资源menu_type，type4经`4868ce=02`及`4868a0=4862f6`进入核心服务分支。该服务项的零基index0满足`4862f6`，走`48639e..4863e1`，发送9B、当前NPC字节、index0。|
|服务端入口|沿T066已证9B分派→`HZC_Request_Npc_Contact@080dfd10`，读npc/mode两个u8；npc>63断连。合法npc进入当前Zone的NPC数组，`080dfda8→XNPC::Contact@080cab00`。|
|type4路由|Contact先用NPC自己的type调用SendCheckValidNpc；`080cab51..74`写9C和当前NPC索引。type4跳表`0812e0e0=080cabbb`，`080cabd3→OnCoreMan@080c7ed0`。这里只对已核type4放行，不能用“Contact接受别的type”扩大能力。|
|回复内容|`080c7ee9..7ef3`写mode，mode0/1在`080c7ef8..7eff`进入税字节分支；`080c7f02`读zone+2ba24c，`080c7f10`写1B，然后Contact送队列。固定mode0总共`9C npc 00 tax`四字节，没有count。|
|客户端接收|`40f620..40f699`先以回复npc找到当次实体，再按其资源menu_type分派；type4表项`40fe78=40f8c5`，mode0表项`40fe98=40f8df`。`40f8e1`读tax，`40f8ec→4ab550`存税，`40f8fa→475b50`开恢复窗口。|
|界面打开|`475b50..475bc1`显示窗口0x177及口袋窗口0x6e，并把这次npc写19f72a0。没有发送9F、扣款或改宠物。其他mode不在本交付范围。|

没有服务端“打开时建立复活交易会话”的证据：9F处理器重新检验NPC、税和宠物；网页必须自行绑定打开reply revision、身份及操作串行，不能因服务端不要求先打开而省略权威税获取。

## 当次税和价格来源

C `4ab550..4ab56b`把原tax写全局对象52d528+18=52d540，乘double常数0.01再存float32到+8。9F在`48c8f5..48c905`直接回传52d540；客户端没有另外取得版本号。Z `HGMS_ZS_CHANGE_TAX@0808dd61..7e`把原u8写zone+2ba24c，并除float常数100后存float32到+2ba248。构造/重置存在100/1.0常量，只说明默认值，不能当当前实例值；无需、也不应读取或猜测管理端改税包。

服务端准确收费链仍是T206：源存在且state1后，从H+2e读取u16等级L；`080c9650..9684`调用 `powf(float(L), 2.5f)`，以向零舍入转换到整数并取低32位基础价B，再传 `GetCurTaxPrice@080cdb70`。乘数m==1时直接返回B；否则以当前float32 m计算 B×m+0.5，再转换无符号整数；调用者使用返回低32位与当前u32 gold比较。普通有效等级、有限金额才适合作实施范围，不开放溢出/异常值来“测试”。

`9C`没有直接传m或B，因此只能在固定程序版本、上述税字段对应关系及有效等级域下由回复tax推导m=float32(tax/100)。这是程序语义，不是已观察当前内存；若当前部署或配置路径未核，展示原tax可以，不能提前承诺最终价。tax是数值相等校验，不保证唯一变化代次（改走后再改回同值也可相等）；同epoch与revision仍必要。

原客户端基础费用函数 `481e00..481e22`：取object+146的等级，调用double幂函数与2.5常量，尾跳整数转换；**没有 `4ab5e0`税换算call**。具体单只行为：

- `472961..4729e3`只在选中口袋、源存在且state==1时，对控件0x17d画 `481e00`返回的基础价。
- `48c895..48c8a6`按同一基础价与当前金币比较；够钱直接构造9F，未调用含税转换。
- 同窗口`472a91..472ae8`显示当前金币。邻近另一个合计展示有`4ab5e0`，本任务仅用于证实单只显示与税转换不是同一路；不据此扩展全体复活。

这说明原单只显示/预检与服务端税后收费在非100时可能不同；double客户端幂与float服务器powf也不能默认逐位等价。网页最小方案应把“基础费用”和“预计实际费用”明确区分；费用未可靠算定则禁确认，不能显示免费。若首版仅放行新鲜tax100且已专门核定实际等级的精确费用，这是较窄本地策略，非协议限制。未知等级的任意JS `Math.pow`不构成已核精确价格算法。

## 原选择、提交、取消与拒绝

共享选中索引19f72d4：0..2是出战、0x0a+slot是口袋；原口袋格选择分支如`488038..488040`写slot+0x0a（其格域为20）；单只提交在`48c838`要求至少0x0a，`48c851`按0x1f8取对象。网页应显式严校storage1/slot0..19，不能照搬只检查下界的原代码。

原单只操作控件0x181：`48a5c1..d6`主事件表、`4921cd=84`、`491dc4=48c825`闭合到9F分支。它先做控件释放，然后检查：选择不是口袋→本地提示编号0x8c；空源或state0→0x8e；基础价大于金币→0x1e。仅保留原消息编号，不杜撰具体文案。源非0状态即可越过客户端这道检查，但服务端只接受1，网页应只接受1。原本地通过后直接发9F，本分支没有第二层确认包/交易令牌；网页可以提供一次明确费用确认，但应标注这是网页交互设计。

关闭控件0x178与0x182的主事件表都到`48ca03`（`4921c4/4921ce=82`，`491dbc=48ca03`）：传0关闭0x178/182/177/6e，经`481bd0→4038e0`只改变可见状态。本分支没有网络send；**发送前关闭/取消是零9F，发送后关闭不能撤销已发9F**。原菜单最后一项关闭也在`486109..486132`只做本地隐藏。未做Windows按钮文字/皮肤、按键/鼠标完整视觉或可访问性验收，不把控件数字猜成已见标签。

服务端9F拒绝按T206再核：

|条件|原行为；网页处理约束|
|---|---|
|NPC不存在、非type4、距离>16|SendCheckValidNpc非0，静默返回；不能靠超时推定“没扣钱”或已明确拒绝。|
|NPC服务关闭|校验返回2时`52 00 npc`；仅无请求ID的服务通知，失效对应菜单，不把所有52当这次交易ACK。|
|tax不同|`080df9e3`比较失败，MakeSystemMsg(9,0,0)，正常构造即`F3 09 00 00`；没有新税值。提示与未决同时到达仍不能全局归因，需失效菜单并手动重开取得新税，不改tax后自动重发9F。|
|空源、state!=1、含税价>余额|ReviveCore静默返回，无BE/A4专用失败结果；原HP无需等于0。|
|npc>63或slot>19|存在断连路径，禁止实服越界探测；网关必须发送前拒绝。|
|成功|`080c96a3`先SetAsyncGold排BE，`080c96af`再ReviveCore排A4。仍是BE→A4，非67/BC，无自动召唤。|

## 可实施的最小接口与结果核对

以下是建议的新接口契约，**本任务没有实现或开放它们**：

1. `/api/pet/revive/open` 只接受epoch/request_id/npc_key/expected_resource。只在已核map+resource+menu_type4+server_type4策略、当前kind5实体、完整ready、角色活着及权威距离≤16成立时发送唯一`9B npc 00`。沿用共同请求锁及移动/战斗/技能/资产/NPC互斥；type4不可混进普通shop POLICY。
2. 共用9C接收分派根据当前唯一pending的service路由。revive解析器严格4B/opcode9C/npc0..63/mode0/tax u8，并校验当前同epoch/client/world/zone/NPC资源及打开request_id。普通shop仍按既有商品目录解析；无pending、错误service、错长和不匹配npc不可用来覆盖税或打开UI。
3. 发布 `{service:'pet_revive', npc, resource, mode:0, tax_ratio_raw, revision, request_id}`，不伪造items/服务器报价。列表从当前已完整宠物快照产生，只能选有效口袋state1源；选择绑定完整expected及generation/origin，费用绑定等级、税revision及算法版本。切图、断线、NPC移除/同key换资源、52服务失效、源移动/替换或税重开必须使旧选择失效。
4. `/api/pet/revive/confirm` 仅epoch/request_id/service_revision/expected完整源；服务器端计算或校验同一已核报价，不接收浏览器任意税/金额/opcode。锁内重验余额、源generation与等级、完整maxHP/maxMP、NPC身份/距离、菜单revision及全部互斥；明确消费意图后唯一发送9F。同ID不重复发送，统一256ID上限；浏览器取消选择和关窗只清本地视图，不能清未决经济锁。
5. 发前保存gold、源完整provenance与RX屏障。仅屏障后的当前同context权威BE余额=gold_before−已核实际费，及同源槽的严格新鲜A4归约都满足才confirmed。零费若未来确有合法证据，也必须实际收到同值BE，不能因为预期余额不变就虚构金币证据。A4使用T215现有归约，不重写origin、不伪造67、不新增actor。
6. 超时/发送异常、仅BE或仅A4、槽或generation变化、意外金额、相冲突提示→unconfirmed/conflict并重新取得完整权威状态，不退款、不回滚、不重发。非online立即冻结与失效；旧HTTP/回调/缓冲包不得恢复新epoch。重登录快照可说明最终宠物和金币状态，但不能把新epoch快照倒填成旧请求ACK。
7. 复活和召唤是两个独立玩家意图。A4后重新选择新state0源，普通8D仍要求既有8F+完整BC确认；复活结果不能替代召唤证据。实服验收另需正常下线、重登及获准只读存档核对，BE/A4不证明持久化。

现有 shop 的固定资源66/806/100GP双证模型只能借鉴请求归属、幂等与部分结果恢复模式；其价格白名单、商品槽、新增85证据不能用于宠物复活。当前 `shop_session.observe_shop_notice` 只失效shop；新增服务需有统一NPC服务失效路由，不能漏掉复活pending。当前A4被动支持并不意味着允许发9F。

## 057静态位置边界与下一次固定只读调查

固定057.sct第3/4行原文分别是 `119 25 135 41 复活魔法师`、`161 47 177 63 复活魔法师`（原分隔为TAB）。这是地图文字区域的四个数，文件没有NPC资源、type或当前实体索引；不把它当两个确定出生格，也不以矩形中心推服务器位置。N0001的资源1/type4只证明客户端一个候选；当前材料未把它与057任何放置绑定。T077真实NPC90查询仅普通type2；T014查询范围主要51/52；T199仅383。都不能替代type4当前配置。

下一固定调查由root另行持只读权限执行，本任务不运行：

- 在已有S_Data.s_npc已核列定义下，仅查 `idx,type,birth_zone_idx,birth_zone_x,birth_zone_y`，过滤 `birth_zone_idx=57 AND type=4`，按idx排序；核当前相关Zone映像SHA。无需查物品/宠物表、账号表、销售表或镜像全量。
- 得到确切资源ID后，仅读取对应 `N%04d.sct` 的SHA/首行/恢复选项，与server_type4一致才建立有限policy；需要显示资源时另审确切np资源，不借用383缓存。
- 在后续已授权正常入057会话内，被动完整快照确认当前kind5索引、resource、cell、角色位置/epoch/金币与真实目标宠物；先仅正常打开和关闭type4服务，保留白名单9B/9C/52/F3及context元数据。必须实际取得四字节9C税回复；SQL坐标、静态默认100和旧商店tax100都不能代替它。
- 实际单只复活前单独核定实际等级费用、资金来源、目标宠物与消费范围。无资金或无许可就保持只读菜单，不能推免费、卖奖励凑钱或消费旧重要宠物/金币。拒绝/取消/断线分支优先离线覆盖，不用重要资产制造实服异常。

## 实际验证

`python3 -B tools/research_pet_revive_service.py --full-source` PASS：四整源SHA、两SCT SHA、32窗口/3341B、分派/调用/数值常量。默认archive-only另行运行PASS。未运行应用/测试服/浏览器或生产测试；该工具验证来源与有限结构，不模拟机器码，不是费用等价算法或实服交易验收。有限研究完成，待root验收。

## Root验收补记
root已逐项审查mode0/严格4B、tax原字节及单只UI与服务端费用差异，并重跑archive-only和full-source，32窗口3341B/四完整源/两SCT全部通过。归档可离线复验；此为有限静态研究验收，不授予9F或实际消费能力。T220固定部署调查与T222纯codec接续。
