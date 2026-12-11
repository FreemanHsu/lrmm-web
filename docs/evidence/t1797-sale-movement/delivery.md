# T1797 普通出售沿用已证近距运动包络

基线 `23e136670956a31f1677b694cd918c2940a77730`。本轮仅修改 `gateway/shop_sale_session.py`、新增 `tests/unit/test_shop_sale_movement.py` 和本专属 evidence；未改sale UI、其它生产源、缓存或共享文档。未进行HTTP、浏览器、实服、数据库、进程操作或提交。主代理保留唯一实服操作及正常退出后部署责任。

## 合同结论

旧 `_sale_entity` 同时要求原motion C=T与 `reported_near(...,16)`。**C=T是过窄的附加门，不是此次查到的原出售必要条件。**

- `docs/tasks/T372-npc-sale-semantics.md`：原服务端普通分支80ca327调用 `SendCheckValidNpc(type2)`，复用当前NPC有效/服务可用与Chebyshev≤16；原9B/9C/9E及85→BE流程没有新增“必须收到到达75”的协议条件。文中“稳定移动”沿既有商店/共享锁模型，不构成C=T证据。
- `docs/tasks/T379-sale-live.md`：原验收选107,108且已有静止/近距证明，是该次样本前提；不能推广为日常步行后必须C=T。`docs/CONTRACTS-HISTORY-20261211.md` 出售条款要求提交及actual-write重复核完整前像/身份/距离/共享锁，也没有另立C=T合同。
- 当前 `gateway/movement_guard.py:reported_near` 明确指出75起始tick不证明到达、Stop不保证新arrival包。它要求C/T都在NPC半径16内、边界及类型合法且当前flags可走；邻步可直接成立，长段则要求 `Chebyshev(T,NPC)+floor((max(dx,dy)+dx+dy)/2)<=16`，使整条可能的native单调路径都在范围内。现购买服务同样使用此守卫。
- 本次冻结C107,106→T104,106、当前NPC90=(100,104)：C距7、T距4，dx3/dy0/bound3，4+3=7≤16。无需宣称已经站定，也无需新75、修改C=T或重发stop。

## 最小改动及保留条件

只删除 `_sale_entity` 的 `motion.get('cell') != motion.get('target')` 条件，补说明注释；直接复用原 `reported_near`，没有新增距离算法或扩大16范围。

`position_valid is True`、`motion_proof is True`、`motion_attack_tainted is False`、NPC当前map/kind/id/resource/对象及捕获cell、完整资产与金币/背包/宠物/角色前像、epoch/client/world/zone/entry/owner身份、所有经济/技能/移动/战斗未决锁保持原样。服务open、响应、sale选择、真正write guard及continuity仍调用同一 `_sale_entity`。普通8项价格profile、fresh9C倍率、85→BE双证、旧请求不重发、未知结果锁和357价格0限制均未改。

该变化允许已证整个运动包络在范围内的正常服务操作，**不声称移动完成**。攻击污染、无运动证明、C或T远、两端虽近但包络越界、被阻挡端点等仍拒绝。

## 冻结失败再现

只读 `var/daily-loop/{shop-catalog03,hp-buy03,mp-buy03,purchase-refresh03,sale-stop03}` 的state和packets。五份都保留同一C/T及revision9，当前商人实体与cell来自各自冻结世界。

`frozen-audit.py` 用冻结public world/motion/flags直接调用 `_sale_entity`。内部 `motion_proof=True` / `motion_attack_tainted=False` 是明确的隔离测试输入，不冒充未导出的服务内部前像。前后均断言world和motion没有被修改。

- 修改前 `before-frozen.json`：五份 `reported_near=true`，但_sale_entity都返回“请靠近商人并等待服务器位置确认”。
- 修改后 `after-frozen.json`：相同五份几何均接受，world/motion仍原样。
- `mp-buy03`、`purchase-refresh03`、`sale-stop03` packets均78行，state的zone receive117（75）计数均9。sale-stop03仍是同一C107,106/T104,106，支持“正常stop未产生新到达75”的本轮事实；不把stop成功当C=T或新位置证明。

本agent没有执行任何9B/9E或重新打开实服服务。购买成交、刷新保持与logout保存由主代理自己的实际证据负责，不由上述隔离guard试验追加实服成功声明。

## 测试

新5项测试先在旧实现失败3项（`before-tests.log`，保留原失败），最小修复后全部通过（`after-tests.log`）：

1. 非C=T实际几何、静止、含边界的邻段和安全长段接受，原motion不改写。
2. C远/T远、两端近但全包络越界、非法类型/负坐标、任一端当前碰撞阻挡拒绝。
3. position_valid/proof/attack污染、错误map/NPC kind/id/resource、捕获entity替换/cell变化继续拒绝。
4. 真实Connection锁/owner与inventory reducer的离线adapter中，近距非C=T可单次open+sale；仍须先85后BE才confirmed，同请求不重复写。
5. 已读取服务后等待真实write锁时，目标移出范围：实际guard拒绝，零9E，unconfirmed且unknown经济锁保持。

相关回归全部通过：原sale session25、sale纯模型22、sale price3、5917增量7、movement_guard9，加新5项共71项。包含现有完整资产/报价/身份/未决/单证/乱序/旧会话/锁等待漂移测试。没有跑无关套件或放松测试条件。

## 交付

生产diff只有移除一个额外条件及三行注释。冻结输入state/原包、原合同、最终产品/测试、前后失败与通过日志SHA均在 `delivery-pins.json`。交还主代理顺序审阅；待其正常退出保存补给后部署，再以正常fresh商人/9C及唯一出售请求验收。
