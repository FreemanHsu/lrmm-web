# T852 · 4376已完成使用的有限恢复补验

状态：仅离线交付，未实服执行；共享基线eb1361968aa944015ec2f39ceb6db94a4b34b3bf。仅新增本说明及`tests/browser/test_delayed_consumable_recovery_live.py`，不提交、不改公共文件、不建worktree；没有联网、Chrome、API、凭据或服务进程操作。root审查后自行执行。

## 固定事实与范围

唯一前像为`var/t851-delayed-actual02/report.json`，SHA256 `f45732484caefd126268f92c641b6fae3dfb1db686a97fcc6ff583cfbdad9919`；原包`packets.ndjson` SHA256 `9a7e542543c8d7f465bcfd2b0dfd23f8950ca9668838945ff4f4b5490938b2e8`。固定报告同时绑定229项历史源哈希、source_commit及actual/synthetic标记；新运行另由OwnedSession冻结当前源（含本驱动），不要求当前代码假冒历史源。

actual02 epoch458已实际4376买2（100GP、槽19）、用1，receipt confirmed/source+stat双证；原报告在错误要求receipt.epoch时停止，正常offline459。公开receipt本身无epoch，本补验直接核state.epoch与唯一HTTP intent的epoch及request_id/source_slot/完整源物品。原报告及其failed状态不改。

离线预检从fresh_entry全资产推导扣100GP及槽19剩1的完整预期，核before_use两件和use_result一件；原包按epoch458及before_use至use_result桥时间窗口核唯一85精确2→1及BD03/11。44节、MP另核；历史MP已满15，仅证明消费及满值BD，不能声称实际回复20。

## 唯一流程与执行

复用OwnedSession正常页及一次性武装写、原capture白名单、截图、report及正常close；不新建transport/capture。先核固定历史证据，再正常登录slot2/1707120702并等待complete；新epoch>459，完整66与zone64/69、全部非目标资产/剩1/GP/44/MP一致。一次`/api/resync`后完整新epoch/66、同资产和仅64/69；正常截图后正常退出。fresh登录本身即原轮正常下线后的持久化补验，无再次重登。

唯一成功HTTP顺序：login → characters/select → resync → logout。没有购买、使用、移动、商店交互或其它写操作；任何84/9D/移动等zone计数均失败。原包每段记录起始字节offset、按实际epoch筛选并核66；截断offset拒绝。未知结果不重发；失败只正常close，已派发logout不再重发。源稳定和原始证据稳定在成功前复核。

root先确认唯一租约、网关及源冻结，再在有Playwright的环境执行（本任务未执行）：

```sh
python3 -B tests/browser/test_delayed_consumable_recovery_live.py --execute --gateway-pid <root-owned-pid> --output var/t852-delayed-recovery-actual01
```

必须正pid及全新var直系`t852-delayed-recovery-actual*`目录；pid仅为root声明，不替代租约证明。原capture必须存在。输出含正常背包/小地图截图、全状态快照、原历史源映射/用药双证、当前源映射与本轮原包切片/hash。不新SQL，不称serial保存、随机/未决切点、其它55项药或Windows验收。

## 已执行离线检查

`python3 -B tests/browser/test_delayed_consumable_recovery_live.py --help`通过，无Playwright导入。AST与实际固定报告/原包预检通过；在内存中构造仅64/69的恢复状态，全资产核通过。数量、GP、非目标槽、MP、84、9D、移动计数七类变异均拒绝；report/raw哈希变异拒绝；raw offset边界、旧epoch过滤和截断拒绝均通过。只读本地历史证据，没有打开浏览器或网络，不把这些检查称实服恢复成功。

交付后停止写入，root审查与执行。本补验不修改T851 helper，root独立修正其receipt epoch假设。

## Root实际验收
源217bfe6、Chrome正常页、230源码、42原包，460完整66重登/461完整66恢复，全部资产/44/MP与T851实际后态一致，4376槽19×1/GP771112。严格login/select/resync/logout且新epoch仅64/69；462正常offline、零zone。自有87347/87346已停，五端口核空，租约释放。见evidence/t852-delayed-recovery-actual01和t852-root-acceptance.json。无新增消费、无本次SQL/Windows/未决切点声称。root将历史输入路径改为已归档docs/evidence，同SHA，便于复现。
