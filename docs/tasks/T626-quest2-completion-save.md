# T626：任务2完成后的固定存档核对

基线988aef2，独立任务树。仅四个新增文件；root唯一实服、SQL、浏览器与进程操作权。本任务只做离线准备。首版交付时尚无真实T615完成输入，未运行实际preflight或伪造成功/357；后续actual02兼容见文末。无网络、SSH、SQL、API、凭据、配置或共享缓存访问。

## 最小root证明接口

root已接受以下接口：`report_sha256`、`terminal_sha256`、`source_commit`绑定真实T615报告/独立offline文件/实际游戏源码；`save_inspection_authorized`、`complete_final_public_snapshot_verified`、`no_unresolved_economic_result`、`quest2_completion_confirmed`四项必须true。不增加单独合成消费输入。root先核当前42/A7/85、真实原submit收据、完整前后资产、恢复与正常下线，再生成proof；证明不是替代原证据的新ACK。

T615必须passed、actual/real_browser true、synthetic false、无errors/root_action_required，路线/提交/恢复/取消与刷新零POST/正常关闭/资产/源码全部通过。唯一before_normal_close快照来自恢复后017，任务1/2均2，无未决操作；close_identity及终态epoch/retry/单Zone绑定。submit.body/receipt/submit_receipt绑定同一实际请求和提交epoch，首次数值357槽扣1，其余全部槽及字段保持；余堆允许存在。恢复receipt必须仅增加prior_session，不得将新43补成旧ACK。公共before/after/final完整背包与金币逐一一致，不固定旧13槽或282476。装备沿既有协议要求完整空装备；出现装备将拒绝而非略过。

## 执行与查询范围

QUERY_PLAN与REMOTE直接复用T610，八SELECT字节和顺序不变：identity_before、quest_schema、quest_log(1/2)、hidden_switches(8/9/10/1001)、schema、hero、bag、identity_after。不新增SQL范围、宠物/仓库/经验查询，不重查schema研究。任务1固定已验start1796684025/end1796690807/state2/count1；任务2固定T610真实start1796694080，要求state2/end_count1以及非NULL、非零且晚于start的实际endtime。switch8/1001各保持count1，原submit产生switch9 count1；switch10只记录实际存在/count/time，缺行不当0，绝不为验证而再开251。success_time保留整数或NULL，不猜默认值。

T610历史证据SHA `244fd8a949375e33ed7fac21c4106bde7d47b260576ca892a03c3ed7744b54b8`纳入源指纹。其任务2未完成、9/10缺行只是历史对照，不称即时delta。完整背包、空装备和金币SQL逐字段匹配未来真实最终公共快照，不读宠物永久ID或经验。

为避免复制高风险console逻辑，T610 inspect_save/verify_source_commit/argument_parser原code object通过FunctionType绑定T626独立globals；不修改旧模块globals、代码、查询或文件。离线测试校验code identity与namespace隔离。每次派发前原框架重核源码/输入/registry，先保存派发计数；完整数字/字面NULL帧验证失败即停。一次新console、最多8SELECT、零重试；unknown exit不重开、不自动换输出再执行。全部完整帧、正常退出和结束门禁都通过才inspection_complete，否则provisional。

## root运行

集成冻结后由root获得当前完整HEAD与digest，live-source-commit单独绑定实际T615，不使用本子任务commit代替集成HEAD。仅实际T615成功并正常offline、网关已关闭和独占确认后，root可使用以下参数：

```sh
python3 -B tools/check_quest2_completion_save.py --print-source-digest
python3 -B tools/check_quest2_completion_save.py \
  --source-commit "$T626_HEAD" --source-digest "$T626_DIGEST" \
  --live-source-commit "$T615_HEAD" \
  --live-report "$T615_REPORT" --live-report-sha256 "$T615_REPORT_SHA" \
  --offline-state "$T615_OFFLINE" --offline-state-sha256 "$T615_OFFLINE_SHA" \
  --offline-epoch "$T615_OFFLINE_EPOCH" \
  --root-verification "$T615_PROOF" --root-verification-sha256 "$T615_PROOF_SHA" \
  --root-lease "$T626_LEASE" --root-lease-sha256 "$T626_LEASE_SHA" \
  --setup-doc "$T626_SETUP_DOC" --output var/t626-quest2-save-01.json \
  --read-only --exclusive-root-lease --gateway-stopped --preflight-only
```

实际仅把最后一项替换成`--execute-fixed-queries`。help/digest/preflight不联网、不读凭据内容或registry、不建输出。输出只允许新var/t626-*，不覆盖历史失败。lease必需owner=root/status=active/character=1707120702/slot=2/serial字符串7716523971272904706/source_commit/live_source_commit/offline_epoch/offline_retry与三个输入SHA绑定，gateway_stopped=true/account_ref="configured test account (not emitted)"/purpose含T626/expected_end非空。独占与网关停机是root声明，不是进程锁。

八独立SELECT不证明多表原子保存、事务快照、保存队列屏障或崩溃耐久，亦不表示完整1707完成。

## 离线验收与清理

11项专项通过（1.168s），无skip；T626/T610/T596同进程30项通过（2.658s），确认旧模块globals/函数/查询未被污染。覆盖动态12/13槽与不同金币、叶子单件及余堆、所有SQL资产字段、首次数值槽、真实当前收据与恢复历史隔离、任务1保持/任务2真实endtime、switch9必要与10观察、proof/lease/terminal绑定、每条失败/缺帧停止、最终漂移、unknown exit零重试、help/digest与合成preflight零凭据/registry/网络/输出。console每SELECT有派发和帧接受两次CONTINUE握手，派发计数严格为8，不能把握手误报成16次SQL。

```sh
python3 -B -W error -m unittest discover -s tests/unit -p test_quest2_completion_save.py -v
```

root确认保留完整空装备边界（当前任务没有装备操作）；非空装备失败关闭，未扩展装备SQL映射。所有成功fixture只在单测内构造并明确synthetic，不能作为实际preflight或实服成功证据。真实T615提交/恢复、实际任务2endtime/switch9、未来完整资产SQL、console正常退出与持久性均待root。本任务没有独有var产物；交付commit后clean停工。每个里程碑root验收实际集成（cherry-pick核补丁等价或实际记录）、停止使用与无独有未保存成果后，先归档必要证据/var/可复现材料和bundle，再清工作树及临时分支；保留活跃/待验/main/当前集成/用户分支，不改历史或对外推送。


## T630完成恢复兼容续项

续项仍只改本任务四文件，不改旧报告。root已根审T615 actual02唯一提交实际confirmed，原driver仅因错误期待42/85 protocol诊断而failed；原failed和旗标不改。只读主库实际报告并核字节得SHA `e4d8e17a7a90eafb2d308604554ad946582f4c21a69a3d88917c575ea79fc589`，原源码 `a0574a15830f3fde89f0f98988a2eb2e06316700`。这两个已知来源固定在模型中，不扩大为任意failed报告放行。真实before_submit/原before_owned_cleanup通过既有完整公共快照校验，分别13/12槽；仅做历史shape检查，没有构造实际T630成功输入或执行preflight。

保留原T615正常passed路径，新增T630真passed路径。T630必须actual_game_server/real_browser true、synthetic_events false、无errors/root_action_required；completion_recovered、same_session_refresh_zero_POST、recovery_verified、ended_offline、normal_close_verified、source_hashes_stable、protected_assets_verified均true。recovery使用fresh66_68_43/new43_preserves_task/current_receipt_absent/no_old_POST_replay四true及当前public_epoch/new_attempt；最终close_identity与正常terminal保持原严格绑定。不要求T630虚构route/cancel/本次提交flags。

`historical_submission={report_sha256,source_commit,before,after,body,receipt}`严格绑定上述actual02来源，before来自原before_submit，after来自原before_owned_cleanup，body来自原唯一ACTION，receipt来自该after.quest_action.operation。旧消费仍执行同一数值首357槽扣1、完整前后/最终背包、金币和当前历史提交receipt验证。T630本次顶层不允许submit或submit_receipt；所有本次online steps的quest_action.operation必须None，不能伪造prior_session收据或用新43/68补旧ACK。最终SQL预期仍取T630真实最终完整快照；输出另列historical_submission/submission_evidence，标明current_session_receipt_absent=true/new_snapshot_is_submission_ack=false，经济提交与新恢复来源明确分开。

rootproof保留原四true及本次report_sha256/terminal_sha256/source_commit，T630路径另必需`submission_report_sha256`、`submission_source_commit`分别精确匹配historical_submission和上述原actual02来源。root须核T630中嵌入历史块确实逐字段来自SHA绑定原报告；新本次proof同时绑定这两份来源。CLI无新增参数；使用原命令时live-report/offline-state/live-source-commit等全部换成本次真实T630值，proof是本次恢复根审，绝不把原failed T615直接传成passed。

14项专项1.322s全部通过，无skip；包含原11项及T630合成成功/同八SELECT、来源错配、旗标缺失、伪造当前或prior_session收据、消费缺失/变化和两份来源proof绑定反例。namespace隔离/原T615路径继续通过，不重做默认回归。QUERY_PLAN/REMOTE/执行器均未变，仍一次八SELECT、失败不重试。实际T630重入/刷新/resync/正常关闭及随后SQL尚待root；本任务无网络/实服/凭据/实际preflight或新var产物，提交后clean停工。
