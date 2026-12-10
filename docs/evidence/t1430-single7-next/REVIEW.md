# T1430 · 已学技能7下一可玩步骤

**下一步可选“正常I面板给7投入5SP，再本人单次7lv1自用”，产品入口已存在；需要补有限slot2实测流程和完整资产守卫，不能直接执行旧lv5双技能脚本。** 当前872历史完整前像是7lv0/累计0、可用SP8、MP15，足以规划此步骤；新操作仍需root fresh核同。此次仅研究和纯模型检查，不分点、不施放、不查询。

## 精确条件与原语义

|项|已核条件|
|---|---|
|分配|`gateway/skill_allocation_profiles.py` 的7累计阈值 `[5,12,22,35,50]`，max5；0→1请求5点，预计实际花5，剩SP3，累计5。与9只有第一门同为5，后续阈值不同，不能复制9完整profile。|
|施放|`gateway/skill_family_profiles.py:_ROWS[7]` / `self_effect_profiles.profile(7,1)`：本人self、10MP、effect5、持续3300ms、冷却3000ms。requireSP5是升级门，**不是每次施放再扣5SP**。|
|来源|T412配置SHA `1ec6a5dff3b796ea64bf2611373c0dda4fcc912f273ed7d489d4f6a6857ecb00`；T697完整24行SHA `802a92c73ea13eda63fe54f83ef273e8c39d05dd66b53b7b4e3bd440d968c9bb`。本次逐SHA并核唯一7lv1行/计数，不新SQL；历史已核配置不是当前进程内存保证。|
|实际前像|`var/t1422-learning01/report.json` recovered872/057、slot2/type0/Lv20，GP7978624、SP8、MP15、六宠口袋、色22176、8326时长10800，原3/4/8等保留。原report指纹见check-result。不是新操作body的固定值。|

原1707机制已由 `docs/tasks/T840-skill-family-scope.md` 与 `docs/evidence/t840-skill-scope/evidence.json` 闭合：7是主动持续effect5，不是隐身或本地护盾血量。原Shield值为float32的 `1-(10×level+5)×0.01`；怪物攻击物理/魔法分量窗口 `080c277d–080c2855` 使用slot5，公式窗口 `0804e200–0804e243`。本次复用已封存原窗口，不重做批量反汇编；不把静态15%表达成此次真实减伤收益，也不推广所有伤害来源。原mask `t1111110` 不能扩大现self-only产品权限。

T841已有slot0 **7lv5** 实际一次成功/45开始和自然结束/恢复；这不覆盖slot2首次分配5点或7lv1实际。FEATURES双队列里“7首次学习未实服”等文字落后于T1422已完成实际，以CURRENT及原report为准，公共文档本任务未改。

## 已可用玩家入口与严格收据

正常I：`#skill-allocation-select`选7，`#skill-allocation-points`填5，预览/取消后唯一确认。现 `web/skill-allocation-ui.js` 与 `gateway/skill_allocation_session.py` 支持：

```
POST /api/skills/allocate
{epoch,request_id,skill:7,points:5,
 expected:{level:0,allocated_sp:0,skill_points:本次fresh值}}
```

纯codec为 `48 01 00 07 05 00`。必须实际46剩余SP和47成功行 `{skill:7,level:1,allocated_sp:5}`，当前request/epoch双证confirmed才继续；HTTP200/本地preview不改世界。完整技能表只允许7这一行变化，GP/物品/宠/44等全保护。

随后现 `web/self-evasion-ui.js` 的 `#self-evasion-choice` 选 `7:1`，目标只本人。唯一 `POST /api/skill/self-effect {epoch,request_id,expected:{skill:7,level:1,mp:本次相邻原MP}}`；私有98身份由已鉴权sender提供，不从HTTP传入。原codec布局98/03/07/03/本人u16/私有身份5B，不采集身份尾。

当前必须完整66效果、本人kind3/entity、存活/HPMP完整、学会精确lv1、MP≥10、effect5未占槽、共享经济/移动/战斗/NPC锁和冷却均允许。已有宠18等占effect5也会拒，不能覆盖。MP相邻权威下降10 + 匹配成功99 + 本人45 action0的7:5全部齐备才confirmed；HP变化不能替代。等**实际45 action1结束**后再进行一次完成态resync，不能以3300ms本地时间假造结束；3300持续长于3000冷却尤其不能只等CD。

分配的明确47全局拒绝/单行reason1/2/3按现模型留原值，不猜细分原因；缺46/47、错行、SP异常均停止。施放99非1在现SelfEffect是unconfirmed或已有证据后conflict，不保证无扣费/无效果/可重试。所有未决停止后续业务，仅由root正常清理；新66/4A不能补旧ACK。

## 最小实现建议与复用

1. 在既有 `tests/browser/test_self_effect_family_live.py` 增加一个**显式slot2 prepared单7lv0→1模式**，复用现OwnedSession/root外壳和正常I选择。不得直接用 `run_existing`：其固定slot0/113、3和7两个lv5、50MP、并额外重登；原默认T699还含用药，均不是本次计划。
2. 分配UI步骤可复用 `test_learning_playable_live.py` 原分配段，或 `test_owner_weaken_live.py:allocation_intent/allocation_receipt` 的完整46/47绑定形状；后者封闭9/10及阈值，不能直接传7绕门。将精确7profile作为新模式常量，不复制怪目标/移动/重新学习支路。
3. `existing_effect(rows,actor,profile,action)` 和 `existing_proofs(rows,actor,profile,mp)` 已按传入profile核MP/99/45，可直接复用10MP/7:5；`existing_entry_proof` 写死arlen1707，须显式新模式slot2身份，不能放松任意角色。保留window.刷新等待修复、取消与硬刷新零POST、唯一cast和一次completed resync，root正常退出即可，无额外重登。
4. T1420 `counter_learning_assets` 专门保护学习，禁止47/98/45，**不能直接用它接受分配/施放**。最小资产适配仅在现self-family测试helper中组合其完整entry/原67/68/44思路和已有owner效果解析：唯一7行+SP−5、相邻MP−10及原BD自然恢复、45开始/结束；六宠全raw/非源完整字段、库存8326 duration、GP/XP/预算/所有旧技能均严格。恢复原66必须匹配旧代真实尾BD，再处理新代BD，不能复制T841允许活动宠回到fresh底线的历史例外。

建议root另立有界合同：180秒、零移动/购买/用药/学习，1次分配5SP、confirmed后1次self7、1次结束后resync、正常退出。若fresh已有7lv1/5点则不能重分；须按实际已确认阶段单独授权接续，而非自动改变计划。预计成功路径6POST(login/select/allocate/cast/resync/logout，取消预览及硬刷新均零POST)；应冻结精确六路径，不为凑次数加动作。若未完成阶段未知，绝不追样本。

## 本次有限验证与仍欠项

`check.py` 首轮通过：实际872技能/SP/MP前件，T412/T697原配置SHA/唯一行，生产SkillAllocationIntent合成46/47得到1级/5点/SP3；生产SelfEffect合成MP+99不足时pending、补45才confirmed，99原0保持unconfirmed，占effect5关闭。这是明确synthetic模型检查，不是真实分配/施放。没有新的配置、地图、账户或原Windows研究。

仍欠：7lv1实际结果/自然结束及严格恢复、后续全技能SP所选保存、真实拒绝/未决、减伤战斗收益、原动作视觉音频与Windows对照。T840明确3/7原表现未接，不用回避绿色特效冒充。全局活动宠HPMP持久化债继续保留。交付完成停止。
