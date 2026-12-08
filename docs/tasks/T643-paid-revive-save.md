# T643：付费复活后的有限只读保存核对

2026-12-08；合同 T640，基线 6879a4d。只新增独立 driver/model、专项测试和本文，不修改公共执行器或生产实现。尚未运行实服、SQL、Chrome、API、SSH，未读取凭据、配置、进程或缓存。纯离线合成夹具不是正常支付证据。T641 未通过或经济结果未确认时，本工具保持未执行。

## 输入与审证合同

仅接受实际 T641 `status=passed`、`actual_game_server=true`、`synthetic_events=false`、空 errors、完整 `payment={before,after,body,receipt}`、唯一 `steps.before_normal_close`、terminal_state、close_identity、requests/events、冻结 source_commit/source_sha256/source_digest。成功 flags 见 model.SUCCESS_FLAGS。

固定 owner1 / slot2 / name1707120702 / type0 / serial7716523971272904706。付款前完整公开资产逐项绑定已归档 T639（SHA65324162a425de6ec5aa7fc36740a70bab525b30a6dac84f6018de9acce44cc1）。只许 GP1719915 减本次正费用及口袋1完整 PetView.revived；不默认税100。恢复必须新entry、完整六宠0..5、历史收据 `prior_session=true`，新67只容许已证96..99计时字节与此次合法复活变化，其他公开资产保持。

root proof 必须绑定 `report_sha256`、`terminal_sha256`、真实驱动 `source_commit` 与 `source_digest`，且下列字段均为严格 true：

- save_inspection_authorized
- complete_final_public_snapshot_verified
- no_unresolved_economic_result
- paid_revive_confirmed
- authoritative_BE_then_A4_verified
- recovered_new_entry_verified
- normal_offline_verified
- complete_protected_assets_verified

原9C、唯一9F、BE绝对扣款后目标A4的真实来源和顺序由 root 核 report/raw/wire 后签证；SQL不是付款确认。root lease 使用既有字段：owner=root、status=active、character/name、slot、serial、source_commit、live_source_commit、offline_epoch/offline_retry、offline_state_sha256、live_report_sha256、root_verification_sha256、gateway_stopped=true、account_ref=`configured test account (not emitted)`、purpose含T643、非空expected_end。lease是声明，不是进程锁；root核独占且网关停止。

## 五条固定 SELECT 与边界

identity_before → 当前schema → hero → pets → identity_after。单console、零重试、只读、前后身份绑定；metadata失败不派发数据查询。报告还复核BE gold→owner A4→confirmed SSE顺序；root保留原包独立审证责任。hero只读身份/gold；pets限7行检测溢出，必须恰六只，字段为位置/槽/resource/sex/state/mixnum/level/XP/HP/MP/growthtype/enchant_grade/装备槽与三个装备item。所有字段复用 starter_reward_save_model 已映射列；不选择未映射缓存maxhp、基础属性、duration、任务或账号秘密，不读取整个存档。

复用 T610 固定数字 frame、shared.run_console/ConsoleStream、安全credential loader、registry、源和lease采样、unknown exit/finally；schema函数通过本地 namespace 绑定受限列，不改旧模块globals。source inventory冻结整个导入闭包。SQL serial/XP始终以精确十进制字符串输出。新观察petserial没有SQL前态，不声称永久wire身份、serial连续、原子快照、full save或崩溃耐久。未知退出/源漂移/不全帧保持provisional，不自动重派。

## root CLI

先冻结集成提交，执行 `python -B tools/check_pet_revive_payment_save.py --print-source-digest`。`--help`、digest、`--preflight-only`均不读setupdoc内容、不访问registry、联网或创建报告。preflight需要以下显式参数；真正执行仅把preflight模式换为`--execute-fixed-queries`：

```text
--preflight-only --read-only --exclusive-root-lease --gateway-stopped
--source-commit <集成完整HEAD> --source-digest <本工具digest>
--live-source-commit <T641实际冻结commit>
--live-report <实际report> --live-report-sha256 <sha>
--offline-state <实际正常offline> --offline-state-sha256 <sha> --offline-epoch <epoch>
--root-verification <rootproof> --root-verification-sha256 <sha>
--root-lease <exclusive lease> --root-lease-sha256 <sha>
--setup-doc <root读取路径> --output <新var/t643-*/report.json>
```

本子任务只运行专项纯离线测试和help/digest，不执行真实preflight/SQL。里程碑集成验收后由root先归档必要证据，再核补丁等价、停止使用与无独有成果后清理工作树/临时分支；本任务没有独有var产物。

## 离线验证结果

专项7个测试通过：税1/99/100/255、全资产限变、错源/未确认/错事件顺序拒绝、每个选定字段/六宠基数/精确u64、metadata先行、unknown logout与最终源漂移零重试、proof/lease绑定、有效preflight零凭据/registry/网络/输出。命令：`/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p test_pet_revive_payment_save.py -v`。

## root实际验收 · 2026-12-08
原ca122f5→集成f8c4a99；root7专项0.558s通过。实际冻结838a58a，在T641正常关闭及原包根审后执行，一console、精确五SELECT、零重试、正常退出；金币1718891与六宠所有选定字段吻合，目标1:1/level16/state0/HP131，完整源/registry264及输入哈希稳定。evidence/t643-paid-revive-save-01.json与t643-root-verification-01.json，tools/review_pet_revive_payment_save.py可离线核原数字行、schema、固定查询序列、完整期望及源提交。未验证永久wire身份、serial连续、全存档、原子性或崩溃耐久。
root setup路径发现脚本首次将历史invocation列表误当dict，读取路径前即报错，无凭据/网络/查询；修正后离线preflight通过，再唯一实际执行成功。SQL driver96006 exit0，lease released。已核原→集成binary补丁相同、停止/干净/无独有var；完整bundle先验证后已清本树/分支/附件。
