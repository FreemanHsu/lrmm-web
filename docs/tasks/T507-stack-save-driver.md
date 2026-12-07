# T507 数量存入恢复后的固定所选存档执行器

有限离线交付，root 唯一实际操作者。基线工作树 `t507/lrmm-web` / `codex/t507-stack-save-driver` / `12fc504b95d290f03619a00c23f1fa0da3940acb`。仅新增本记录、`tools/check_storage_stack_save.py`、`tests/unit/test_storage_stack_save_driver.py`。没有 SQL、游戏、凭据、进程、实际 registry 或 cache 操作；不修改共享 helper、T505 模型、production 或历史证据。

T503 真实报告 SHA `44fbe72643578081d680f345c8f2c22fb876fb95d7cc75c0321b950e99da8a85`；独立 rootproof SHA `e0aee5e07e65acd828077156def5f5c27e72565881dbb7b602525e7f3b9f6691`。真实来源 `085ebb1106efa647b8be34a8eaf2f0f660ad535f`，一次 deposit2，124→125 单次恢复，bag2普通8115×8 / store0普通8115×2 / 总量10 / GP9000 / 库gold4200000000 / 容量60。完整 normal close125 / offline126，旧receipt仍 unconfirmed/prior_session。执行前同时核字节 pins 和单次 intent、切点、恢复、精确物品前后像、旧 receipt、完整 close/offline 语义，不能用待执行文档当实际结果。

## root 接口与只读隔离

复用 T505 固定11 SELECT、T475 参数化 ConsoleStream(credentials, remote=...) 与 run_console(..., query_plan=..., stream_factory=...)，没有重绑定旧模块全局。固定角色子查询解析 SQL 账号，预检不读账号。没有任意 SQL/账号/角色/物品/数量 CLI。每步 dispatch 前先持久 checkpoint，原数值观察先写报告再验证，serial 转为十进制字符串、保留实际可空时间戳，不保存凭据/原 console/账号键。每个成功结果后、最终 logout 后均重核 source HEAD/文件、offline 文件和 registry。

当前无 HTTP 网关，**不为 SQL 启动或登录网关**。root 提供 `--exclusive-root-lease --gateway-stopped --baseline-unchanged-attested` 声明并自行复核旧自有 PID 已停、当前网关及四条通道的五个端口；本工具不检查进程、不获得锁。完整 offline 文件必须等于 pin 的真实 T503 terminal_state（包括真实 retry1），126/close125 固定，不接受其他 epoch。文件以独立 SHA 冻结。这是历史文件证据，不能称实时 HTTP offline 采样。

执行入口才读固定 `var/starter-reward-characters/registry.json`。沿用 T477/base.persistent_epoch 的 `_validate_registry` 纯校验和126/ready要求，直接有界读取单份字节并计算SHA，避免读/哈希分离；每步还要求首次 SHA 不变，不初始化任何 store/Bridge、不写 registry、不把 registry 内容输出。源码冻结包含 registry validator 依赖、settings/standalone/session 的路径配置机制，不读取 config.local.json。文件/registry/声明不能单独排除外部操作者；root 独占仍是必要条件。

所有执行 flags 必须显式，输出为不存在的仓库 var/*.json。help/digest/preflight 不凭据、网络、registry读取或写入、不创建输出。root 集成后使用实际主库 HEAD/source digest，不用子树 HEAD；先 preflight 再去掉该旗标单次执行：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/check_storage_stack_save.py --help
PYTHONDONTWRITEBYTECODE=1 python3 tools/check_storage_stack_save.py --print-source-digest
PYTHONDONTWRITEBYTECODE=1 python3 tools/check_storage_stack_save.py \
  --read-only --execute-fixed-query --exclusive-root-lease --gateway-stopped \
  --baseline-unchanged-attested --source-commit FULL_INTEGRATED_COMMIT \
  --source-digest REVIEWED_SOURCE_DIGEST \
  --offline-state var/t507-offline-before.json \
  --offline-state-sha256 54fc13cabba2d545908892ecc3ca0651a8f87bcc2ddbcd9fa2093b81e16aaaec \
  --setup-doc ORIGINAL_LOCAL_SETUP_DOCUMENT --output var/t507-stack-save-01.json \
  --preflight-only
```

## 结果边界与异常闭环

完整11步且 normal console logout 前，比较始终 provisional。未知 logout 保留 root_action_required 和已有观测，不重试、不接管未知 shell。仅模型 state 精确 `compared_fields_match` 才 selected_fields_match=true/退出0。`requires_serial_review` 保留两域真实 serial 和诊断、退出1，由 root 解释，不能用 all(checks) 通过，也不修数据。正常只称所选字段观察，不证明完整背包/仓库宠物、保存队列屏障、事务原子性、崩溃耐久或拆量 serial 规则。时间戳实读保留但不比较精确时刻。

## 验证与里程碑清理

只运行 T507 有限专项；已验 T475/T488/T494 transport 生命周期与 T505 模型直接复用，不重做框架或默认回归。测试全部离线 synthetic transport/registry，不算 SQL 证据。17项专项通过（`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_storage_stack_save_driver.py`）。覆盖真实证据pin/语义假阳性拒绝、固定计划参数化、实际源冻结、dispatch前checkpoint、原实值先保留、未知logout、非真passed/serial review不放行、offline/registry/source/HEAD漂移、惰性入口。测试中将T505时间戳对象误当整数、将schema列名误当账号键值泄露的两处断言已修正，保持原模型和schema观测语义，不改实现。

交付 commit 后停写。全部独有成果在三个跟踪文件，无仅留子树 var 的必要产物。root 在所选保存里程碑验收集成后核实际集成/完整补丁等价、子任务停用、未提交/独有成果与证据归档，再统一清理子树/临时任务分支；保留活跃、待验收、用户/main/主集成分支，不改 main 推进或对外推送方式。按玩家入口、服务器权威结果、相关异常闭环推进，后续不因本阶段报告重复已完成研究或要求审批。
