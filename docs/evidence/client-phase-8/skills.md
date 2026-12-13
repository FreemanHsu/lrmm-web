# 八 D · 主人和宠物技能离线回归

本页按[客户端路线图](../../CLIENT-ROADMAP.md)和[角色动作清单](../../original-client/systems/actors.tsv)记录本次可复验的代码行为。网关使用内存写入器，页面使用 Node 的模拟 DOM 和可控时钟。没有连接原服、自研服或浏览器，不能据此认定双端实玩、重登或视觉验收通过。

## 自疗写入和回执

[自疗会话](../../../gateway/skill_session.py)仅允许已完整同步、已学 5 级的技能 6 对本人施放。要求存活、至少 70 MP、没有冲突操作且共享冷却已到期。仍由现有 [GameClient](../../../gateway/client.py) 私下附加本连接身份。HTTP 字段、原版请求和回包保持不变。

- 旧实现排队前就开始观察属性、施放回复和冷却时间。现先在请求锁下保留请求编号和忙态，等连接写入锁可用，再核对原连接、地图、入图代次、角色、技能、生命、MP、冷却和冲突操作。此时才记录收包序号及开始时间，建立待确认操作。之前的 99 和 HP、MP 更新均不能确认本次施放。
- 写前失效或取消不消耗本地冷却、不发包、不主动断开。该请求编号在本次入图中保留，不能重发。写入已开始但结果不明时沿用原有恢复流程。实际写入后，同一待确认操作需要匹配的 99 成功结果和本人 HP、MP 的权威更新。满血时 HP 可能不变。绝对属性更新单独不足以证明扣魔或治疗量。
- 新用例使用生产连接锁。测试把请求在 1000 毫秒排队，写前注入成功回复和属性变化，在 2500 毫秒释放锁。检查确认窗口从此时开始，冷却截止 6500 毫秒。另测 69 MP、死亡、实体变化、入图代次变化、技能降级、战斗中、对话中、进入冷却、连接阶段变化、操作失效和取消排队。均无写入。

## 页面范围

|场景|本轮离线检查|仍待原服核验|
|---|---|---|
|主人火球、自疗、群体三项|读取快照和 skill_operation 的 skill_cooldown_until，用 bridgeNow 比较。截止前 1 毫秒不可选，到期即使没有新消息也刷新。换连接、旧事件和历史回执不更新当前倒计时|实际拒绝和打断、移动靶命中、与普攻切换、双端动作次数|
|群体昏迷、治疗、爆裂火焰|冻结主人和中心的坐标、目的地和移动版本。移动未决、坐标或版本变化都取消旧预览。覆盖怪物中心与自有出战宠中心。确认前再检查一次，失效后不能再点确认发出旧请求|多个目标的命中、抵挡和结束时机，实际名义回复与 HP 增量|
|宠物对怪施法|按施法宠独立冷却。剩余不足 0.1 秒时显示 0.1 秒，到期自动恢复入口。主人仍在冷却不占用宠技冷却|换宠、跨级、移动距离、手动与自动技能归属|

页面接线位于 [world-player.js](../../../web/world-player.js)，由 [skill-ui.js](../../../web/skill-ui.js) 提供 ownerSkillCooldown.sync、event 和 reason。计时器只刷新可用性和提示，不代替网关判断，不触发施放或补写 HP、MP。普通攻击和宠技不使用主人共享时钟。群体位置检查针对从预览到点击确认这段时间。没有增加 HTTP 位置字段，网关仍按收到意图时的状态与写入锁内状态复核。中心在传输期间已移动且重新站稳的情形仍受现有协议限制。

## 复验

```sh
PYTHONPATH=tests/unit python3 -B -m unittest test_phase8_selfheal test_selfheal_session test_skill_intent test_fireball_session test_area_damage_session test_area_heal_session test_area_stun_session test_pet_heal_session test_pet_target_session
for test in phase8_skills skill_ui selfheal_ui fireball_ui area_stun_ui area_heal_ui area_damage_ui pet_target_ui target_skill_family_ui quickbar_integration pet_target_quickbar
do
  node "tests/js/test_${test}.js" || exit 1
done
```

Python 460 项与 Node 11 个脚本通过。新增[排队回归](../../../tests/unit/test_phase8_selfheal.py)和[页面合成回归](../../../tests/js/test_phase8_skills.js)。后者跨面板使用同一时钟，覆盖 3 类群体技能各 4 种预览作废情况。学习、升级、快捷栏实际施放与独立重登仍需按适用角色另记，不外推到未核实的技能或等级。
