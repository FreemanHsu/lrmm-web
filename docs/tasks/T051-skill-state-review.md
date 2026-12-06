# T051 · 技能状态与入图屏障独立复核

日期：2026-12-06。基线 HEAD `a40d11ce87f59a89d240f4c61137f8fb931a123e`；实际审阅对象为未提交的 T048/T050 集成工作树，包含复核期间主 agent 补入的恢复锁存修复。本任务只写本报告，没有修改 production、测试或 T049 文件。

结论：**最终工作树在本次静态与纯离线复核范围内未发现剩余阻断项。** 初始实现存在恢复后缓冲技能包重新置完整的问题，主 agent 已修复，独立复验通过。此结论不代表当前角色真实技能状态、实服入图、真实学习升级、施放或 Windows UI 已通过。

## 已修复发现：恢复期间缓冲包重新激活完整标记

初始实现的 `set_phase` 仅将 `skills_snapshot_complete` 置 false；`47/49` 清技能列表并 abort，但 `seen` 中仍有原来的 `4A/46`。后续同 client 缓冲 `46` 会根据旧 `seen` 重建 complete，列表甚至仍为空。若尚未 loaded，随后缓冲的 `68` 与其它 REQUIRED 段还可能满足旧入图屏障。abort 本身不是“以后绝不交付已缓冲数据”的证明。

这是初始工作树的代码路径发现；主 agent 同时独立定位并修改了该问题。本复核的补充执行开始时已加载修复版本，因此不把补充执行输出伪称为修复前实测失败。

最终修复：所有非 online `set_phase` 都置 `skill_change_resync=True`；`47/49` 另外清除 `seen` 的 `4A/46` 并清空技能字段。锁存期间 `4A/46/47/49` 仅产生不含 payload 的 `skills_ignored` 元数据，不解析、不计屏障、不改变技能状态；只有新 `66` 解锁并从空状态重建。普通库存不明、主动 resync 等恢复原因也覆盖，避免只修技能变化分支。

复验结果：`47 → 缓冲46 → 剩余入图段` 全程保持 reconnecting、ready=false、complete=false，mock send 列表为空；普通 `set_phase('reconnecting') → 缓冲46` 也保持 complete=false。正式测试已覆盖 47、49、缓冲 4A/46、新 66 解锁，以及非 online 恢复后旧包不得复活标记。

## 逐项审阅结论

|检查|证据与结果|
|---|---|
|完整入图屏障|`standalone.py:on_packet` 先严格解析 4A/46，再加入 seen。`skills_snapshot_complete` 同时要求两段；ready/69 还要求完整宠物快照、全部 REQUIRED、出战槽和地图资源。两种技能段顺序、零技能均有离线覆盖；仅收到一段不能发送 69。|
|错误原子性|`skills.py` 先遍历验证所有记录才返回列表，严格长度、计数、ID 1..31、不重复、等级 0..9；保留 level0 和 u16 投入点，不据此推断可施放。畸形 4A/46 在 world、seen、事件变更之前抛 ValueError；run_session 既有异常路径关闭并重同步。|
|旧 epoch / stream 隔离|新 66 清 seen/技能字段并在已有 world 时换 epoch；新 run_session 清 world；packet 回调受当前 client 身份检查。前端 `LiveConnection.event` 对技能事件要求 epoch 精确相等，并先校验 generation/流有效性；GameplayUI 再检查 epoch。测试拒绝旧 epoch、未来 epoch 和旧 stream 技能事件。|
|非 online 失效|`set_phase` 立即清 ready、完整标记并锁存技能输入；前端 phase 清 GameplayUI world，SkillPanel 仅在 ready 且 complete 时显示列表和点数。新66才解锁。初始 entering/transitioning 的完整同步仍允许在66后收集两段，完成前不显示可用列表。|
|未实现变化|47/49 不尝试复用4A parser、不保留旧可用列表，触发重同步且不发送48/98。锁存后的重复变化包不会重新 abort 或重新激活技能。|
|4A 尾部不暴露|codec 只返回 skill/level/allocated_sp；4A分支不落入 initial_sections；capture_packets白名单没有4A；事件使用深拷贝结构化字段。补充检查确认历史尾标记不在 state 或事件日志。|
|MP 权威投影|初始 MP 来自66的 stats[11]；BD角色index11在网关与 GameplayUI 更新同一权威数组；BC03完整stats经 player_stats 替换；SkillPanel只读取stats[11]，没有估算耗蓝/回蓝。技能点来自46，与属性点free_points分开。|
|快捷键与只读边界|I键忽略 repeat、Ctrl/Meta/Alt、IME composing，以及 input/textarea/select/contenteditable 祖先；按钮与I只开关面板。名称/说明使用textContent，未解释原文@或HTML。代码没有技能HTTP请求、拖放绑定、学习或施放入口。|

## 实际运行的离线检查

```sh
python3 -B -m unittest discover -s tests/unit -p 'test_skill*.py' -v
node tests/js/test_skill_ui.js
node tests/js/test_live_connection.js
node tests/js/test_equipment_ui.js
git diff --check
```

结果：21项 Python 技能测试通过；上述3个 JS 检查均通过；diff whitespace 检查通过。默认全量检查由主 agent 负责，本报告不代替其记录。

补充纯离线 Python 检查复用 `SkillSessionTests.asyncSetUp` 的临时目录、历史 fixture 和 mock send/abort：打开 capture_packets，输入4A/46，检查公开state与事件日志无历史尾标记；将历史4A最后一项ID改为首项ID，确认ValueError且world/seen/事件数量不变；重连后输入旧46，确认complete仍false。首次补充脚本误将动态 `state.bridge_ms` 纳入前后全量相等比较，导致脚本自身断言失败；改为比较world/seen/事件数量后通过，没有因此修改产品代码。

## 可复验工作树指纹

以下为最终独立测试时 SHA256；若主 agent 后续再改这些文件，应按新指纹重新判断覆盖范围。

|文件|SHA256|
|---|---|
|gateway/skills.py|`c5f01b4480c3c4b9a7cad0ae8605f318c5ea268ac06a6bc7712bb34ef5ca7955`|
|gateway/standalone.py|`82396b3451f0fc3382e7998c93d784f714b47579e3d1218d8db9761432d8ee06`|
|tests/unit/test_skill_session.py|`70aa6f6b0e45915b354fbb5f4e8364790ee18193f04a681d356f82ca1041e774`|
|tests/unit/test_skills.py|`fe24b5f16c7ce04bcd857b5a58beb07eaaf8b17c87687b30d0937d88646b9a81`|
|web/skill-ui.js|`2da08315f413a1019dab70e2da54bd3100b689bcc52c9cb4afbae6d0dded5396`|
|web/gameplay-ui.js|`5129ba3fbd5ea975f838190ead29d79986a80402adb93415698b9a07d5e927e8`|
|web/live-connection.js|`d264c571792abfd3a11d5866763289c1b2c1100bfca7f91699a60eac85f48396`|
|tests/js/test_skill_ui.js|`0944ada9f1b23274332b7b6c2cd9d41da64f3dc10c5f4f2b67b2a3a92b839b42`|

## 验证边界

已阅读 CURRENT、CONTRACTS、skill-basics 及指定代码/测试；另检查 client 的串行接收/关闭路径、Bridge 的日志/SSE输出，以及技能脚本加载和按钮接入。未修改或复审尚在交付中的 T049 目录构建内容。

没有实服连接、网络请求、SQL、重启、真实发包或资产操作。JS 使用 Node DOM stub：可证明路由、字面文本及快捷键过滤分支，不能证明真实浏览器布局、输入法所有行为、原版窗口像素/字体或 Windows 快捷栏语义。历史18项/90点只用于 fixture 验证，未宣称当前八宠角色仍是该技能状态。宠物技能、学习升级、任何98施放、效果动画与真实冷却/耗蓝仍在本次范围之外。
