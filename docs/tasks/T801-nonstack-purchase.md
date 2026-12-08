# T801 · 保留既有强化装备的普通非堆叠购买

2026-12-09；分派基线 `0c701d3`，隔离工作树 `/Users/jun/.codex/worktrees/t801/lrmm-web`，分支 `codex/t801-nonstack-purchase`。状态：有限实现与离线验收完成，交root集成；任务停止，不操作实服。T800运行期间主库保持冻结，本任务无主库修改。

## 规则与实现

已读CURRENT/CONTRACTS、T798任务/研究/归档、购买provider及纯模块/会话测试。复用T798 `pocket_nonstack_and_stack` 的原 `AddMyPocketItem` 窗口：`080a4054` 非堆叠跳转 `080a40df`，按0..79找首空槽后写入新记录、count1，不检查既有同ID附加字段。201原raw_max_count0/max_count1；新购买五附加字段仍严格为0。

`gateway/shop_purchase.py` 仅修改 `OrdinaryPurchase`：max_count1的既有同ID完整单件可携带非零附加字段；count仍必须1。已有记录深拷贝保留，完整槽集合及item/count/option/option_level/synergy/synergy_level必须保持，slot由规范key/record校验保护；同ID旧duration仅允许不高于请求前值，无关旧物品保持既有时效策略。新记录所有字段严格匹配，包括duration0。堆叠同ID必须普通零字段、容量/首合适堆规则不变。旧 `BuyOne806` 类及公共形状未改。

共享会话、provider、UI、协议、穿戴权限均未修改；85/BE写后屏障、精确后像、双证、终态锁存和未知恢复沿用。购买资格不授权穿戴：201 require_level12/equip_type4及当前type0角色mask保持，wear provider仍无201。

## 验证

新增 `tests/unit/test_nonstack_purchase.py` 11项纯模型/生产会话合成检查：强化201与新零201两种回执顺序；旧duration递减；所有旧稳定字段及partial后变更冲突；新记录字段/漏槽/移槽/多槽/错空槽/覆盖旧槽拒绝；错85槽与旧RX屏障不能补证；非法count/quantity和满袋拒绝；875每个非零附加字段仍拒绝；clone隔离与穿戴资格；正常API唯一9D、重复ID不重发；恢复保留unconfirmed，不从新会话倒填确认。

使用主库现有venv，在隔离树执行：

```sh
PYTHONPATH=tests/unit /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest test_nonstack_purchase test_ordinary_purchase test_ordinary_purchase_session test_shop_purchase test_shop_purchase_session test_shop_purchase_profile test_enchant_purchase test_equipment_profiles
```

结果：98 tests / 0.366s，OK、无skip。新增11项也单独通过；`git diff --check`通过。覆盖旧806公开窗口、原堆叠行为与现有会话写前/写后保护。无独有var产物，必要复现材料均已提交测试与本记录。

root审查 `51b66776` 后追加有限收紧：同ID旧非堆叠记录的duration超过请求前值视为conflict。新增一项检查覆盖新增记录前、出现后和已收partial三阶段；原保持/递减成功检查继续通过。相同命令复跑99 tests / 0.371s，OK、无skip；`git diff --check`通过。未扩大无关旧物品规则，未执行全套或实服。

## 边界

这是已知原规则的有限离线修复，不声称新实服购买、随机结果、序列持久化或恢复资产验收；真实流程由root单独执行。没有游戏、SQL、Chrome、网络、凭据、进程、账号、配置或缓存操作，无全物品审计/重构。root在T800实服操作结束后再集成与安排后续实际流程。

root集成：51b66776→6c19a89、ad66f116→254ead6，两个完整binary diff逐字相等；主库99 tests/0.408s无skip。已有限离线验收。任务树无独有var、全部成果已保存，bundle核验后清理树/分支/附件；见t800-milestone-cleanup。
