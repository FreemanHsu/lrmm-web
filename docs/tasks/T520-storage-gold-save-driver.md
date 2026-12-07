# T520 金币恢复后的固定所选存档执行器

有限离线交付；root 唯一实服操作者。独立树 `/Users/jun/.codex/worktrees/t520/lrmm-web`，分支 `codex/t520-storage-gold-save-driver`，基线 `bd62370249734705683ff0e530c7b34e2f70b696`。仅新增本记录、`tools/check_storage_gold_save.py`、`tests/unit/test_storage_gold_save_driver.py`。复用 T507 fresh console 与 T518 纯比较模型，未改共享框架或旧证据。

T517 实际 report SHA `5b8cc272bc8fea3d57e457589ce2ee821cbab7d72c0ccca5799d238e31e00a89`，rootproof SHA `a4559a432ce6fee1a8cf77ff72a245c81c54b5948565e00b51e3bcf3551a2eef`，来源 `bd05fd5edf7aed3ab0e48108e1144098423a3c94`。唯一 withdraw100 UUID `4790068c-ef5f-4eda-8a56-5186f0368686` 已执行，不可重发。实际 BE 单证后恢复132→133，P9100/S4199999900/总4200009000、state5容量60、共享物品空、bag2普通8115×10，旧收据在恢复后仍 unconfirmed/prior_session/goldtrue/storedfalse；正常 close 清空当前收据，完整 close133/offline134/retry1。工具核 pins 加上述语义，不重复整个已验恢复研究。

## root 执行接口

固定原样11 SELECT，固定 name1707120702/slot2/type0；账号仅由 SQL 内子查询解析，不提供任意 SQL、账号、角色或经济参数。共享物品全域观察，不缩小到角色或8115；无宠物 SQL。每次 dispatch 前先冻结源/HEAD、完整离线文件和 registry134/ready 并写 checkpoint；每帧先落有界原数值行（u64 serial 十进制字符串），再检查完整帧与 metadata/身份/计数和 T518 比较。普通物品 serial0 或重复合法、地址仍唯一、角色 serial 必须正值；不沿用 T507 的已过期重叠必审说明。

一次 fresh console 执行全部11条并正常 logout，完成后再次冻结检查才接受 selected_fields_match。未知退出保留 root_action_required，root 处理，无重试、无接管 console、无 DB 写入。结果为 partial_field_observation，不代表全背包、宠物SQL、原子快照、保存队列屏障、崩溃耐久或通用 serial 算法。T518 比较内部计划标记保持原意；真实 T517 来源与 SQL执行/正常退出由本报告独立给出。

预检输入 `/Users/jun/Repos/lrmm-web/var/t520-offline-before.json`，SHA `7314ef2c2336650404899a1a9fccd5783959b7b5fdbb89ee9a64344fe3bfc495`，是 pinned T517 terminal 的直接序列化，完整对象须严格相等；不是 live HTTP。help/digest/preflight 不读凭据/registry、不访问网络、不创建输出。实际执行才有界读取固定 registry，每步要求其初次 SHA 不变，不实例化写入 store。

root 必须现场复核无网关、五端口空闲及独占，无外部操作者；`--gateway-stopped --exclusive-root-lease --baseline-unchanged-attested` 只是 root 声明，工具不获取锁、不查杀进程、不启动网关。历史 rootproof 的端口事实不替代现场核验。集成后用主库实际 HEAD 与源 digest，不用子树 commit：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/check_storage_gold_save.py --help
PYTHONDONTWRITEBYTECODE=1 python3 tools/check_storage_gold_save.py --print-source-digest
PYTHONDONTWRITEBYTECODE=1 python3 tools/check_storage_gold_save.py \
  --read-only --execute-fixed-query --exclusive-root-lease --gateway-stopped \
  --baseline-unchanged-attested --source-commit FULL_INTEGRATED_HEAD \
  --source-digest REVIEWED_SOURCE_DIGEST \
  --offline-state var/t520-offline-before.json \
  --offline-state-sha256 7314ef2c2336650404899a1a9fccd5783959b7b5fdbb89ee9a64344fe3bfc495 \
  --setup-doc ORIGINAL_LOCAL_SETUP_DOCUMENT --output var/t520-gold-save-01.json \
  --preflight-only
```

root 预检后去掉 `--preflight-only` 单次执行。当前无新 SQL 结果或存档匹配声明。

## 离线验证与交接

执行 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway python3 -m unittest test_storage_gold_save_driver test_storage_gold_save_model test_storage_stack_save_model`：52项通过（T520执行器22、T518模型14、已有堆叠模型16）。覆盖 pins/真实终态语义、固定11SELECT/metadata/身份/计数、零及最大u64 serial、旧余额总额相同仍不匹配、额外仓库实值、原数值先落盘、未知logout、帧不完整、dispatch前及结果后checkpoint失败、源/HEAD/离线/registry漂移、logout后最终守卫和惰性入口。所有 T520 测试禁止 socket；首轮新测试使用不存在的 frame reason `missing_end`，改为共享框架实际 `missing_done` 后通过，无生产变更。`git diff --check` 通过。

测试只用合成 transport/registry，实际恢复证据仅只读核 pin；没有读真实 registry/账号/凭据、没有 SSH/API/SQL、无进程/缓存/旧项目操作，不跑已验默认大套件。

提交后停写待 root 审查；全部独有成果在三个跟踪文件，无仅留本树 var 的材料。里程碑验收后 root 核停止使用、实际集成或完整补丁等价、无未保存成果，归档必要证据和复现材料，再清理本任务 worktree/临时分支。保留活跃/待验/未集成果、用户分支、main 与主集成分支；不重写历史、不对外推送。按玩家可操作入口、服务器权威结果与异常闭环组织后续功能，不把阶段报告当审批节点。
