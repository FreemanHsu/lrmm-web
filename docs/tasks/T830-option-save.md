# T830 · 319 升级结果保存核对准备

2026-12-09；root分派基线6a78632，实际T828报告冻结源0b830e8。准备完成，待root复核及唯一执行；**本任务没有SQL、网络/API、凭据读取、Chrome、游戏、进程或配置操作，无提交。** 只改 `tools/check_enchant_result_save.py`、新增 `tests/unit/test_option_upgrade_save.py`、本记录及自身 `var/t830-review`，未改冻结live驱动或生产源。

## 固定选择与兼容

复用已有保存核对工具、正常offline前后核查及精确allowlist只读执行器，增加与 `--material311` 互斥的 `--material319`。旧875/311模式的QUERY、RANDOM_QUERY、列及serial列表逐值核同，`expectation`、`random_expectation`、`matching_rows`三个旧函数AST完全相同；旧模式报告行为保留。

319单条固定SELECT **50列、6819 UTF-8 bytes**，小于12000上限；限定owner id1/order2/type0/name1707120702、唯一角色/共享仓库计数、携带GP与实际银行读数，槽12/13/14/18的唯一行数及8个数据库字段（item/count/opt/opt_level/duration/synergy/synergy_level/serial），以及201/311/319拥有者相关行数/总量。报告内容与CLI都不会插入SQL；独立 `OPTION_ALLOWED_QUERIES=(OPTION_QUERY,)`。

槽12受保护、槽13原311×1、槽14原201附加1/1，319必须正常购入首空槽18×4；若实际取得不在18明确拒绝，不扩大查询。存活201要求实际serial>0，311/319堆叠serial必须0，销毁/消耗空槽要求rows0及8字段全-1，空槽不进入positive断言。正serial列动态只含存活的12/14。

银行历史4196989900只作参考：319期望bank列为None且**不在正serial列中**，实际返回独立要求严格int且0..4200000000。输出 `selected_new_read` 单列实际银行读数、历史参考及是否相等；`complete`不冒充银行本次前后持久一致，若与历史不同仍由root判断来源。旧311历史比较行为未改。

## 报告契约与证据

直接消费T828现有report schema，不新造实服报告或新驱动。要求真实/非synthetic标记、最终已观察状态、无错误、源稳定、非fully_accepted；fresh普通前像、完整背包/空装备、GP与保护槽一致。

购买必须319×4零价、同UUID/epoch/NPC77、实际新增85与同值BE、confirmed双证收据。实际1..4次完整链逐项核对 `before_upgrade_N`、`upgrade_trial_N_full_before`、`upgrade_N_confirmed` 的全背包/GP、原前像、材料每次减1、四种精确后像、唯一请求ID、HTTP意图和三证收据。仅result2能继续，最后仍2须满四次；1/3/4立即结束，缺证/冲突/拒绝/异常来源不产出可查询期望。

raw_proofs除要求精确85/C4/BE字节和同epoch，还限定每次before→confirmed的bridge时间窗口。执行前核对同目录 `packets.ndjson` 的SHA和所有相关proof行实际属于该归档，执行后再核归档未变；不能拿别次原样85或恢复快照补证。复用已证85完整记录布局，不改变协议或随机规则。

恢复与重登必须新epoch、完整背包/GP一致、零成本账本、一次中间正常offline及最终正常offline；有限HTTP总量按T828现有约定，额外经济/银行请求拒绝。保留原报告/源文件hash核查与只执行一次SELECT、不重试。

## 离线检查与真实报告只读预检

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests/unit -p test_option_upgrade_save.py
python3 -B tools/check_enchant_result_save.py --help
git diff --check -- tools/check_enchant_result_save.py tests/unit/test_option_upgrade_save.py docs/tasks/T830-option-save.md
```

**7 tests / 0.040s / OK**。覆盖固定查询范围/尺寸/列、四分支所有允许1..4长度、仅保留续试、最后材料清空、目标销毁槽全-1、两类serial、银行严格范围、错误收据/缺原包/跨epoch/跨时间窗口、保护槽和GP变化、停止原因、重复ID、恢复/退出、归档hash/成员绑定及CLI互斥。执行器接线用全mock检查精确allowlist与银行历史仅参考，所有合成fixture只在测试内存，不输出或冒充实服报告。

获root允许后只读 `var/t828-option-upgrade-actual01/report.json` 和同目录原包：`option_expectation`及 `option_archive` 均通过。实际只一次result1：槽14附加1/1→1/2、槽18材料4→3，GP771212，最终offline445；本任务没有把原2/3/4未出现分支改为实测，也没有查询数据库。

`var/t830-review/read-only-preflight.json`记录报告/原包hash、50列期望、正serial列16/34、observed[1]/missing[2,3,4]及sql_executed=false/network_used=false。改前工具归档 `var/t830-review/check_enchant_result_save.before.py` 供旧模式核同；里程碑清理按现有规则先归档必要var材料。

root复核后唯一执行方式（本任务未执行）：

```sh
python3 -B tools/check_enchant_result_save.py --material319 \
  --setup-doc <root-known-private-setup-path> \
  --report var/t828-option-upgrade-actual01/report.json \
  --output var/t830-option-save-01.json
```

仅证明所选持久行/GP和银行新读数，不证明全库原子保存、宠物/任务/技能全部SQL、崩溃耐久、其他随机分支、真实拒绝/切点或Windows；工具准备和只读预检不等于数据库保存已验。本任务交付后停止，root保持唯一外部执行权。

## root实际只读保存核查

902191c下唯一50列SELECT通过，报告docs/evidence/t830-option-save-01.json；GP771212、目标14附加1/2、319槽18×3、保护12/311槽13及相关总量全部匹配。两个存活201 serial正数，两个堆叠serial0；新读银行4196989900与历史相同，仅作历史参考比较。console正常退出、工具/报告/raw均稳定；不是全量存档或崩溃持久性。root随后仅停止自有74196网关及隧道，五端口核空。
