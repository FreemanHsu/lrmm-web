# T630：已完成任务2的重入、刷新与恢复

基线93b8621，仅新增本driver、专项测试与本记录。root唯一实服/API/浏览器/SQL/进程/配置/共享缓存操作权；子任务仅离线，不运行真实preflight。原完整1707目标不变，当前优先交付可玩闭环，复用已证材料，不重新研究区域或重跑原提交。

实际T615 actual02冻结a0574a1：唯一提交已由root核原42/85/A7与confirmed receipt，槽12普通357×1消耗、任务2完成、12背包槽及六宠/金币保持；原failed/unresolved/root_action标志不改。独立root proof状态必须为`verified_submission_despite_diagnostic_metadata_failure`，report固定SHA e4d8e17a7a90eafb2d308604554ad946582f4c21a69a3d88917c575ea79fc589。绝不再open251（完成后会写switch10）、submit或任何经济请求。

新adapter复用T615认证、完整资产、entry/typed SSE、正常UI刷新、transport审计、关闭及执行框架。仅窄化POST双层guard和预算，替换无收据恢复路径。guard相同code object绑定独立globals，不修改旧模块。允许LOGIN/SELECT/RESYNC/LOGOUT各一次；零MOVE/NPC/经济，570秒业务截止加正常关闭预留，原一次manager拒绝后的认证例外仍沿T615严格证明。未知结果close-only，不重试业务请求。

先SHA绑定completion-report/terminal/proof与sourcecommit，核原before_submit、before_owned_cleanup及其root SHA、唯一ACTION body和原confirmed receipt SHA。历史terminal242必须保留完整241关闭；独立fresh242必须retry0/last_close None，与当前加载源码/PID/root lease绑定，不能把历史terminal当fresh输入。root lease沿T615字段，额外需要completion_source_commit及completion_report_sha256/completion_terminal_sha256/completion_proof_sha256，purpose含T630。

正常登录选slot2→新017/66/六67/68/43验证完成任务、完整12槽/六宠/成长资产及真实保存段→硬刷新零POST、正常任务面板已完成→一次自有生产resync→新66/67/68/43与全资产/位置再核→正常logout。当前quest_action.operation/candidate始终None，不注入旧receipt，不把新43补为旧ACK。资产比较沿T615旧提交前库存加consumption='complete'，跨入图仅原T373已证宠物96..99/上下文差异，经验未暴露限制沿原框架。

报告tool=T630，`historical_submission={report_sha256,source_commit,before,after,body,receipt}`仅从绑定旧报告提取并明确标历史来源；没有顶层submit/submit_receipt，不称本次发送。成功标completion_recovered、same_session_refresh_zero_POST、recovery_verified、source_hashes_stable、protected_assets_verified、ended_offline、normal_close_verified。recovery包含prior_connection_close/old_attempt/new_attempt/public_epoch/authentication及fresh66_68_43/new43_preserves_task/current_receipt_absent/no_old_POST_replay。steps保留before_refresh/after_refresh/before_resync/after_owned_recovery/before_normal_close，terminal_state与close_identity沿T615。T626用新report/current source及独立rootproof，原提交经济来源仅historical_submission。

root集成冻结后使用`--source-commit --source-digest --loaded-gateway-commit --completion-source-commit --completion-report --completion-report-sha256 --completion-terminal --completion-terminal-sha256 --completion-proof --completion-proof-sha256 --offline-state --offline-state-sha256 --root-lease --root-lease-sha256 --before-epoch 242 --gateway-pid --exclusive-root-lease`，显式选择`--preflight-only`或`--execute-quest2-completed-recovery-live --output var/t630-completed-recovery-actual01`。help/digest/preflight离线，无凭据、registry或网络调用；输出须全新var/t630-*，不覆盖失败报告。

专项验证命令：`python3 -B -W error -m unittest discover -s tests/unit -p test_quest2_completed_recovery_live_driver.py -v`。12项专项0.876秒通过，零skip；help/digest离线通过。测试只核新增绑定/拒绝/刷新/恢复分支及synthetic preflight边界（mock历史消费者，不执行真实preflight），旧认证、消费与路径验证直接复用，不全量重跑。实际重入/刷新/恢复及SQL均待root，不能把离线通过当实服通过。子树无独有var材料；交付后clean停工。每里程碑由root核停工、验收集成/补丁等价、clean和无独有产物，先归档必要证据/可复现材料/bundle，再清任务树和临时分支；保留活跃/待验/main/主集成/用户分支，不重写历史或对外推送。
