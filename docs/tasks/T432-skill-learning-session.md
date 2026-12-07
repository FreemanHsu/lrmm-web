# T432 正常NPC267回避术学习会话

基线 `a4b20922f39cf99cb58258297c34422699aee469`，仅新增会话、独立合成测试及本任务单。复用T418/T420/T421原菜单、可信3000GP/0SP配置及纯意图，不重复原件研究。没有实服、SQL、登录、凭据、真实journal、缓存、进程或主库修改。

`SkillLearningSession(SkillAllocationSession)`沿init/reset/invalidate/check_shop_purchase_idle生命周期接入。内部profile默认None；candidate只有完整当前角色/物品/宠物/技能与GP/SP、当前057实际可见kind5/resource267/index0..63、原距离门禁和共享空闲时出现。费用完全来自内部provider；API精确接受candidate除cost加request_id，拒绝客户端profile/费用/任意choice。

菜单证据由同epoch/client/world/zone/entry/flow与同NPC对象和cell的实际DialogSession pending→received对建立：1→53→72→82→121连续，每一步校验requested_revision/当前revision。历史requests不能倒推链；跳页、202否、关闭、换NPC/flow/entry清除候选。当前原A7须唯一201，普通201仍由root policy拒绝；专用action只创建一次原DialogSession.request并通过真实Connection锁guard发送A6(index,201)。预览与取消不发送。

锁内重新核完整前像、可信配置、菜单、NPC与当前RX floor；使用skill_rx_seq，不使用毫秒。46（包括0SP同值）、BE及49完全匹配且本次当前A7 received/closed都已到才confirmed。A7文字不作为经济成功或拒绝；四证24种顺序均支持。纯经济模型先confirmed时，会话仍pending，并继续核资产连续性直到A7。真实BC/BD的角色和宠物属性按既有重演接受；独立技能/成长、资产变化或消费回滚冲突。49末尾未定义字节不公开。

发送与结果分别3秒期限，timeout/取消/失联保持unconfirmed，不重发/退款/猜拒绝。收据先于迟drain异常的confirmed保持。256当前entry请求不逐出，同ID同语义返回原收据（包括仍同角色/同epoch但已进入reconnecting的不明收据），异语义拒绝；新entry不能重用最近历史ID。历史按已选slot+角色name/type隔离，重入只读prior_session，不自动发送。生命周期撤销即时封存当前收据；旧timer、guard及drain回调只封自己的记录，不能发布或abort替换后的世界。

## root接线

1. Standalone继承链将SkillAllocationSession换为SkillLearningSession；可信`_skill_learning_profile(1)`提供T420配置，其他None。
2. `publish_dialog(result=None)`每次调用`observe_skill_learning_dialog(result)`，包括普通菜单pending/received、close及expire；正常NPC267安全choices仅53/72/82/121/202。201只能经学习API。
3. `on_packet`成功被动投影后调用`observe_skill_learning(body,self.skill_rx_seq)`，再`check_skill_learning_continuity()`。仍保留原49完整解析、当前完整技能上下文与权威append；畸形/提前返回沿root既有resync撤销生命周期。测试重复49仅直接验证适配器幂等，不扩大原被动投影对重复49的保守重同步策略。
4. state顶层`skill_learning=self.skill_learning_view()`；API `/api/skills/learn`调用`skill_learning_action(obj)`。SSE为`skill_learning {state:{candidate,operation}}`，在adapter内去重；非pending的每包hook仍重算候选，金币/SP/ready变化可更新界面。初始不完整context/快照返回candidate=null，不额外自动操作。
5. 当前共享`check_shop_idle`链自然包含新预约；正常UI只用返回cost显示并回显expected，不预测资产。

## 离线验证与边界

`/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p 'test_skill*.py' -q`：186项通过（含本任务43项），1.661秒。新会话测试使用生产Standalone菜单、被动包投影、真实Connection加密写锁与合成writer；新增适配器仅补root尚未集成的MRO/profile/publish/packet/policy接线，不连接网络。全部四证明24种顺序通过真实b0/66完整入图生命周期复建；覆盖缺A7/缺零费用46/仅A7、普通201拒绝、跳页/202/关闭、严格schema/重复ID/数量上限、锁内费用/前像/位置重验、RX floor、跨资产冲突、合法角色/宠BC/BD、取消超时、旧世界/owner/zone与历史隔离。

实际NPC多菜单、真实扣GP/学习49、SP分配、断线及重登保存尚未由本子任务验收，root独占实服并统一完成。离线通过不等于实服完整复现。没有var独有必要产物；测试临时材料仅TemporaryDirectory并自动清理。交付提交后停止写入；里程碑清理由root核停止使用、实际集成等价与干净/无独有成果后进行，保留活跃与待验收任务树。

相邻NPC回归 `-m unittest discover -s tests/unit -p 'test_npc*.py' -q`：79项通过，3.635秒。最终仅三个约定新增文件；没有ignored/untracked独有产物（除本次待提交三文件），差异空白检查通过。
