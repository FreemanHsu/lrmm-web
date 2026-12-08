# T832 · 普通堆叠物品拆分/合并族契约

2026-12-09；分派基线0b830e8。**有限静态结论足够实施，停止研究。** 本任务只读既有源码、已归档配置与白名单原服务端EXE/ASM；未编辑生产、未提交、未执行网络/API/SQL/Chrome/凭据/游戏/配置/共享缓存操作。CURRENT尚未更新的历史操作状态不覆盖root最新通知：319已一次成功且正常offline445；本任务未触碰网关或其冻结源。

## 结论与冻结集合

原83 type0的普通同item数量分支可统一用于以下精确13项，不按编号重新实现协议：

```text
[311, 319, 875, 3704, 3705, 8101, 8127, 8143, 8144, 8205, 8344, 8345, 9391]
```

每项已审核的`raw_max_count == max_count == configuration.maxCnt == 999`，配置duration、duration_type、make_synergy_type、make_synergy_level均0，普通生成的option/option_level/duration/synergy/synergy_level均0。十项药物为现`consumable_profiles.py`集合（实际没有stat_item_profiles.py）；另外三项为311/319/875材料。不同type、restrict_type和使用效果不参与所审普通83数量分支，不能把消耗/购买限制误做拆合限制。

这是**特定13项的拆合批准集合**，不是“凡maxCnt>1全部开放”，也不等于出售、购买、使用、真实目录或全部附加属性批准。未来新增shop profile不能自动扩入本族。原同函数适用的其它物品另留范围，T832不继续调查。

## 配置证据与列范围（均复用，不新查询）

|范围|可靠配置证据|所需列/完整性|
|---|---|---|
|3704/3705/8101/8127/8143/8144/8205/8344/8345/9391|`docs/evidence/t690-current-config-01.json`，原行`docs/evidence/t690-ordinary-purchase-family.json`；使用机制旁证`t683-current-config-01.json`|T690 `comparisons.configuration_by_item`十项各完整22字段，与现trusted purchase profile逐字段相等；全局matches=true、console_logged_out=true。所需idx/type/maxCnt/duration/duration_type/make_synergy_type/make_synergy_level均在22字段中。T683九配置字段+effect不是替代T690完整生成配置|
|875|`docs/evidence/t792-enchant-config-01.json`及`docs/evidence/t792-config-root-verification.json`|原三行每行54列，以idx875唯一取行；列1–49完整数值物品字段、列50 item_count=1，余4列effect。原报告仅因SQL字符串排序误判，必须连同root all_values_equal/唯一item更正记录使用，不据原complete=false否定配置，也不重写它|
|311|`docs/evidence/t806-random-enchant-config-02.json`|唯一67列行；列1–49完整物品数值、50唯一item_count；后17列为效果/rank/NPC/sale，拆合无需新增查询这些。complete/console_logged_out/source_hashes_stable均true|
|319|`docs/evidence/t825-option-config-01.json`|唯一60列行；列1–49完整物品数值、50唯一item_count；后10列升级rank/level/sale，本契约复用，不另查。complete/console_logged_out/source_hashes_stable均true|

T690完整22字段顺序见`gateway/ordinary_purchase_family.py:CONFIGURATION_FIELDS`；材料完整49字段见各报告`fields[:49]`，均包括maxCnt、duration、duration_type、make_synergy_type/level。已有provider中的current_configuration_sha256全部与归档文件重算一致。3704保留旧profile的T548/T550出处，但本次也用T690完整22字段逐一相等核对，不依赖旧profile缺少统一current证据字段的形状。

当前`ordinary_purchase_profiles()`共15项：上述13项max999；**806和201 raw_max_count0→有效max_count1，排除数量拆合**。5910没有本provider的购买profile，且已附加1/1、1/2装备不满足普通零字段条件；不能借本族开放。8115等其它既有仓库范围不是本次13项批准，不追加研究或自动并入。`consumable_profiles`内旧`current_server_row_verified`注释/flag仅代表该模块自身原静态范围，不覆盖后来T683/T690可靠归档；不能单靠该flag筛除或开放。

## 原行为：仅补核关键条件

复用T102的请求、原数量窗、85、serial和保存结论，以及T113/T128普通3704真实双85/恢复/历史/保存证据。原ZoneServer SHA256 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`、ASM `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`此次白名单只读重核相同；不是重新核运行中进程。

- `080a69c5..080a6a2d`：item索引边界，按item×0xb8读取目标表maxCnt（`083ccfb2`），对源/目标duration_type（`083cd002`）==2走特殊时效路径；未按3704或药物/材料type分派。批准族配置duration_type0且记录duration0，排除此特殊路径。
- `080a6a3e..080a6aba`：目标空复制完整40字节，源减q、目标q；本原分支不检查maxCnt，网页仍按已证普通配置限制，不放开异常源量。serial在复制范围，不能期待生成新serial。
- `080a6b97..080a6baf`：仅item索引相等进入合堆；不同item会交换完整记录，即使请求q小于源数。不能把跨ID当“转移部分数量”。
- `080a6d57..080a6dc7`：同item但maxCnt0或目标已满→完整交换；未满才检查q≤maxCnt及target≤maxCnt−q；超容量不截断，只刷新未变槽。正常容量内只改数量/occupied，**不比较option、option_level、synergy、synergy_level或serial**；目标属性/serial保留，源余量属性/serial保留。
- `080a6b15..080a6b4d`：源85再目标85，无独立ACK；两包存在也可能全未变。只按真实双85精确后像确认，full68不是成功凭证。
- MakeNew `08064e0f`及保存`080565a5`复用：可堆叠serial可0，拆分复制serial，合并保留目标serial；68/85不含serial。SQL若另核按owner+socket_type+socket_num和完整字段，不要求全库serial正数/唯一，不为新增编号再逆向保存协议。

## 可直接实施的门槛与接口

root已冻结新增快照能力：

```javascript
inventory_transfer_capability = {
  profile_id: 'ordinary-stack-transfer-v1',
  items: [311, 319, 875, 3704, 3705, 8101, 8127, 8143, 8144, 8205, 8344, 8345, 9391],
  max_count: 999
}
```

精确字段/值/排序/无额外项；缺失或畸形时仅保留旧3704拆合，不静默开启其它12项。pure/domain接受已证13项普通记录；UI**历史/收据解析与当前操作能力分开**：允许按已知族解释已有新族收据和prior_session历史，但新选择/确认必须当前精确能力，能力消失使待发预览失效，不能丢旧历史或补旧成功。

保持现`POST /api/inventory/transfer`七字段、`kind:'transfer'`、mode split/merge/swap、83布局与公共资产锁/请求缓存/RX屏障/写前重核/恢复历史。无需新端点、重试、数量概率或经济传输。保持旧整堆空槽move与不同item普通single swap范围。

普通族记录必须完整八字段、全部strict int且非bool、slot0..79、item在批准集合、count1..该item已证max_count、五附加字段全0。时效、任何option/level/协同、额外/缺字段、超上限记录均拒绝，不能因为两堆附加字段恰好相同就放开未证特殊范围。

- 空槽拆分：不同槽，`1 <= q < S <= max_count`；目标复制原普通字段/新slot/q，源S−q。
- 已占槽合并：源/目标均普通，**source.item == target.item**，`1 <= q <= S`且`T+q <= max_count`；源0清空，否则原字段+S−q；目标原字段+T+q。不接受满目标/超量后自动截断，不把原交换分支当拒绝包。
- 两个不同item、各1件普通记录仍只走已证`mode:'swap'`，不能把swap误称merge。不同item任一数量>1的部分转移/堆交换继续拒绝；不改现swap授权范围。
- 全袋不阻止已有两堆合并；拆分只需本次指定目标空，不额外要求第二空槽。发送前取消零83；发后无撤销。两个实际当前85均与后像相等才确认，未变/冲突/缺证沿旧状态机；恢复全量只重建资产，不重发/倒填ACK。

**扩族接口陷阱必须全链修正：** 当前pure `_ordinary`、session `ordinary`、UI `ordinary`都靠固定3704隐式保证same-item。不能只替换白名单！`InventoryTransfer` merge验证、session quantity_ok、UI targetAllowed/setQuantity/validOperation、`inventory-drag-ui.js` merge路由均需显式同item；否则3705与311都被判ordinary后会预测合并，而原服实际交换。drag不得自己硬编码放宽；新族drop只能调用同一能力与同item门槛，仍先预览、零POST。

root协调点：公共cap导出/snapshot接线归root；纯族provider/InventoryTransfer与session需共用一个可信集合；transfer UI和drag用同一能力解释，历史验证不依赖当前cap。现`InventoryHistory`已按InventoryTransfer类型保存，无需按13编号派生新历史类型。商品、用药、附魔profile/现模型不改。

## 有限交付与后续验收

离线产物：`var/t832-review/inspect_stack_family.py`仅白名单原EXE/ASM及明确源码/已归档证据输入；`evidence.json`保存8个关键窗口共648机器字节、每窗SHA/汇编、完整13个已批准profile及证据hash、排除806/201与源文件hash。重跑命令：

```sh
python3 -B var/t832-review/inspect_stack_family.py > var/t832-review/recheck.json
cmp var/t832-review/evidence.json var/t832-review/recheck.json
```

本次脚本已执行一次通过，未重复旧T102全套UI/SCT逆向或既有3704实服验收。root归档时保存脚本与JSON；若实施后源文件变动，原evidence应保留为本次基线，不改旧记录伪称同hash。

实施只需族集合/能力缺失反例、不同ID误合并、max1/属性/满目标拒绝、q边界及旧swap/历史的有意义测试；双85和恢复既有可靠证据复用。新族真实拆合建议选一个现有普通材料代表做有界拆1/合1及必要恢复/所选保存，未实测其它编号不写为逐项实服完成。不需要为13项各新建驱动或重复所有切点；特殊属性/时效/原满堆交换/Windows继续留验收欠项。
