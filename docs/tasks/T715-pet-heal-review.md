# T715 指定自有出战宠治愈有限独立复核

2026-12-08。独立只读审查 T712 `efb1113f62076e497c6ddd282672ce5c6ba554a4`、T714 `874d16c774e52dc0f39aed7a321f5fc805f48201`，以及主库已集成的 T711 pure、GameClient sender 与 root 公共接线。仅本报告可写；没有生产/测试修改、Git提交、浏览器、网络、SQL、实服或服务进程操作。不读取 var/账号缓存。结论限定代码审查和合成离线测试，不能标实服通过或完整验收。

## 结论与发现

固定 T712/T714 未发现可复现的服务器归属、资产确认、重发或跨会话中断缺陷。不同 actor 三证、当前目标代际/生命、实际写锁、共享锁、未知恢复与原自疗/效果分派满足本轮有限契约。root 公共 UI 接线初稿发现两处低风险可用性遗漏，已即时报告 root：

1. `web/world-player.js` 的 `worldPreview.selfEvasionGate` 未检查 `petHealUI.busy`。复现：选中宠疗预览，再选择自用效果；两种预览共存后宠疗被效果 busy 阻塞，效果提交又被公共 beforePost 宠疗锁挡住，需手动取消。服务端和 beforePost 阻止实际并发发送，因此不是越权或资产缺陷。应在自用效果门禁中检查其他面板的宠疗 busy，不能调用自己的 gate 形成递归。
2. `web/gameplay-ui.js` 构造 `SkillPanel` 的 `onClose` 只取消技能加点和自用效果。复现：选中宠疗预览，再用 I/关闭技能面板；隐藏的宠疗 preview 继续持有 busy，移动等被挡。应一并调用 `petHealUI.cancel()`；此方法只清预览，已发送 flight 仍持锁，不能撤销实际施放。

此处审查的是 root 正在接线的公共文件，不归因于固定 T712/T714 交付。修复状态及集成补查见文末。

## 不变量复核

- **不同 actor 三证**：`gateway/pet_heal_intent.py` 的 `observe_owner_stats/observe_pet_stats/observe_alarm` 分别限制主人 index11、匹配 slot+generation 的宠物 index10，以及 caster3/skill6/slot/owner 的99。owner MP 必须前像减70；主人HP、宠物MP不补证；同值宠物HP有效；共享单调RX屏障防止同seq跨通道凑证。没有own9A依赖。
- **生命周期先于证据**：T712 `pet_heal_session.py:348` 后的 owner before/after 钩子先核上下文、容器序列和目标存活/maxHP/代际，再解析BC/BD与交 pure。53/8E/8F/67、6E死亡、HP0、同slot同resource新generation均不能把新快照当旧ACK；包末连续性补捉资产、技能和位置变化。HP0作为纯协议合法数值不等于session开放死亡目标。
- **实际写入与共享锁**：`cast_pet_heal` 持有公共request_lock，复用唯一skill_intent、ID字典、256上限和冷却。T712 `:257` guard 在真正Connection锁内重验当前client/world/zone/epoch、owner_context、entry_generation、完整资产/角色/技能/目标和静止距离，再重建RX屏障。`client.py` 私有sender冻结zone+identity；`Connection.send` 先guard、后帧封装及writer.write，中间没有await。guard失败零帧；身份尾部不进入公共请求/收据。
- **拒绝与恢复**：2/4/6在未见成功时可rejected释放；成功后再拒绝为conflict。0/14及未核目标拒绝、partial、超时、异常/取消均保守未知恢复，不退款、不重发。目标资源限制和射线仍服务器权威，T713只证明当前配置行，不证明运行内存或实际施放。
- **旧异步工作**：operation指针、上下文和entry_generation共同约束旧sender/计时器；恢复仅中断仍归属的旧zone，不影响新client/world/epoch。已confirmed不被迟到drain错误降级；新快照仅显示prior_session历史，不补旧三证。
- **界面收据**：固定T714以epoch/stream/world/map/player.entity_id和目标代际绑定选择，HTTP成功不充当ACK，SSE/快照需匹配当前请求与前像。unknown/partial至多一次只读refresh，旧HTTP/旧流/旧终态不改新操作；未决不会因clear或取消而重发。原技能在无pet_heal active时沿super分派，ID跨kind重用被拒。

保守支持边界：自然MP恢复夹在前像与扣费之间可能导致实际成功仍未确认；非目标宠物生命周期或其他资产/属性漂移可使当前窗口conflict。这是当前固定契约的安全收束，不据此放宽确认或把未知目标规则泛化。

## 有限离线验证

使用已有标准测试、合成数据/fake writer，禁写Python字节码。没有运行全默认或重新做原版研究。

```sh
# 固定T712工作树
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest discover -s tests/unit -p test_pet_heal_session.py
# 固定T714工作树
node tests/js/test_pet_heal_ui.js
# 主库实际private sender专项
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests/unit -p test_pet_heal_client.py
```

结果：T712 130/130（43宠疗session + 87原自疗/自用效果兼容）、T714 20/20、主库client 3/3，共153通过。session tests的真实Connection锁使用合成writer；client专项显式mock Connection.open及账号provider，两个自有client身份隔离是合成实例，不是双账号实服。测试临时fixture自动清理，无独有var产物。

## 集成补查与停止点

root 已修复上述两点；独立只读确认 `world-player.js:369` 在 selfEvasionGate 首先检查 petHealUI.busy，`gameplay-ui.js:11` 的 SkillPanel.onClose 追加 petHealUI.cancel。取消不清flight的语义沿固定T714已审实现；本轮没有浏览器点击验证。

实际主库接线补查：`standalone.py:228` 在OwnerPetSession成功投影、context仍当前且序列相同后，先调用pet-heal observer；主人BD03/BC03仍走原stats观察器，99仍走统一alarm，`:698`包末包含pet-heal continuity。`:67`继承、`:164`可信provider、state capability与`:1075`HTTP route均已接入。正常页面创建实例、同流sync/event、beforePost和其他操作互锁、关闭取消已检查；没有新增raw/身份HTTP接口。

因主库从测试适配钩子变为生产实际钩子，有限重跑主库同一 `test_pet_heal_session.py`：130/130通过，测试 `WIRED=True`，不再补observer/包末适配。此复验只覆盖必要集成差异，不能与首次130项重复计为新增功能覆盖。

补查时主库HEAD为 `f24dc57dc6b21234cc6a1637456ba2a0dcc63932`，公共接线尚在root工作区；审查文件SHA256为：

|文件|SHA256|
|---|---|
|gateway/standalone.py|b35ab8cc8513c9c223d1b9d3ad91ad029a3b2d174801723178f7792c5ed34f39|
|gateway/client.py|53ba171db367930405e68fda334dde81dcffc574063bd6e5bf78cfd1b6b01d1c|
|gateway/pet_heal_session.py|d024b5317f7e1f40e6e0b7da10f60259d4b3fb3b755d687c27f551ae51506c29|
|web/world-player.js|3c323635857e6f9de614d98b2120dd951f3a547490d5188fec3b06445252d96b|
|web/gameplay-ui.js|3ff19adfc7120e7ca3a6a659f5d286ddf772d846c9542366acb10b42fc213abf|
|web/pet-heal-ui.js|de6874c6c8dec4de3d21fad62c59450588eb393b4cae91858f91ccc98d80df02|

本有限复核完成，无未关闭的阻断发现。真实正常入口、施放/扣费/HP/99、异常拒绝与断线恢复、资产保存和Windows表现均仍为root的验收欠项。交付本报告后停止，待root验收；无任务分支、服务或独有var需清理，不触发重新全量研究或新的实服驱动。
