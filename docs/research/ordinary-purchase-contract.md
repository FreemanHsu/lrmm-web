# T542 · 普通目录单行购买合同

2026-12-08；分派基线 `0d90dbb`。本报告是立即实现依据，不是新成交验收。只读仓库已有材料，未查询新目录/配置，未联网、SQL、游戏、浏览器、进程、凭据或原目录操作；没有重新反汇编T066的48窗。现有完整复现目标保留，先交付「现有地图靠近商人→真实目录→选数量→确认→权威结果→恢复」可玩闭环。

## 立即可实施的范围

用一个配置驱动的 `OrdinaryPurchase` 替换固定 `BuyOne806`：一次9D只含一个实际目录slot，数量由可信物品profile限制，价格来自该次目录。首阶段只开放已核普通生成、无时效、无附加属性的物品以及 `tax_ratio=100`、正价且乘积不溢出的情况；未知profile仍展示目录并说明未开放原因。806沿既有profile可保留，不能为下一个商品再建固定ID类。非堆叠的有效上限仍为1；数量入口主要服务随后确证的堆叠商品。

这不是将「普通」定义成 `s_item.type=2`：目录 `kind=2` 才是普通物品购买路径，`s_item.type` 是另一个配置字段，必须分别保留。也不能将出售支持名单当购买支持名单。

| 已有依据 | 可直接复用的结论 | 边界 |
|---|---|---|
| [T066](basic-shop.md)、[T071](../tasks/T071-shop-codecs.md) | 9B/9C/9D/BE结构、槽序、税价顺序、静默拒绝 | 非100税价的通用整数等价未证 |
| [T091](shop66-purchase-candidate.md)、[T092实据](../evidence/t092-shop806-context.json) | 806当前18配置字段、非堆叠/零时效/零协同，807/808静态候选 | 807/808缺当前s_item核验；旧配置不是永远有效 |
| [T090](../evidence/t090-shop-catalog-live.json)、[T099](../tasks/T099-shop-purchase-live.md) | NPC资源66在111真实21行；806原slot0/13、base100/tax100；唯一806购买85+BE及保存已验 | slot和报价必须每次取新9C；不能重购来重做已验正常流程 |
| [T378](../tasks/T378-npc-sale-configuration.md)、[出售provider](../../gateway/shop_sale_price.py) | 资源90在057；5904–5910当前type/price/maxCnt/时效/限制/协同字段 | 只证明出售配置，未证明这些物品在购买目录，也缺生成资格字段 |
| [T490](../tasks/T490-storage-stack-model.md)、[归档机器码](../evidence/t490-storage-stack-source.json) | `AddMyPocketItem`普通单堆/首空算法 | 不能搬用仓库取出的「满背包先拒绝」外层条件 |
| [T093](../tasks/T093-shop-buy-intent.md)、[T095](../tasks/T095-shop-buy-integration.md)、[T101](../tasks/T101-shop-purchase-recovery.md) | 双证、屏障、终态、共有锁、归属隔离、恢复无重发 | T101只有离线探针，真实购买partial仍待；不能借仓库恢复冒充购买恢复 |

资源90与当次kind5实体索引（例如16）不可混用；9D里放当前索引0..63。112/130已可玩并不自动授权那里任何NPC购买；服务身份复用现有 `ShopSession.POLICY` 的实际配置边界，不复制一套地图/NPC硬编码。

## 目录、数量、金额

`9C = 9c npc:u8 mode:00 tax_ratio:u8 count:u8 + count×(kind:u8 resource:u32 base_price:u32)`；原始序号就是slot，0..99，重复resource保留为不同row，不排序去重。发送前在锁内同时核 `epoch/client/world/zone/shop_flow`、目录request_id/revision、NPC key/resource、mode0、row的slot/kind/resource/base_price及tax原值。只有kind2且profile匹配的行可购买；浏览器传来的expected值只用于拒绝陈旧选择，不是服务器报价来源。

`9D = 9d npc:u8 tax_ratio:u8 line_count:01 catalog_slot:u8 quantity:u16LE`。建议codec新增 `buy_request(npc,tax_ratio,catalog_slot,quantity)`，拒绝bool/浮点/越界，保留 `buy_one_request` 作quantity1兼容包装。线上不含item、price、total、目标背包槽或request_id。

原 `080c9afe–080c9b14`：`effective_max = 1 if maxCnt == 0 else maxCnt`，合法quantity为1..effective_max，单位为单个物品；不是一组maxCnt。806 maxCnt0所以quantity2非法。maxCnt取当前审核profile的u16；不能凭网络count、名称、SCT显示或同ID库存猜上限。

价格顺序（T066 `080cdb70`、T091 `080c8619–080c8643`）：**先对基础单价计税和舍入，再乘quantity**，不对整行总额计税。服务器目录加载的 `trunc(s_item.price * buy_ratio / 100)` 只解释base_price来源，客户端应直接使用实际9C，不用SQL重算替换目录价。当前可精确实现的整数合同：

```text
require tax_ratio == 100
unit_price = catalog_row.base_price
require 1 <= unit_price <= 0xffffffff
require 1 <= quantity <= effective_max
total_price = unit_price * quantity        # 宽整数先算，不按u32回绕
require total_price <= 0xffffffff and total_price <= current_gold
affordable_max = min(effective_max, current_gold // unit_price,
                     0xffffffff // unit_price)
```

tax是百分比乘数（100=原价，不是加100%税）。原非100分支使用存储的float乘数、加0.5后截断；`(base*tax+50)//100`只是理想有理数式，现有证据不足保证它与原float及大数转换全域一致。此阶段返回 `unsupported_tax`，不悄悄近似，也不为它推迟tax100的通用实现。零价线上可能合法，但零价BE与基线同值会改变现有双证含义，本阶段显式 `unsupported_zero_price`，后续单独定义。整数溢出本地拒绝，不复制服务端低32位乘法带来的回绕。上述拒绝是产品开放范围，不能写成原协议禁止。

## 生成profile与一次有限配置补齐

可信provider建议 `ordinary_purchase_profile(item) -> immutable/copy profile | None`，只在网关加载审核数据；HTTP不得传任意profile或上限。profile至少包含 `profile_id/evidence_sha/source_version/item/type/max_count/duration/duration_type/restrict_type/make_synergy_type/make_synergy_level`，以及已核验的生成类别和 `expected_new_fields={option:0,option_level:0,duration:0,synergy:0,synergy_level:0}`。`generation='ordinary-zero-v1'` 是有依据的批准结论，不是由默认零填出来的结论。元数据证据应保留其余下表原字段与范围；provider不需要向UI暴露内部原生字段。

| 配置/依据 | 首阶段处理 |
|---|---|
| `idx,type,maxCnt` | 精确ID、宽度、堆叠/非堆叠；排除type60特殊分支；未知类型不能仅因不是60就自动批准 |
| `duration,duration_type` | 都为0才进入当前普通profile；原MakeNew有时效初始化，AddMyPocketItem又有duration_type2分支，不能只看网络duration0 |
| `make_synergy_type,make_synergy_level` | 两者0；原 `MakeNew@08064dd0/08064e08–08064e89` 从配置写入协同字段，不因85尚未到就猜生成结果 |
| `require_level,require_type,require_value,equip_type,equip_part0..2,block_part0..1` | 复用T092资格核验范围；首批批准已有普通非装备分支，遇非零/装备项留下明确待审理由，不据名字放行 |
| `roll_spell_idx,roll_spell_level,rarity,barter_price` | T091静态806–808均0；新候选有限查询一并保留，防止把新生成/特殊类别当普通。并无证据说这些字段各自就是购买随机开关，不应编造概率算法 |
| `price,restrict_type` | price用于与既有候选证据比对，实际报价仍由9C；restrict有具体位语义，不能用「非零一律不可购买」替代原规则，也不能将出售restrict2解释成生成资格 |

T091 `080c8552–080c85c9` 已证清空新结构、MakeNew、普通9D调用的两个option参数为0；`080c9b89–080c9be3`及 `080c8711–080c8719`覆盖普通调用/堆叠数量。未来随机/非零协同/时效/装备应新增明确生成合同及服务端结果核验，不能通过修改 `expected_new_fields` 就获得资格。无需查询物品使用效果表：本功能买入不使用，`ech_*`旧列和 `s_ItemEffectiveData` 不是本轮阻塞项。

**给root的一次有界查询需求（本任务不执行）：** 优先针对已证目录候选807/808，连同806参照行，固定 `s_item WHERE idx IN (806,807,808)`，取得22列：`idx,type,price,maxCnt,require_level,require_type,require_value,equip_type,equip_part0,equip_part1,equip_part2,block_part0,block_part1,duration,duration_type,restrict_type,make_synergy_type,make_synergy_level,roll_spell_idx,roll_spell_level,rarity,barter_price`；严格缺行/重复/NULL/字段宽度拒绝，保留实际值，不自动修为0。这可扩展普通非堆叠商品，不能验证数量>1。

若root选择优先交付堆叠数量：先在已有地图正常入口读取一次当次9C，选其中已有静态生成依据的单个堆叠候选，再将该明确ID纳入同一次固定字段查询；不要扫描全物品表。现有T066只有资源90/3704静态售卖线索，**本报告没有当前90购买目录，故不宣布3704可买**；8115仓库存取已核也不证明在商店出售。T378的5904–5910既无当次购买row又缺上述资格组，不能直接进入provider；仅当root实际目录包含且决定选用时补其明确ID。807/808的当前配置缺口与堆叠候选缺口是替代的下一选择，不要求两个都做才开始开发。已有806 T092+T099可靠证据继续复用，不以新增查询字段为由撤销/重复其验收。

## 背包分配与双证模型

原普通单行quantity≤maxCnt调用一次AddMyPocketItem；没有「先补满多个堆，再把余量放新槽」算法。复用T490原字节：`080a401f–080a404b`上限，`080a4080–080a40b3`按0..79扫描同ID且能完整容纳quantity的首堆，`080a41a9–080a41b3`加量，无合适堆则 `080a4158–080a418f`找首空；非堆叠直接首空（T091 `080a40d0–080a4153`）。满80槽但某堆能完整容纳时，服务器AddMyPocketItem可通过；这仅是后端模型能力。T551追加核实原客户端mode0结账仍要求空槽数≥购物车行数（T075 48d2f0），所以单行玩家UI和HTTP入口必须至少1空槽，合堆不豁免。此门禁依据原商店UI，不是套用仓库Store_Item外层条件。

对本profile，先要求所有同ID现存记录count有效且附加/时效/协同全零；原同ID扫描不比较附加字段，网页不对不相容记录尝试归并。私有预期后像是以下唯一一种：

1. 非堆叠：原首空槽新增item/count1/普通零字段；原同ID槽不变。
2. 可堆叠：首个容量足够的同ID槽仅count增加q；若无则首空槽新增item/countq/普通零字段。
3. 两者都无：发送前 `insufficient_capacity`，不试发、不自动拆成多个请求。

目标槽只用于验证服务器实际结果，不作为请求字段，也不提前显示已入袋。单行本阶段一个目标85足够；实际出现多个变化槽、不符预测槽、净数量虽正确但挪动了其他槽，均conflict。允许多个同ID**候选**不意味着允许多个实际目标。多行购物车会有多个目标且原循环可能部分成功；必须另建逐行和部分成交合同，不把本状态机重复N次后当一个原子事务。

`OrdinaryPurchase(request_id, pocket, gold, rx_seq, *, profile, quantity, unit_price)` 为建议纯接口。profile与价格来自调用方已验来源，模型二次验证类型/数量/乘法/余额/完整80槽语义并深拷贝。方法继续 `observe_inventory(pocket,slot,seq)`、`observe_gold(value,seq)`、`finish(status)`、`public()`；不写world、不发包、不查配置。`public` 用通用 `kind:'shop_purchase'`、item/quantity/unit_price/total_price/profile_id、gold_before/expected_gold_after、inventory_observed/gold_observed/gold_received、实际target_slot/status。名称及兼容字段由root统一决定，旧receipt仍能展示。

确认严格沿T093：同归属且seq>屏障的真实85后完整pocket等于预期后像、该85的slot为实际目标，和真实BE恰为before-total都具备才confirmed，顺序不限。只比较总数量不够。所有非目标已占槽稳定字段不变，原其它ID物品duration可自然流逝（复用T093），同ID普通记录及新物品duration仍须0；原装备/宠物保护沿共有锁及实际闭环核验。收到基线BE只记received，已观测扣款后又回基线则conflict。旧事件不参与，终态先锁存再处理任何迟到/畸形输入。

85网络12B没有serial；普通堆叠新serial可以为0，非堆叠MakeNew才分配新serial（[拆合研究](inventory-split-merge.md)，`08064e0f–20/08064e60–89`）。不能要求全库存serial正数唯一；正常保存检查应比较实际记录、数量及对应持久化规则，不从85伪造serial。

## 会话与玩家入口

root保留 `ShopPurchaseSession` 的共有request_lock、256请求ID exact-intent防重、3秒发送/3秒回复、`send_guarded`、旧归属不能abort新连接。开目录、购买、出售、移动、战斗、技能、物品、宠物、仓库仍共享互斥；发送前保留存活、完整68/宠/技能快照、已同步金币、可信服务/NPC和权威16格距离/稳定移动。完成一次购买后不自动买下一件。

建议HTTP `/api/shop/buy`（旧路径是否兼容由root决定）：`{epoch,request_id,npc_key,expected_resource,revision,slot,expected:{kind,resource,base_price,tax_ratio,quantity,total,profile_id}}`。请求quantity只表达玩家选择；服务端重查profile与目录、重新计算unit/total并精确比较expected。相同ID同请求返回旧结果不发送；同ID不同数量/slot/profile拒绝。provider变化使旧选择失效。浏览器不可提交目标槽、生成字段、余额或自定义协议。

目录每行由网关提供或基于网关可信capability组合出 `purchase:{supported,reason,profile_id,min_quantity:1,max_quantity,unit_price,tax_ratio}`；最大值还要由余额/容量动态缩小，确认时再次校验。UI保留重复row、按实际item查名称；非堆叠显示1，堆叠提供整数数量/最大值与当前合计，确认文案含item、q、GP及买入不使用。选择/编辑/取消为本地零POST/零9D；确认才发一次。`validOperation`、确认详情、余额判断、按钮和覆盖文案均移除806/1/100硬编码。

当前接线位置：[shop.py](../../gateway/shop.py)、[shop_purchase.py](../../gateway/shop_purchase.py)、[shop_purchase_session.py](../../gateway/shop_purchase_session.py)、[shop_session.py](../../gateway/shop_session.py)、[shop-ui.js](../../web/shop-ui.js)；root HTTP在 `standalone.py` 的 `/api/shop/buy-one`，BE与85已有observer，全量68已有unconfirmed处理。无需新建经济通道。恢复后GET/SSE读取当前资产与旧receipt，旧confirmed可显示历史；新66/68或刷新快照不可变成旧请求补证。刷新不重发，重开目录后玩家重新选择。

| 结果类别 | 处理 |
|---|---|
| 发送前明确本地拒绝 | stale_catalog/profile、unsupported_item/tax/zero_price、invalid_quantity、price_overflow、insufficient_gold/capacity、not_ready/busy/out_of_range等；零9D，可重新选择；不是服务器拒绝码 |
| pending | 已提交等待双证；HTTP返回、9C、发送完成、单85或单BE不确认 |
| unconfirmed | 超时、发送异常/取消、断线、全量68/NPC失效；先终结旧意图，再仅恢复自有连接，不重发 |
| conflict | 意外槽/属性/金额、部分证据回退；保持真实世界投影，锁存后恢复；不回滚、不补物/补钱 |
| confirmed | 当前同归属真实双证齐备；后到发送错误不降级；仍非SQL落盘ACK |

服务端NPC/内部state/非法行/数量/金币或容量失败可能静默或只同值BE，不能显示「已明确失败，可以重试」。税变F3和52无事务ID，只能在相关上下文失效/未决处理，不能全局映射购买拒绝。关闭目录不撤销已发9D、不释放未决资产锁；取消等待协程也不等于游戏撤销。

## 最短后续交付与必要验收

纯模型/codec、provider接口与UI可以立刻按本合同实施，root接公共会话；无需等全地图研究。root实际下一步只补选定候选配置及当次目录交集，可信provider按证据启用。优先验一个此前未覆盖分支（普通堆叠数量若取得候选，或新非堆叠商品），在现有地图正常玩家入口真实靠近，捕获权威移动反馈、取消零提交、唯一9D、85+BE、完整非目标资产保持。

保留一次实际单证中断购买恢复：选定真实85已应用而BE未应用的边界，旧操作保持未决，新连接全量反映实际资产，刷新/恢复不产生第二条9D；原T101是模板，固定806/31件/旧余额不能原样当当前基线。正常下线/重登及必要有限保存核对与已有同类证据合并组织，不重复48窗、806历史正常成交或无变化代码的全套核验。随机、时效、装备特殊生成、非100税/零价、多行部分成交仍保留在完整范围，各自具体依赖明确后推进，不视为永久排除。
