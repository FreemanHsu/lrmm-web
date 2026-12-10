# T1185：保留强化201并再买普通201的有限前件研究

结论：原1707允许非堆叠201保留既有附加记录，正常首空再生成一件普通201；当前产品已经由T801实现并集成，**无需再改shop_purchase/session/ShopUI或新增API**。T798/T792中的“同ID非普通记录拒绝”是修复前历史，不是当前产品事实。本次可复现的限制在T1176专用取得驱动、资产helper和root白名单的“不得已有201”样本范围。

## 原证精确范围

只读原ZoneServer及原assembly，核完整SHA后，将T798六个窗口从ELF按虚拟地址重新提取，raw_hex/bytesSHA及assembly逐项全等。六窗与201归档完整配置行保存在 `native-windows.json`；未读取/操作当前服务器配置或SQL。服务端SHA `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`；assembly SHA `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`。

- AddMyPocketItem `080a3ff0..080a41c1`：maxCnt0令有效上限1并置非堆叠分支；`080a4054→080a40df`直接扫描0..79的占用标志找首空，不进入同ID堆叠扫描，更不检查已有同IDoption/level。`080a4102`复制独立新记录，`080a410a`置count1，`080a414b`发送该槽85。原窗口SHA `61c06de431af540d24b811391274745f6b22aae3b1b4ec792d008c407b8b98df`。
- BuyItem `080c8510..080c8649` Reset后清40B，MakeNew，maxCnt0=count1，option/level从普通调用的零实参写入；加袋失败不扣款。窗口SHA `70773217154553ae87beee309e957ebd3a9722f60b443f896911fbfc7b7b87cf`。`080c86e4..080c871e`成功加袋后扣GP；普通目录调用 `080c9afe..080c9bef`给零option实参，最后SetAsyncGold。
- MakeNew `08064dd0..08064eb5`使用新serial、配置duration/synergy；201原raw_max_count0/max_count1、duration/type及make_synergy均0，新普通记录五附加字段严格0。窗口SHA `ed4efbe4c1b04150a2f9dfbabd402c0e03e92f57fca0dc4f5d505e965d9c7f23`。
- `0809f6a0..0809f799`网络12B记录没有serial；85/BE不能证明serial数值或数据库保存。购买不授权穿戴，也不要求重置既有强化装备。

原201完整静态字段来源T790/T798归档；本次只核201结论，不扩堆叠、其它商品、877效果或当前配置推断。实际当次可见目录/税率/价格/slot须另fresh9C，不能用静态价或T1176历史2500直接发请求。

## 当前产品实际行为

`docs/tasks/T801-nonstack-purchase.md`及当前代码一致：修复51b66776→6c19a89、ad66f116→254ead6已集成。`gateway/shop_purchase.py:239` 对max_count1仅要求旧同IDcount1，不要求其附加字段0；max_count>1旧规则未放宽。首空分配仍由同一模型完成。`_matches`保留完整槽集合及旧item/count/option/level/synergy/level，slot由key/record校验保护；旧同IDduration不得增长，新生成记录包括duration必须完整精确。当前真实旧201 duration0，故必须仍0。

`gateway/shop_purchase_session.py:80`→`_buy_shop_item`使用现OrdinaryPurchase，无额外同ID禁止。当前epoch/client/world/zone/商店、角色生命、完整快照、共享锁、同NPC与近距、真实9C revision/row/quote、当前GP、空槽均须通过；唯一request缓存防重发。85与BE必须越过写前RX屏障且来自当前context；新68不代替ACK，失联/超时/冲突未确认只恢复，不重发。

`web/shop-ui.js:108`可信provider→当前catalog选择；`pocketReason/quantityReason`只检查完整袋地址、至少一个空槽、数量上限和余额，没有旧201附加字段禁令。现正常面板quantity1、预览/取消/确认与双证文字可复用，无新面板/接口/owner。

## 实际前像的有限离线检查

使用T1180原804 `root_failed_current`完整袋（袋19/item201/count1/option2/level1/其余0），没有修改这份原件。历史首空为20，仅是probe数据，不是下一实际目标。

- 当前真实OrdinaryPurchase：85→BE与BE→85均先pending后confirmed，旧袋19完整保留，新首空普通201×1。
- 当前生产Standalone API经已有NonstackSession fake transport：两种顺序均通过；重复相同request返回确认、仅一次合成9D。使用历史完整袋与GP、合成当前catalog/位置和85/BE；明确不是新的实际购买。
- 七项反例：旧option/count/duration、新option/duration、错首空、额外袋项均conflict。
- 当前真实ShopUI复用既有假DOM fixture：正常选择可用、quantity1固定、取消0POST、一次generic buy、无乐观改袋、真实模型完整收据接受、旧201不变。没有浏览器/HTTP。

Python结果 `result.json`、日志 `probe01.log`；UI结果 `ui-result.json`、`ui02.log`。第一次Node脚本模板变量插值错误发生在组件调用前，原 `ui-probe01.js/ui01.log`保留；修正独占probe占位符后通过，无产品变更。

## 真正的最小下一交付范围

仅为下一受控取得流程修订原驱动/根合同，先冻结旧201完整记录，允许唯一新首空201且新八字段普通零；旧201以及全资产受保护。无需产品shop模块变更。

具体当前限制位置：

- `tests/browser/test_equipment_enchant_live.py:298` 公共Flow.buy仅已审random模式允许重复201；不要把新模式伪装random绕门。`RefinedFlow.purchase:1571`、`run_refined_acquisition:1717`明确禁任何已有201。
- `tests/browser/refined_attack_assets.py:120` purchase要求旧袋无201；`:220`按出现201即判prepared并要求唯一ordinary，因此历史附加201即触发 `Prepared requires one ordinary201 baseline`（本probe实际复现）。后续应显式识别任务模式与冻结的旧受保护记录，不用“任意201存在”推断阶段；采购规范化只撤销实际新首空记录并加回实际GP扣款，禁止删除/改造旧201。
- `var/t1176_root_runner02.py` buy门仍有`not any(item==201)`；仅在新有限合同中改为完整冻结旧记录保持+唯一新普通记录，原T1176证据/包装器不回写。
- 后续877目标选择须区分旧附加201和新普通201，不能用“同ID唯一”或猜槽选错；877具体机制另任务负责，本研究不扩展它。

验收必须当次fresh完整袋/空槽、当前NPC33与9C报价、预览取消0POST、一次9D、唯一首空85+真实绝对BE、完整旧记录/八宠/技能任务/九timer对照；未知不重发，完成后恢复与正常退出按新合同。T1176首次采购原9C/85/BE提供正常生成格式证据，但其前袋没有201，不能把它冒称“有附加201时重复购买”的新实际样本。无需第二账号、改写原装备或增加购买API。

本研究未修改主库、未操作网络/SQL/浏览器/服务/账号，未创建并行业务实现。源码/原证/产物SHA见 `sha256.json`；有限研究到此停止。
