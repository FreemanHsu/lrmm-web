# T488 单次扩容后的所选存档核验

有限离线任务；root 唯一实服/API/SSH/SQL/进程/凭据执行者。本工具不发送游戏请求，尤其不得再次扩容。完整可玩扩容入口、五段实际移动、唯一 500000 GP 扣款、新 08 容量及退出已有 T48302 可靠证据，本任务只闭合必要保存字段，不重做实服玩法或无关资产研究。

固定 arlen1707、slot0、type0，通过唯一 `u_hero.id_idx` 子查询读取共享账号仓库。账号值不输出，不用角色 serial 替代账号，也不把 hero_order 条件加在仓库表上。唯一基线为 `docs/evidence/t483-storage-expansion-02/report.json`（SHA256 `409870810fec728ca79d14ff46740f1b49b5ef13c02041f9ff6a80cf7ff074fd`）与 `docs/evidence/t483-root-verification-02.json`（SHA256 `209d86353d6883ed5f979f6d49b4dbcf0899a4768a7dde6760b25e3458525209`）。rootproof 的 report hash、来源 commit、唯一请求与真实报告互核；不改旧证据。

比较仅限 store_state4（原规则容量50）、GP4171724835、stored_gold4200000000、空物品库计数。其它完整背包、装备、宠物与保护范围由真实 T48302 报告维护。本次不查询背包、宠物、物品详情或时间字段，不证明完整存档、保存队列屏障、事务原子性、扩容断线恢复或崩溃耐久性。没有额外执行扩容或重新确认旧经济请求的入口。

## 固定八步与生命周期

同一个 fresh console 内依次执行：3张 base table 核验（LIMIT4）；仅所需10列 metadata（LIMIT11）；唯一身份（最多2候选聚合成1行）；前计数（store/items 两个标量）；store_gold/store_state（LIMIT2）；角色 serial/slot/type/GP（LIMIT2）；后计数；后身份。空物品库由两次完整 COUNT(*) 为0证明，非空仅记计数并判不匹配，不再读取多余详情。仓库行数须1，物品数0..60，越限拒绝；非唯一身份在任何账号资产查询前停止。metadata 未知类型、重复/缺列/非法 unsigned u64 serial 均先停止。

所有输出先限宽、限行、限整数再归档；NULL 显式保留但不能通过数值验证，serial 一律十进制字符串；原始 console、凭据与账号值不入报告。每步结果先原子落盘，再检查本地门禁；每 SELECT 前后核相同 offline epoch、retry0、world=null、无 selection/pending、零 zone connections、空 handoffs 和完整 login/manager/zone close，同时核源码字节与 Git HEAD 不漂移。前后身份及计数必须一致。比较直到正常 logout 与末次 offline/source 核验成功才解除 provisional 标志。

复用 T475 已实证的单 fresh console、凭据 echo 保护、固定 host CONTINUE/STOP、有限结果帧、正常 logout。root 已明确授权对 `tools/check_storage_save.py` 增加 keyword-only `ConsoleStream(remote=None)`、`checked_final(query_plan=None)`、`run_console(query_plan=None, stream_factory=None)`；默认 None 运行时仍选择原 T475 全局值（兼容原模拟测试）。无共享全局重新绑定，无旧证据修改，无 production gateway 改动。T488 显式传入固定八步计划及固定 remote，命令行不接受 SQL 或自定义计划。

失败不自动重试；未知既有 shell 不接管、不发送 exit。只有确定自有 shell 且 echo 已恢复才在 STOP 时正常退出。logout 未确认时保留已取得的有限观测，标 root_action_required，须 root 先处理后才能再用 console。布尔 root lease/unchanged baseline 是人工独占声明，不冒充获得锁。

## root 执行模板

集成并提交后由 root 填当次实际冻结 commit/digest、当前 offline/完整 close epoch 与既有 setup doc 路径。最早允许 offline116/close115；更晚 epoch 仍须 root 确认所比较资产未变。输出必须新的本仓库 var/*.json；不覆盖旧报告。

```sh
python3 tools/check_storage_expansion_save.py --help
python3 tools/check_storage_expansion_save.py --print-source-digest
python3 tools/check_storage_expansion_save.py \
  --read-only --exclusive-root-lease --baseline-unchanged-attested --preflight-only \
  --source-commit "$T488_SOURCE_COMMIT" --source-digest "$T488_SOURCE_DIGEST" \
  --expected-offline-epoch "$T488_OFFLINE_EPOCH" --expected-close-epoch "$T488_CLOSE_EPOCH" \
  --setup-doc "$T488_SETUP_DOC" --output var/t488-storage-expansion-save-01.json
```

import/help/digest/preflight-only 不联网、不读取凭据；preflight-only 核 pin、source/Git 和参数后退出，不创建输出。实际只读执行用同一命令去掉 `--preflight-only`，由 root 单次执行，不重复扩容。root 阶段报告不是审批节点。

## 离线验证与交接

18项 T488、27项原 T475、16项原 T461 测试全部通过，共61项。T488 覆盖精确双 pin、窄查询/metadata/身份/计数、u64/NULL、字段差异、源码/离线漂移、logout 未知保留、preflight 零凭据/网络/输出、副作用隔离及生成的八步 remote 在模拟 socket 中单 fresh 登录/正常退出。原 T475 测试未改期望，兼容默认11步生命周期；原传输边界继续通过。help/digest 离线可用，diff check 通过。以上均是离线证据，不冒充实际 SQL 保存验证。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_storage_expansion_save.py'
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_storage_save.py'
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_storage_configuration.py'
git diff --check
```

实际部署 schema、所选字段保存与 T488 正常 console logout 尚未验证，须 root 后续实服单次只读执行确认。交付提交后 agent 停写；里程碑验收集成后由 root 统一清理任务树/分支，先核补丁等价及唯一产物归档，不删除活跃或未集成成果。
