# T1273 · 878正常流程最小适配清单

基线`4b186d02bd8d4b5d1f7870cab9b9ac7f67ea2c5d`。仅离线准备，不改实现、不提交、不运行driver/认证/网络/SQL/服务。T1269当前配置已核，报告SHA`74000ac8d81e07d753acc5ad8b0d9628362da5103a44b530b4dd177e02a79318`；它不替代fresh货架/实际施用。现有RefinedFlow及资产helper足以有限扩展，无需新driver。

## 保持接口，仅新增明确固定878取值

`run_refined_acquisition(session,raw_path,entry_offset,*,profile_id=旧876默认)`、`run_refined_prepared(...)`、`RefinedFlow(...,prepared=<bool>,profile_id=旧默认)`、`refined_selection(state,*,profile_id=...)`、`refined_enchant_proof(before,after,body,rows,*,profile_id=...)`的签名不变。仅允许新字符串`refined-strength-stone-878-v1`，派生固定material878/option8/level1/randomFalse；不是任意材料/option参数。

`asset_observation(initial,previous,state,receipts,*,mode=None,profile_id=旧876默认)`签名也保持。878与877一样必须显式acquisition/prepared；876默认四位置调用和旧推断保持。报告继续`refined_attack_receipts`、record仍恰`kind/before/after/receipt`、回调仍`refined_attack_boundary`、snapshot仍`refined_<stage>`；新报告显式`refined_profile_id/material_item/phase`。补新EXTRA精确依赖和T1269原件，不能把历史877配置SHA挂给878。

## 必改调用点

以下行号绑定本基线；完整函数起止/源码SHA见source-index.json。

| 文件/入口 | 最小改动 |
|---|---|
| driver1276–1299 profiles/sources/fixed_refined_profile | 增固定878 profile及NPC57/[97,104]/500万hint；保留原876和877对象。内部只派生`material_item`与“877或878两笔取得”模式，不借random绕门 |
| driver1331 refined_selection | 新878必须完整精确六能力、legacy875仍精确；旧876接受4/5/6、旧877接受5/6精确前缀，以便同一新版后端仍能复用旧模式。错序/重复/未知第7项拒。878与877均用enchant_target过滤普通201，不以item201第一行或总数唯一为选择条件 |
| driver1535 initialize/run入口 | 878两phase在任何业务POST前核上述精确六能力；当前acquisition没有调用refined_selection，不能只改prepared的长度判断。普通购买能力另随fresh NPC目录/provider核 |
| driver1410 refined_enchant_proof | 原877材料85→C4 01 00 target→目标85顺序门覆盖878；真实EquipmentEnchant自动派生8/1，不硬造receipt或改C4kind。三包唯一、完整pocket/GP/current序号及唯一send195仍核 |
| driver1452 RefinedFlow | 原`self.evasion`相关两笔路径必须明确同时适用877/878；sources、report材料、600秒/两商人预算由固定profile选择。不要让878落到876回城/门分支 |
| driver1490–1532 budget/check | 新模式600秒；acquisition move≤24、各商人≤12、open/close各4、buy2、GP≤5002500，return/gate/enchant/resync0；prepared零移动购买、enchant/resync各1。`_refined_assets`传显式mode/profile_id；旧876调用保持 |
| driver1543–1570 initialize/completed/snap | 保护全部旧附加201与其它材料；有序`(201,material_item)`两receipt按item/唯一UUID区分；`buy_confirmed_<material>`标签相应派生，避免878完成后漏记receipt |
| driver1579–1708 approach/quote/allowed/open/close/prove/purchase | 用固定201→878、NPC33→57；动态首空/实体/revision/catalog_slot/tax100；单件2500/500万上限；两次完整目录核同、取消零POST、唯一85/BE和真实OrdinaryPurchase；记录attempt在可能发送前，未知不补买、不跳步骤 |
| driver1827 finish /1846 run_refined_acquisition | 完成要求两次实际receipt item `[201,878]`与四次正常close；fresh无普通201且无任何878、≥2空格、GP≥5002500。取得/施用分独立phase；prepared只允许唯一普通201/唯一普通878，不自动补取得 |
| helper108 _transaction | 私有evasion布尔分支改成封闭模式派生材料，878 purchase只201/878，原普通生成/full receipt/current before-after和唯一首空照旧；enchant选878与唯一普通201，真实模型8/1；其它201不进变化表 |
| helper237 asset_observation | 接受新固定profile，显式phase；源前件、两笔顺序、protected_existing、地图057/600秒、移动/准备零移动与budget门覆盖878。`_normalize`的T1174完整前写时窗不变；部分source/target/GP绝不能归一 |

旧两项附加201当前为袋19 option2/1、袋20 option4/1，均count1/其它aux0。它们必须在所有initial/previous/state/receipt.before/after完整八字段保持；测试不能沿旧fixture把袋20再次用作新普通目标。实际首空由fresh确定，不写死21。旧876袋15×9、8593袋1×93及其它877/1018/1027、已穿回9003/9004、全部其它库存同样由完整资产门保护；显式protected_existing可包含未选材料，但不能以“允许旧材料存在”解释其变化。旧UI/产品购买已有T801非堆叠共存能力，不改它。

## root必须使用的新前像链

取得fresh的前像来自**T1255实际819**，绑定原failed report/raw、T1258独审、T1261新root-audit、T1265所选保存及各released/完整close819→offline820；不得继续调用旧T1201 predecessor固定的T1176/877历史前像。沿现T1255 `predecessor/cross_fresh`结构复用，但替换证据集合，不能直接调用其仍指向T1227/815的旧PINS。身份仍slot0/arlen1707/type0/Lv200，历史057/(94,107)，实际fresh再核。

本轮只取已验原件有限核同：唯一`root_failed_current` epoch819、HP38331，后唯一尾包`bd030afd95`于2309081363.196375把HP提高到38397，MP915，maxHP39543。新fresh必须不低于该**尾原包**生命下界；先核最后完整快照全资产，再独立重放尾BD并比较已审close_tail，绝不伪造`before_close`或一份不存在的完整尾快照。JSON全对象含bridge_ms需类型正确的json_equal，不误用只接受整数的strict_equal。

T1265只证明1027袋13×86、9003装备2/option8/10/synergy194/25与GP4164079835所选保存，不能替代全部库存/八宠/九timer前像。跨长离线仍用现CROSS实际UTC/单调时界、原819的68采样及已知在线区间；本次600秒不能覆盖历史长离线。新878 prepared必须再换成**本次已根审acquisition+正常关闭**及fresh完整68到两份真实采购receipt的映射，不直接沿819或旧877采购源。

root外壳沿已验双prewrite/dispatch重核、独立raw购买body重建、唯一UUID/数量/normal close、可能已发预留、自动恢复仅cleanup和正常退出；只把固定877改到本次封闭878值/新前像。owner budget在现helper仅prepared额外核，root仍应如T1201实际封装对两phase严格核，不能把正常移动当budget豁免。主人自然BD、effects/45/BC出现差异时原证审计，不复制T1176尾effect例外。

## 原68时效：准确边界，不扩大本批

T1259修复在`synergy_upgrade_assets.py:299`及恢复比较段：唯一原68完整库存/entry校验，界为`ceil((恢复68−初始68)/1000)+1`，逐项证据后只归一独立副本。它**没有进入**refined helper。

refined当前仍在`refined_attack_assets.py:331`调用`tree_handoff_flow.asset_observation`，其`48–71`使用`(当前UI快照−初始UI快照)/1000+5`。这与共鸣原旧ceil+1不同：T1255真实UI间隔16.938856秒、type2−19在refined的21.938856秒界内，不能拿该原失败宣称refined同样必失败。首UI延迟或较晚poll的理论偏差存在，但本批没有新真实反例证明必须重构。

**按root收束指示：本批保留现876/877/refined时效门，不新增强制rows接口，不改共享tree_handoff，也不通过修改bridge_ms/增大常数掩盖差异。** root实际完整raw审计可复用已验证原68来源逐项核；只有现前像/有限回放证明必要缺口，才另给窄修合同。即使root独审解释守卫停止，原failed仍保留，不能忽略helper失败继续业务。

## 可直接派工与有限验证

- helper交付：仅refined_attack_assets.py+新strength assets unit+task；真实OrdinaryPurchase两笔和EquipmentEnchant8/1，测试旧两附加201全字段及隐藏中间变化、动态首空、伪receipt/UUID/GP、部分前写、八宠/九timer/budget；旧876/877相关组保持。无需新资产状态机。
- flow交付：仅现test_equipment_enchant_live.py+新strength live unit+task；新六能力、唯一普通目标、两完整购买/取消/正常close、三原包有序、刷新零POST、唯一完成后resync、unknown/partial禁止续做和预算。复用T1198假Owned/真实纯模型框架，导入冻结真实helper做完整两phase，不mock掉资产门；旧876/877验证兼容。
- root：整合T1270/71、冻结两子接口/源闭包；新819+尾BD/T1265/T1269映射与取得→prepared映射、正常页面/加载/租约/原raw/SSE/完整关闭。部署与实际执行另行授权，子agent零实服权。

原unit入口可复用`test_refined_evasion_assets`13组、`test_refined_evasion_live`8组的结构；其793合成状态不是新真实前像。新fixture要明示synthetic并同时带旧2/1、4/1两目标。能力负例的旧“五项缺877”不能被新六能力误改成通过；分别对选中profile核精确允许前缀。此次未运行矩阵、未执行真实流程，仅AST/前像锚点有限检查。
