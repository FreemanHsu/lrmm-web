# T826 · 319/201 升级正常页离线检查扩展

2026-12-09，指定基线 `40b516e0`；T823模型 `514be713` / T824 UI `40b516e0` 已由root集成。共享主库定界编写，仅修改 `tests/browser/test_equipment_enchant_offline.py`、本记录和 `var/t826-review`。无子工作树、无提交。root同时负责session/shop/GamePlay公共反馈；本任务不改生产文件。

## 玩家流程与证据边界

保留T797/T812原49组，通过原 `offline_page.run_page`、正式背包select/预览/确认/取消、`LiveConnection.sync/event` 和正常dispatcher扩展319；没有第二套驱动或生产事件替身。种子新增合成319槽14×2及201槽15附加1/1，生产 `enchant_capabilities()` 提供七字段profile；原875/311/201/5910四源及已有断言保留。

新增正常选择检查包括：319目标列表仅接纳适配1/1的201、预览1/1→1/2及消耗1件、保留/清除/永久销毁风险且不猜概率；换311时清除不兼容目标/预览，取消零POST。正常reconnecting phase沿生产handler触发clear，同epoch完整同步不能复活旧选择，但玩家可重新选择并预览。

四分支分别执行正常双击确认、唯一六字段POST、完整两源前像且无乐观修改。材料85+C4仍pending，目标85只投影资产，不自行生成终态；当前明确三证operation后核完整材料/目标后像：成功1/2、失败保留1/1、销毁为空、result4清0/0。专属面板与共享背包均核实际结果；成功等级2由专属面板显示。迟到pending HTTP不得回写终态或重发。每种结果之后重新选择319，只有失败保留的1/1仍可选；清0/0后可明确选择875普通附加属性入口，不能自动重升。

另补319未决记录的新epoch只读history；旧HTTP、旧epoch和旧stream的result4不得清除新会话装备或补确认。截图输出新增预览及四结果五张；全部authority和资产仍为合成，刷新仅计数，没有实际网络恢复。

预期检查总数 **91组（原49＋新增42）**、11个合成POST；这是静态推算，尚无本任务Chrome运行结果。旧875/311遇result4的纯/UI专项隔离证据复用T823/T824，本驱动没有额外扩成两条旧材料异常流程。没有新增随机取样、概率、其他等级/材料/5910升级。

## 静态检查与交付

- Python `ast.parse`、`compile`：通过，不导入或执行驱动。
- 提取SETUP和evaluate/check表达式，对92段内嵌JS执行 `node --check`：通过；f-string用合成局部值展开，只检查语法，不执行JS。
- 四个未独立展开的调用点为 `check(js)`、`page.evaluate(SETUP, state)` 和两个循环构造的 `__seedEnchant(epoch)`；SETUP本身已单独检查，两个循环中的静态拼接均由Python语法覆盖。
- 限定文件 `git diff --check`：通过。

记录 `var/t826-review/syntax-check.json`，补丁 `var/t826-review/t826.patch`。未执行Chrome、网络/API/SQL、凭据读取、配置修改、缓存生成或游戏操作。未启动任何长驻资源。

root待公共生产修改稳定后，沿原CLI与前缀运行到新的专用目录：

```sh
python3 tests/browser/test_equipment_enchant_offline.py --output var/t797-enchant-browser-t826-01
```

若此目录已有，使用同前缀的新后缀，不覆盖已有证据。原harness仅允许当前静态GET并阻断其它传输，保存实际源hash、截图、错误与清理结果。只有root取得passed、源稳定、阻断/页面错误为空后才记录本批正常Chrome证据。实际319购买/消费、四种随机结果、拒绝、恢复/重登/保存和Windows仍独立待验，不能由合成结果替代。

本任务交付后停止；由root统一审查、执行和里程碑归档。

## root正常浏览器验收

Chrome159.0.8154.58实际运行91组通过、11合成POST、零blocked/errors/forbidden，源hash稳定；浏览器及静态服务均关闭。root目检result4截图，显示材料消耗、附加属性清除及装备保留。报告/截图已归档docs/evidence/t826-option-browser。这是正常生产页面+合成权威事件离线检查，不是真实随机结果。
