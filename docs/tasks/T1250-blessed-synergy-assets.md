# T1250 · 固定1027资产守卫参数化

按T1249在既有 `synergy_upgrade_assets.py` 贯穿封闭材料选择，旧默认1018/9004/6保持，追加显式1027/9003/2。只改本helper、现unit夹具、新窄test、本文与独占var；未改driver或另造流程。共同基线395e969c。

## 接口与严格边界

新增纯 `synergy_mode(material_item=1018)`，真int仅1018/1027，返回精确五键 material_item/target_item/equipment_slot/equipment_capability/capability，深拷贝，不接受任意目标/槽/profile。原CAP常量保持。四公开helper `synergy_selection`、`synergy_equipment_proof`、`synergy_upgrade_proof`、`synergy_asset_observation` 均在末尾添加 keyword-only material_item=1018；内部_state/_interval与全部逐笔证明同一选择贯穿。

默认1018仍严格旧单项能力，新1027必须完整新profiles对象等于原已知两profile，不能缺项、重复、未知或类型污染；每个前像/后像均核所选equipment capability与当前状态。selection仍唯一普通源、对应唯一已穿目标、无袋中重复目标及动态首空。新fixture显式保留非目标1018×93和装备6/9004阶25，不能转用它们。

穿脱完整body/UUID、EquipmentIntent和wear_raw都绑定同一实际槽；穿回是当前已证1..25阶实际后像。upgrade只重放真实SynergyUpgrade及实际C4/85，严格所选profile；新1027只有0/5/6可形成可续证明，code2真实conflict/targetNone及晚85仍拒绝。未对不明部分结果猜目标或归位。

T1236原 `_owner_segment`、`_bd`、`_player_equal`、`_normalize` 函数保持：原旧代尾BD→新66全14stats/HP/max/free/budget/appearance同值→新BD有界；缺包/回退/错时界/额外经济仍拒。归一仅对已证副本，八宠raw/decoded、九timer、全非目标资产/GP/任务/技能/位置/budget/effects与三笔前写/恢复history继续原门。原report不变，活动宠生命债不变。

EXTRA保留旧原证，追加T1244/T1249、本task/新test及T1243真实配置报告。公开收据和旧默认证明未增加新字段。

## 有限检查与依赖边界

本树driver仍基线旧wear_raw，T1251独占其实现。按授权仅内存提取T1251的冻结wear_raw函数，AST原文SHA256 `2ff893a30993868e204cff64a6e96164a342477663a3f3be46eba544a374abd5`；实际driver文件读前后均 `b110a71ee132f735111bc9914fbb94b4ed40d3fd7a8d9b03e2dff7ece685f4df`。在原driver全局中执行该原函数定义后让本helper引用它，没有修改driver文件、没有复制提交实现、没有mock任何资产/模型/原包/entry证明。此为离线精确依赖组合，不是主库已集成或实服加载证明。

`python3 -B var/t1250/run_dependency_checks.py 03`：**30项通过，无skip**，新9项+旧资产13+旧driver8。另四组完整旧默认升/降/clean5/6资产返回与修改前JSON逐字段完全相同。新项覆盖成功/拒绝归位/完成恢复、末件与动态源79/首空13、能力撤销/污染/跨mode、错误自己槽6/远端actor/完整source/UUID、code2与晚85、旧1018/9004及全部其它资产、九timer、新旧BD与原66回退/时界、取消刷新零额外写。新BC数值是明确合成响应，不推测真实头盔效果。

保留原失败：

- dependency-01.log：尚无T1251依赖时原wear_raw不接受equipment_slot，TypeError；是明确未集成依赖，不称产品回归。
- tests-02.log：30项中1 error为参数化编辑误改旧测试局部1018常量，产生NameError；恢复原测试常量后同组tests-03全过。helper逻辑未因该错误改变。

原夹具fresh/equipment/upgrade/chain同样增加material_item keyword，默认完整保持；新code2只构造实际模型conflict+C4，不误取None目标制造成功85。它们提供给T1251只读复用；对方已报告真实新driver13+相邻旧流程38项组合通过，细证/最终接线由其交付与root验收，本任务不冒称自己执行51项。

## 交付与停止

helper SHA256 `97034a41ebff635957479668c9821293439465fb25494ba8a790e02d1fa64c2e`；现夹具 `24e2e5bdf3fc1713347833fd66ed960ed4fcd14dc13f7db4e48ae7e091be98dc`。var保留修改前完整证明、全部日志、依赖前后指纹、T1236原函数不变证明与SHA256SUMS。

单提交待root顺序集成T1250/T1251后验收。无网络/SQL/凭据/浏览器/实服/服务/共享缓存操作，无新的登录/导航/传输栈；不重放1018，不降低已25阶9004。实际1027成功/收益/恢复/保存仍待root独占新fresh合同和原包证明，本次仅离线资产参数化完成。
