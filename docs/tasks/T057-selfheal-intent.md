# T057 · 固定自疗纯确认状态机

2026-12-07；实现基线 `0f9a1c6`；有限交付，待主 agent 验收。仅修改 `gateway/skill_intent.py`、`tests/unit/test_skill_intent.py` 与本任务单，未提交；无网络、SQL、实服、资产操作。

## 已交付

`SelfHeal(request_id, entity_id, barrier)` 从 `pending` 开始。`observe_stats(values, seq)` 接受 dict 中严格整数 index0..13 与 u16 绝对值，原子验证后只累计 HP10/MP11 是否观察到，不保存或修改属性值。`observe_alarm(parsed99, seq)` 接受 T054 `skill_alarm` 的字段，并严格复验其整数类型和范围；只关联 caster3/target3/当前 entity/skill6 的99。

两种观察均忽略 `seq <= barrier`；序号必须为非负严格整数。屏障后回调顺序不限，不额外要求逐次递增，因此 BC 与99反向回调仍可确认。旧序号的载荷不参与验证或观察。初始 entity 只接受0..1023，barrier 为非负严格整数。终态优先锁存，迟到事件（包括畸形输入与finish）均返回原终态且不修改公开证据。

确认规则沿 T053：匹配99 result1，加本窗口HP及MP两项观察才 `confirmed`，允许同值、任意HP/MP绝对值，不依赖9A、99 value或恰好扣70MP。仅有部分证据仍pending。匹配2/4/6直接 `rejected`，无需BD；此前已观察成功99但尚未确证时为 `conflict`；自然HP/MP先到不算冲突。所有其他u8结果直接 `unconfirmed`，保留明确原码，不推退款或免费拒绝。已经confirmed后的拒绝不改变既有终态。

`finish(status)` 仅允许 pending→`unconfirmed`/`conflict`，供超时、发送异常或外层失效使用，不可手工强制confirmed/rejected。观察返回None（pending）或终态字符串。

`public()` 为独立深拷贝，固定字段 `kind='self_heal'`、`request_id`、`skill=6`、`level=5`、`target='self'`、`status`、`hp_observed`、`mp_observed`、`success_observed`；只有观察过匹配99后加入 `raw_result`。成功后收到明确拒绝并转conflict时，raw_result保留该拒绝码，success_observed保留true。绝不投影entity、屏障、私有身份、原包、属性值或99 value；输入dict不修改、不保留引用。

## 外层职责与范围

主外层保证同一client/world/epoch、唯一pending、共享锁、256个幂等ID、严格BD/BC解析及独立权威属性更新。此类不提供transport、权限、技能等级校验、冷却、世界写入或恢复动作。外层可以给public结果追加epoch、started_ms与已审本地冷却提示。未知结果、超时或发送不明必须重入新epoch再开放意图，不能清空窗口盲重发；2/4/6拒绝只结束当前意图。旧epoch全量不得倒填旧请求成功。

## 离线验证

`python3 -B -m unittest discover -s tests/unit -p 'test_skill_intent.py' -v`：21项通过。包括三证全部6排列、所有partial排列、BC同时HP/MP与99双顺序、同值与u16端点、重复/无关属性、序号屏障、错caster/目标/技能、2/4/6及此前自然更新、partial-success后拒绝冲突、全部其余252个u8原码、四种终态迟到锁存、输入原子校验、深拷贝及公开字段白名单。

相关回归 `python3 -B -m unittest discover -s tests/unit -p 'test_skill*.py'`：62项通过（含上述21项）；`git diff --check` 无错误。共享工作树中的 `gateway/client.py` 由其他任务负责，本任务未修改。

这些是离线合成状态观察测试，不是实际98发送、真实网络确认、消耗/冷却、epoch重连、浏览器或长期部署验收。完整客户端仍未完成。
