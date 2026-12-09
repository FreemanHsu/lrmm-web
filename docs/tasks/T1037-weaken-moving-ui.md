# T1037 · 技能9移动怪的有限UI适配

2026-12-10。独立工作树 `/Users/jun/.codex/worktrees/t1037/lrmm-web`，分支 `codex/t1037-weaken-moving-ui`，基线 `544116fa`。依据root批准的 `/private/tmp/t1034-moving-weaken-contract.md`；当前子任务只交付UI与相关离线JS测试，后端、正常浏览器和实服由root负责。无适用AGENTS.md。

## 实现范围

仅产品文件 `web/monster-stun-ui.js`；沿共享固定4/9/10工厂，在skill9分支新增当前目标报告合法性检查：C必须是合法0..255整数坐标，存在T时也必须合法，有deadline不得缺T，motion_revision必须是0..MAX_SAFE_INTEGER安全整数（拒bool/缺失/负值/浮点/超界），静止与移动目标均要求revision。复用现有技能5报告形状语义，不复制其伤害/HP证据。

9新增“主人权威静止、目标移动”的选择范围，按当前主人报告C与怪物报告C核8格；目标T、显示插值或时间不授予范围。主人和目标同时运动明确拒绝，不进入主人包络。静止目标仍走既有主人静止或T970运动包络分支，4/10仍要求静止怪物，三个技能原MP/技能等级/目标生命/配置/共享互斥门均保留。

9预览存独立 `targetMotionRevision`，位置戳也含该值。paint/confirm重新核预览与当前revision/身份/位置/连接一致，因此即使同值78或ABA最终C/T/deadline相同，也会撤销未发选择；同值6E沿投影revision同样生效。组件不自造事件计数，消费现有权威entity.motion_revision。确认体只用预览冻结值：

```json
{"epoch":3,"request_id":"explicit-intent","expected":{"skill":9,"level":1,"mp":140,"target_motion_revision":7},"target":{"key":"4:17","resource":208,"entry_generation":7}}
```

数值为形状示例，不是当前实服前态。9的expected严格四字段；4/10保持skill/level/mp三字段；target仍原三字段，未扩原98或receipt字段。正文提示：“按当前报告位置发起请求，服务器最终判定距离、施放结果与扣费。”

写后flight/receipt及sameIntent保持原身份、epoch、level、MP/cost归属；不加入目标运动版本匹配，不因后来位置/版本变化清掉flight。终态先于HTTP、旧stream/epoch和迟HTTP的保护保持。没有读取普通移动控制组作为技能目标，没有Stop怪物、自动重试、HPMP本地投影或新驱动。

## 测试与结果

全部仅Node合成DOM/权威事件投影夹具/模拟transport；独占日志 `var/t1037/`。未运行浏览器、网络、HTTP服务器、SQL、实服、共享服务或缓存构建，也未因缺共享缓存报产品回归。

- `node tests/js/test_owner_weaken_ui.js`：19组，通过。新增移动目标C边界8/9、T不能替代C、完整四字段及冻结revision、严格revision/坐标、同时运动拒绝、不使用控制组、同值78/ABA/6E撤销、观察-only字段不撤销、写后运动/同代死亡保留flight、SSE先HTTP、旧stream迟HTTP不恢复新上下文。
- `node tests/js/test_owner_motion_ui.js`：20组，通过。既有11组保留；新增4/9/10静止目标下T970主人运动分支与原请求字段、4/10移动目标拒绝、9新增范围、9同时运动拒绝，以及实际normal dispatcher先投影entity新revision再撤销预览。
- `node tests/js/test_monster_stun_ui.js`：31组，通过。
- `node tests/js/test_monster_stun_integration.js`：6组，通过。
- `node tests/js/test_owner_bind_ui.js`：10组，通过。
- `node tests/js/test_target_skill_family_ui.js`：53组，通过，逐级验证原4/8/9/10配置、精确body和收据保护。
- `node tests/js/test_owner_motion_envelope.js`：30共享向量及严格输入、计分反例、结果隔离通过。
- `node tests/js/test_quickbar_integration.js`：现有guarded零POST选择、首槽及21当前等级技能族入口通过。
- `git diff --check`通过。

必要相关fixture仅两处：`test_monster_stun_integration.js`的公共monster夹具增加motion_revision=0；`test_target_skill_family_ui.js`的entity增加revision及skill9精确expected增加新字段。未改旧4/10 expected、公共页面/后端/播放器/导航/缓存/CURRENT/CONTRACTS/FEATURES或默认测试脚本。

## 验收边界

same78/ABA/same6E用已投影entity revision的合成事件验证UI撤销，不冒称真实原78/6E网络回放。没有验证新后端Connection写锁窗口或真实移动怪施放；这些由后端任务和root分别验收。实际浏览器正常面板/快捷栏、与新后端合并后的四字段兼容、实服结果仍待root。原服务器最终距离/射线/关系裁决与已知未观察排队运动局限沿T1034，不承诺请求会成功。
