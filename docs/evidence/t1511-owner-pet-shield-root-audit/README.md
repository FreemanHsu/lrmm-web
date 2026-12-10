# T1511 · T1509 首次7→宠根审计候选

候选文件 `var/t1511/audit.py`，由原 `var/t1477_audit.py` 有限派生。尚未运行或导入候选/执行外壳，未读取未来T1509 report，未调用现场、网络、进程或SQL。本次只AST和提取纯函数检查，8组首轮通过；所有音乐/小归档正反例明确合成，不能当本次实服证据。

## root调用边界

root独立审定后，只有显式 `python3 -B var/t1511/audit.py --audit-root-actual` 才会读取真实结束报告、导入已核外壳、做现场只读attestation并写根审计与释放。**本任务没有执行该命令**。不提供新的认证/transport/登录/重发路径。原report/raw不修改，未来root-audit/释放已存在则拒绝覆盖。

`REVIEW_SOURCE_PINS`固定本次读到的6个执行接口SHA：已安装T1509 wrapper、T1505前像loader、原T1482 compare、新公开asset/driver、T1499合同。若root后续修改其中任一文件，应先独立审查实际差异，再明确更新候选；不能自动接受漂移。

## 相对旧审计的必要变化

1. 在导入wrapper前，先直接读真实report的`source_sha256`、核全部当前执行源、核精确tar成员集合/逐成员SHA及256MiB总界；不导入候选里的main来检查自己。运行后仍核`m.sources()==report==runtime`，最终现场后再核全部源及report/raw/tar/lease/runtime/pins/deployment不变。
2. 旧866历史映射替换为T1505固定885 loader和 `bridge_fresh`。保持真实138原包及三BD尾、仅885最后在线区间、MP915前件。T1482 compare不改，旧880 public receipt仅历史。前像的已有T1494/root accepted pins通过原loader核，不重造前像或尾后完整状态。
3. 公共 `owner_pet_positive_proof` 两处均显式7/5，公开 `OwnerPetPositiveAssets(...skill=7,level=5)`；唯一HTTP实际body与proof/body核同，真实dispatch前像另重放。全原RX须同本次entry且在实际180秒clock内、时间非倒序，不排序/去重原RX。
4. 重放所有原online snapshots及实际dispatch前像；cast receipt仅到实际结果时界才赋guard。核取消/硬刷新零POST、真实当前receipt保持、全8宠/120B/九timer和全部owner/经济/技能等资产；真实完整末态后单独 `tail_proof`，明确`complete_public_snapshot_after_tail=False`。RX不是outbound98捕获，实际发送范围仍由公共计数/HTTP/双证联合核验。
5. 正常close必须本次entry→下一offline且完整login/manager/zone close。现场只读复用 `m.base.loading.local`，随后完整稳定离线字段与真实terminal核同；**不能调用**只允许startup离线的`m.attest`。精确active root lease、slot0、purpose、预算、wrapper/runtime/report lease SHA、实际commit及source/evidence稳定后才写release。

## 音乐独立审计

`map057_bgm`永远不作为技能成功的第三证：

- 原`not_verified`保持原记录，不尝试重播/补证，不升级；缺记录同样未核。
- 原`actual_current_entry_playback_observed`单独核本地原MP3 SHA `85483c…a7fc62`、原manifest的057→101/未转码/输出hash；核实际记录的epoch/entry与本次fresh相同、generation真整数、src固定、mode playing/非paused、readyState2..4、loop false/rate1、有限currentTime>0.2且小于79..81秒的duration。
- 已报observed但证据不符，返回独立`not_verified / observed_music_evidence_rejected`，不把它改写成cast失败。真正执行源/部署全局指纹漂移仍会由原整体完整性门拒绝释放；这与媒体播放未核不同。
- 现wrapper没有音乐观测的host UTC/monotonic字段。候选明确`wall_timestamp_available=False`，仅核其原实际媒体时间参数及entry上下文；不伪造“准确在某毫秒采样”。全曲、repeat999耗尽、Windows听感/行为均未核。

## 输出与永久边界

未来真实成功时输出`root-audit.json`状态 `root_owner7_pet_first_cast_verified`、实际scope/双证/尾、独立音乐字段、`root-replayed-assets.json`、`offline-after.json`及原lease派生released记录。不会更改原status或伪造成功；失败停止留给root处理，不允许重发业务。

旧owner877→899的+22原因未闭合，`retained_owner_mp_gap`从已核885 reference原样保留；global pet vital rollback仍false。本次effect、完成态恢复、保存始终false，不借单次result_observed证明持续效果或收益。root后续实际独审/保存均不属于本候选验证。

`audit.diff`保留完整相对差异；`check01.log`、`checks.json`、`read-source-sha256.json`、`sha256.json`给出有限检查与指纹。此次没有检查失败，无需制造失败日志。合成小archive只供边界测试，不是实际执行源码包。
