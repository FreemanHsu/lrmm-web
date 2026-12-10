# T1354 下一有限玩家操作选择

建议只做 **slot2 / 1707120702 首次正常学习反击术3到lv0**。root已接受该优先候选；本报告不实施、不登录、不重新查询配置，也不扩大到7、升级或施放。它补的是已实现学习机制的首次3实样，不能写成新反击战斗机制已验收。Windows手动恢复和活动宠vital债继续独立。

## 选择依据与两项候选

|候选|实际缺口与依赖|建议|
|---|---|---|
|NPC267学习3|FEATURES C03第97行、T840仍明确3/7真实学习欠验。T841是slot0已学3/7的自用，不覆盖学习。T700原菜单/服务逻辑与T703当前费用已齐；CURRENT第17行slot2最后785仍六口袋/noactive。需要未来fresh确认未学3、角色/地图/资产/费用；旧历史不是发送前像。|优先只学3一次。4000GP、0SP，学到0级；历史SP3不足升1所需4，绝不顺便加点或施放。|
|807固定不同发色|FEATURES E05a第137行只有806同色消费实样；T783/T784三色原证/当前配置、T787七头像资源和T789正常页面已齐。807颜色23017，808颜色22176；现shop_purchase_profile仅806，未在本次有限材料找到807正常取得闭合证据。|保留次候选；先闭合普通来源/取得provider和fresh头像组合，不以806相邻ID自动授权807，不立即买或消费。|

不选已完成876..881、9/T944；8114普通取得仍未闭合；多人需第二账号；活动宠回复/Windows等不作为本次依赖。没有扩挖地图或掉落。

## 学习3的精确范围

- `gateway/skill_learning_profiles.py:25` 已独立许可3 `(group0, GP4000, SP0)`；`paths()`从原候选核定，不需新增产品能力或另一套模型/session/UI。
- T700路径 **1→53→72→84→121**，NPC资源267。201是专用学习确认，不能开放普通任意NPC choice。目标是当前已选择自有角色的技能3；没有entity/pet/monster目标字段。
- 当前HTTP沿 `/api/skills/learn`：epoch/request_id/npc_key/expected_resource/revision/skill/expected；expected为当前gold/skill_points/完整skills。原请求沿既有NPC A6/201，不能拿物品201混同。
- 权威结果：49精确 `{skill:3,level:0,allocated_sp:0}`、46 SP保持、BE当前GP精确减4000、同NPC对应A7；实际public确认及request_id/epoch/revision一致。49未定义尾沿既有redaction。任何缺证/拒绝/conflict/unconfirmed/换代停止，不重发，不用新4A补旧ACK。
- 本次未来fresh必须slot2/name1707120702/type0，完整online/ready、057、全技能/宠/任务/库存/装备/44与技法当前完整；3不存在、GP至少4000、六只全口袋且仅主人motion，无战斗/拾取/其它pending。按新位置有限接近实际NPC267，不能把历史785/[105,106]写为当前发送位置。
- 正常预览取消零POST→重新预览唯一学习→明确完成后最多一次resync→新完整entry保持3lv0/GP/SP及其余资产→root正常退出。失败只做自有正常cleanup，不换选7或补经济操作。

## 现入口与最小文件归属

`tests/browser/test_learning_playable_live.py:259` 的 `run_target_learning(x, raw, targets)` 已有学习到0级且不升级/施放的分支；第231行TARGET_LEARNING仅4/8，第261行仅(4,)/(8,)/(4,8)，CLI第322行相应。最小新增显式单3模式，沿既有OwnedSession和正常页面，不复制登录或新驱动栈。原 `run()` / skill2学习升级施放路径及原4/8模式行为保留。

建议有限实现者仅拥有该既有flow、新增/必要原 `tests/unit/test_learning_playable_live_driver.py` 断言、交付task和独占var。补3的原T700/T703依赖指纹；旧target专用T757/T756不能充当3来源。`main`中“MYD未解”是旧4/8边界，3有T700原四字段证据，须按模式说明。第289/308/311等裸浏览器全局需在本文件明确 `window.skillLearningUI/window.npcUI/window.worldPreview`，避免已知全局词法作用域差异；不借此改共享OwnedSession。

root另拥有独占外壳/lease/source封存/公共接线审查/正常认证关闭及最终完整资产、所选保存；如果复用既有保存工具，先核3全技能行/GP/SP输入，不能把T759的五行数量固定复用。无需本批新查询配置。供应商/共享产品源无已发现必改项。

## 当前六口袋的资产守卫能否直接用

**decoded部分可复用，不能单独代表完整原包/全资产验收。** `assert_target_assets:235–256` 对fresh动态全部宠key比较，不固定旧六槽；底层 `live_owned_session.stable_assets:33–45`保留各宠storage/slot/resource/name/level/sex/variant/record91/经验/共鸣/装备和全部stats，且每步要求全口袋、latest只有主人。因此没有八宠假设，也不能套slot0的九timer清单。它原样比较当前库存duration，不能为未来可能变化预先扩大豁免。

明确缺口：底层不比宠raw/完整未解字节；owner MP从stats剔除，target门仅核0≤MP≤max；budget/cell/entity不在稳定比较。fresh completeness也只是ready及三section。未来本flow/root边界须补当前六原67及完整snapshot的对应关系、原始记录非已证字段保护，主人原66/BD自然MP序列/预算与导航motion归属、完整68/43/44/4A和来源/epoch绑定。仅按当前实际出现的timer与原证处理，不新造跨entry容差，不以口袋无活动说明vital债修复。新entry正常身份变化按原66重绑定，不能强制旧entity不变。

只增加必要窄例：3成功与0SP/4000GP、已有3/fresh缺项零派发、错49/费用/部分证据不续做、六宠字段/raw或owner异常拒、取消/硬刷新零POST与恢复不重发；保留旧2/4/8用例。无需重做全矩阵或新故障框架。

## 原证与本次界限

T700/T703/T704/T759/T840/T841及FEATURES/CURRENT/CONTRACTS和具体实现路径逐文件SHA见 `sources.json`。T703固定当前配置报告自身SHA为 `f8adfa68efde5c4fbae11c90f0ca126dbdb08110af771868b523c53722fc9fc2`，与provider绑定一致。此次仅读磁盘/静态检视，未运行游戏、浏览器、SQL、配置加载、wrapper/main、测试或服务；没有新真实学习/保存结论。祖先 `/`、`/Users`、`/Users/jun`、`/Users/jun/Repos`、本仓库没有AGENTS.md。未改实施源/共享文档，交付后停止。
