# T1194 · 877取得／prepared最小既有流程扩展建议

结论：可以在现`RefinedFlow`和`refined_attack_assets.asset_observation`增加**显式固定877模式**，不新建认证、传输、购买模型或整套驱动。分为独立取得201×1和877×1、独立prepared877唯一C3两轮；root重新登记、fresh核配置／部署／前像。现T1192/T1193负责产品profile/UI，本交付不实现也不执行。

T1185已证T801真实产品允许保留旧附加201并新购普通201；限制仅在旧有限driver/helper/root样本。现slot0历史袋19的201为2/1、876为9、8593为93只是背景，执行必须fresh冻结完整记录；不重放旧876或8593动作。

## 建议冻结的调用接口

保持旧三个位置参数和默认876行为。新调用显式带不可任意构造的固定白名单profile标识：

- `run_refined_acquisition(session, raw_path, entry_offset, *, profile_id='refined-attack-stone-876-v1')`
- `run_refined_prepared(session, raw_path, entry_offset, *, profile_id='refined-attack-stone-876-v1')`
- `RefinedFlow(..., prepared=<严格bool>, profile_id=...)`，877仅接受固定evasion标识；内部固定material877/option4/level1/randomFalse，不接受caller任意profile或自由item/option。
- `refined_selection(state, *, profile_id=...)`、`refined_enchant_proof(before, after, body, rows, *, profile_id=...)`随模式传递。`refined_current`、`refined_entry_proof(rows,state)`、`refined_interval`沿用。
- 资产helper保留原四位置参数。建议新keyword `mode=None, profile_id=<旧876默认>`；旧876默认可保留旧推断语义以避免改变历史工具，新877必须明确`mode='acquisition'/'prepared'`，不许由物品存在推断。root与driver传同一固定值。
- 继续同一`refined_attack_boundary(stage,before,after)`回调，避免新协议栈；新报告显式加profile标识/材料/阶段。历史report键如`refined_attack_receipts`可原名复用并由新report元数据说明，不修改旧876报告、旧wrapper或旧审计。root另建新SELF/runtime/lease/output，冻结新额外源及T1191配置证据。

以上为建议，最终函数名／参数由后续固定合同统一；不是已交付接口。

## 一：独立取得（057内，两笔而非通用购物循环）

建议初批严格fresh057/slot0/八口袋/noactive，预先核无普通201目标且无877（允许已附加201），至少两个空袋位、GP≥5,002,500。若已拥有合格来源不静默跳步骤或重复买，交root另选prepared或已审部分接续。旧附加201及所有876/8593完整八字段冻结，不能消费／移动／改附加。普通NPC33与57保持现服务，坐标仅接近提示；不加NPC、跨图或远程交易规则。

按顺序：NPC33首次目录→关闭→重开→201×1预览取消→唯一确认85/BE→关闭；再NPC57同样取877×1。每笔当次两目录的完整选定quote/row相同且tax100，201≤2500、877≤5,000,000，动态npc键、目录slot/revision、报价均fresh。新201首空，877初批不存在也首空；不新增任意堆叠购买范围。每笔confirmed原收据连同before完整catalog/after完整world先append并交root核原包，再归一化。

推荐预算直接冻结为600秒（沿T1176 root原有限时限），两个商人各累计≤12移动/全局≤24，4open/4close/2buy，GP≤5,002,500，return0/gate0/enchant0/resync0，正常自有logout。原scroll/gate方法保留给旧876模式但877不可达。若600秒不足即停止正常清理，不在运行时扩预算；root可在合同冻结前选择更紧预算。

必须改的旧位置：

1. `reviewed_quote`与`Flow.sources`只为新固定模式增加877→NPC57/hint[97,104]/上限5m；不能把全局旧main默认采购改成877，不能令`random=True`。可以加一个受固定profile约束的quote hook，旧默认路径逐值不变。
2. `Flow.buy:293`的同ID门：抽出极小`existing_purchase_allowed`钩子，旧默认仍现逻辑，`RefinedFlow`仅877取得模式/普通201允许保留旧同ID（已冻结完整前像，新count1/首空）。不扩大通用产品模块。该方法后面的真实数量控件、取消、唯一POST、完整receipt、85/BE与close继续复用。
3. `RefinedFlow.approach/open_shop/close_shop/purchase`：由只33/201改成固定(33,201)及(57,877)两项，分别累计12移动；原两次open/close是**每笔**，全局4。不能第一笔buy后禁止第二商人移动/开店。
4. `completed`目前按kind唯一、`snap`只识别buy_confirmed_201、`purchase`用单一attempted['purchase']：改新模式购买业务键为`('purchase',receipt.item)`，仅201后877一次各一。record形状仍`kind/before/after/receipt`，不凭新标签造ACK；收据kind都为purchase，由真实receipt.item区分。`snap`按明确两个label消费pending_result，防覆写/重复。
5. `run_refined_acquisition`不能要求已有唯一876作为业务材料，也不能拒任意已有201。旧876只是受保护非目标资产。新模式不调用return_scroll/gate/fund/旧main。

## 二：prepared877（独立fresh、无移动）

root只接受上一取得报告和原包经独审、normalclose/源SHA成立的链，映射到当前新entry完整资产。新目标选择规则是**唯一满足普通201完整八字段的记录**，允许其他附加201存在；材料是唯一普通877记录。预览前与arm/dispatch重新比对同一slot/完整source，不选第一个item201，不把旧2/1改回0。最好root以已审取得receipt.slot和完整新记录交叉核该唯一普通选择，跨entry仍须实际68确认，不能历史补值。

沿现`enchant`：正常选择877/新201→预览取消零POST→再次预览→一次C3→原材料85/C4/目标85真实EquipmentEnchant重放→normalUI confirmed。option必须4/level1，GP不变；旧201/876/8593不变。随后原硬刷新零POST/收据全同，一次完成态resync，新entry仅100/105，完整入图与资产，inventory_operation=None且历史只保留真实已有内容；root正常close。

预算沿旧prepared：600秒、move0/buy0/return0/C3=1/resync=1，错误或未知不重发。不能沿用T1176 prepared01缓存时间基点、其801/803或旧loading失败引用；只绑定本次实际fresh采样桥时钟。没有此前业务的失败也不伪造新fresh。

## 纯资产helper只撤销已证明的交易差异

- `_transaction`新877purchase按receipt.item选择固定201/NPC33或877/NPC57/上限；完整actual catalog、真实生产OrdinaryPurchase预期／完整收据／after公开操作全等。允许旧201，但仅new首空slot进入changes，GP只加回该笔真实价格。保留全旧袋集合与记录，其它资产仍原守卫。
- receipt列表新取得最多两笔purchase、item必须201/877各一次且有序，请求ID不重复，before/after时钟及entry严格。不能以kind重复笼统放行任意多笔；旧876 return+purchase语义不变。
- enchant按固定877选**唯一ordinary201**，不要 `_unique(before,201)`；before/after同entry、完整模型三证与after op严格核。同名其他201完全不入归一映射。新877来源数量减1或清槽仅按模型；禁止归一旧876。
- `_normalize`深拷贝、按已确认交易逆序还原、真实before/after及每个中间快照检查继续。rootarm/dispatch位于record.before/after间时，完整preimage/同entry检查沿T1174，不能因为时钟夹在中间就丢包或把partial算成功。
- `asset_observation`新模式不要求初始有876，也不按任意201决定prepared；允许两个新槽，仅对应确认交易归一。八宠全部decoded+120B/hash、同entry原raw严格／跨entry仅96..99既有例外、九timer累计初始钟+5、主人自然HPMP、所有技能/任务/效果字段保护继续。另显式记录三类旧物全八字段前后核同，当前它们duration0，不借计时豁免改写。

## 原包、移动、认证和关闭的可复用边界

直接沿`packet_rows`→`snapshot_rx_prefix`→`refined_interval(before,after]`及`refined_entry_proof`：当前66/八67/68/43/44/4A/46完整入图，46仅既有严格双捕获形状；普通店9C一条+9B/9C计数各+1，不能推广revive双捕获。每笔buy85/BE唯一，enchant严格两85一C4且真实重放完整袋；多出经济包停止。`Flow.buy`目前raw offset取在before snapshot之后；新路径宜移到该before snapshot之前，仍以真实(before,after]筛选，避免snapshot返回到读offset间丢包，不能倒序拼epoch或把skill_rx_seq虚构成raw字段。

`OwnedSession.approach(resource,hint,check,limit=12)`已支持权威75路径，在途cell!=target合法；`refined_current`现复用map.current，不退回stationary quickbar.current。prepared才单独owner_motion收紧。商店near16与真实npc身份由旧npc()/rootprewrite继续核。

root新wrapper复用T1176 `m.make_session(OwnedSession,auth,filt,recovery,...)`、真实select_owned_character、`auth_progress`、已审16MiB metadata、arm与dispatch双核、automatic recovery只cleanup、精确origin close、正常cancel/logout。不复制登录／认证／恢复堆栈。新877不需要return_transition或003gate采用路径；保留原封装原件，建立新小配置/子类组合。

root需要具体修的有限门：`config`预算/新路径/新部署purpose和配置引用；`prewrite`两商人阶段、第一buy后允许下一商人的合法move/open、每笔完整quote/body/receiptID/源；boundary中requests不能再按`len(all shop/buy)==1`，应绑定当前receipt.request_id及固定阶段，累计恰两。每次receipt append→root边界→资产归一的顺序保持。获取／prepared间新鲜资产链用本次报告，不能沿T1170回城、T1176唯一201或801加载错误的特殊引文。关闭仍可越业务截止/错误来完成自有清理，业务不因此重启。

## 45/BC尾段不能被877参数化吞掉

现通用资产投影拒player.effects变化；T1176实际803/804后45 owner29:14结束和BC budget7→5已由T1180/T1181**单独精确原包重放整个world/latest**核验，原failed仍failed。这个实际事件不能作为877普遍忽略effects或预算的许可。

建议本批保持通用helper严格：若业务完成后再出现未知尾段，停止后续业务、保留真实failed/原包并正常close，由root独立审计。已有`check_enchant_result_save._refined_tail`是精确T1181旧实例（owner29/14、7→5、原报告SHA/失败字段）验证，不直接挪成任意877豁免。新实际确有同机制时复用decoder/reducer方法重放且另记真实前后值、时序、owner/epoch及全world/latest，禁止删除effects/list、忽略BC/budget或改旧876报告。root若希望新driver当场支持该尾段，必须另冻结一个独立精确tail接口/归属合同；不藏进交易归一化。fresh已无该效果也不代表未来不会出现其它变化。

## 最小改动文件与有限验证建议

产品仅T1192/T1193既定文件，不加通用shop修改。下一流交付仅`tests/browser/test_equipment_enchant_live.py`＋对应新有限unit，资产交付仅`tests/browser/refined_attack_assets.py`＋对应新有限unit；root另管新var wrapper／lease／source闭包／实际。旧876默认调用与报告/源原件不改。

有意义离线覆盖：历史完整前像仅作fixture，真实OrdinaryPurchase两笔85/BE/旧附加201保留；取消零POST/数量1/动态quote；错误首空、旧物变化、错target/重复ordinary目标、多余purchase/缺证不归一；真实EquipmentEnchant877完整三证/清槽4/1、wrong1/2/8、两mode互斥；新fresh映射完整timer/八宠raw；rootguard两商人移动与两笔限额、错body/request/旧epoch、errors后只close；旧87613项与资产12项相关保障按实际现组复用，不跑默认全套。必要正常页由root独占后续执行，本次不运行任何测试或浏览器。

源SHA另存sha256.json，定位函数与行号按当前读取版本；新产品agent在并行工作，后续合同需重核集成HEAD。只读本地，无SQL/网络/凭据/实服/主库／旧树写入；输出仅本目录，完成停止。
