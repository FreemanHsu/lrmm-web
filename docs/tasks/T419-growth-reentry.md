# T419 成长保存、正常力量分配与必要重登

基线 db506d7；仅新增本工具、离线 unit、本文。root 独占实服/SQL/凭据/进程/cache 操作；子 agent 不访问18800。专用角色 **1707120702 slot2** 已存在，不发送05；旧两角色完整02保护。T415 原 failed 报告不修改，SHA256 `f48a431c4a6c76d6d067cca9a6a82afeeb26750449bb4d3cb9ad031e19accdb8`。

每次调用仅一会话，100秒业务预算、900次检查，异常另给35秒/8次检查正常同属退出。独占租约、fresh offline/close、root PID/cwd/loaded commit证明、冻结源码、真实HTTP静态body SHA、截图和全部公共资产沿既有helper。任何失败发送不自动重试；未知结果只清理，不自动开始第二会话。不存在战斗、移动、学习、SP分配、资产操作、SQL、创建或恢复API权限。

`--mode allocate`：正常登录/02选择现有slot2，必须lv6；旧两角色完整02逐字段不变。完整ready、实际66/4A/46及pets/skills/quests屏障后，将level6/free25/stats/GP12000/SP5和全部空资产与T415 `allocation_before`比对。实际本次cell/entity/budget另存，不拿旧player.cell当保存坐标。Y打开正式角色面板，力量预览→取消，核零请求/零BB；再次预览→唯一confirm，POST exact expected与冻结当前前像一致。仅真实BC、唯一BB、当前同request唯一confirmed receipt和正常UI收据同时成立才通过。实际stats以服务器为准，不假定只+1。无关资产/独立B6/B8/归属变更停止正常清理；完整before/after、可见实体（过滤他人姓名）留档。

`--mode reentry`：root另行fresh检查后调用，提供第一次成功报告路径及SHA。必须已完成正常退出、真实BB/BC和25→24收据；否则拒绝启动。只login/select/Y role/logout，以本次实际level/free24/stats/GP/SP/全部资产核第一次after_public保存。跨会话不要求动态entity_id/budget/时间字段/旧cell相等；保留实际值。绝不再次加点。报告保留明确本次epoch与来源epoch，不将第二次66冒充第一次ACK。

运行示例（集成后重算source digest，两次各自fresh root证明；示例不执行）：

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/check_growth_reentry.py \
  --mode allocate --exclusive-root-lease \
  --source-commit <CURRENT_FULL_COMMIT> --source-digest <CURRENT_DIGEST> \
  --loaded-gateway-commit <LOADED_FULL_COMMIT> --gateway-owner-pid <FRESH_PID> \
  --gateway-owner-cwd /Users/jun/Repos/lrmm-web \
  --expected-offline-epoch <FRESH_OFFLINE> --expected-close-epoch <FRESH_CLOSE> \
  --expected-zone-connections <CLOSED_ZONE_COUNT> --output var/t419-allocate-01

# 第二次沿同一套fresh参数，替换mode/output并添加：
# --mode reentry --output var/t419-reentry-01 \
# --allocation-report var/t419-allocate-01/report.json \
# --allocation-report-sha256 <SUCCESS_REPORT_SHA>
```

离线检查用主库venv，不运行浏览器或网关：

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest discover -s tests/unit -p test_growth_reentry_driver.py -v
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python tools/check_growth_reentry.py --help
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python tools/check_growth_reentry.py --print-source-digest
```

真实升级保存、BB结果与第二次保存仍需root执行；离线通过不声明实服完成。交付后停写；里程碑root验收/集成、归档必要var后统一核等价和独有成果再清任务树与临时分支。子任务不删除或推送。

离线结果：10项定向unit通过，覆盖完整旧02、现lv6/新cell、实际保存字段、旧epoch/身份/不全4A或46、取消和陈旧expected、唯一真实BC/BB/receipt、独立成长/资产变化、仅成功报告可重登、两模式POST/包预算、超时独立cleanup及换代零退出POST。help/digest通过；无实服或全量回归声明。
