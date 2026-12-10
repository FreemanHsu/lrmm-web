# T1415 — 三召唤 root 草稿有限只读审查

审查对象为尚未执行、尚无租约的 `var/t1411_web.py`。只读取仓库源码/既有脱敏实际记录；仅 AST 提取原方法做内存 probe。未 import wrapper，未调用 main/prepare/execute/attest、页面、网络、SQL、服务或凭据。原草稿逐字保存在 `draft-reviewed.py`，其 SHA 见 checks.json。

## 确定问题与最小建议

1. **关闭时首次发现自动恢复会错过等待。** 原稿130–135行在调用 Base.close 前检查 auto_cleanup；Base.close 自身首次 state() 才可能触发81–97行的恢复观察。此时已绕过等待，旧 Base.close 会直接按旧 context 尝试 NPC283 交接/精确关闭。真实两个方法的 AST + 无 I/O stub 重现：auto_cleanup 已建立、cleanup_only=True，但 wait_calls=0，抛 `Cleanup requires current dispatched NPC283 transition`，零 POST。这是条件性 cleanup 缺口，不是实际游戏失败。

   root提出的最小修法已有限验证：close 只先置 in_close=True；state 尾部在 in_close 且未 accepted 时用 OwnedSession.wait(...,40)，waiting_close 防递归，必须把等待返回的最新状态赋回 s；accepted 后清 anchor。保留原 auth_progress 的完整证明与 adopt，禁止任何业务或显式恢复。具体建议为 close-state-proposal.txt；没有修改原执行文件。

   patch-checks.json覆盖：关闭时首次观察恢复→仅正常 logout；关闭已经开始而 dispatch state 首次观察恢复→返回新的已采用状态；未接受归属→有限等待停止、零 adopt/零 POST。auth_progress 的接受/拒绝结果在 probe 中是 mock，仅证明时序，不声称重新验证认证算法。原 Base.close 的正常关闭断言仍实际执行于合成状态。

2. **待冻结的模块文件名须对齐。** 原稿 sources/main 引用 `var/t1413/assets.py`，制作中的实际模块是 `var/t1413/asset_guard.py`，公开 `validate_step(before,after,rows,*,body=None,baseline=None)` 与调用匹配。root需在作者冻结后统一两个路径再冻结来源。未将制作中依赖缺失记为实际失败。

## 已核范围

- make_session 原有初始鉴权、selecting异常cancel、精确owned logout保留；PetOwned 对鉴权/close委托旧prewrite，对召唤使用自有有限门，没有继承旧 route 的召唤业务。
- 正常 PetUI 选择器与 body 对齐：袋0/6/7 → active0/1/2。不能按resource543唯一匹配，因为当前有三只543；这里以历史全资产映射后的确切袋地址与完整 expected_source 冻结。
- arm 与 dispatch 两次检查、canonical request_id、完整source/emptytarget、阶段数与已记录请求数相等；POST记录在真实 dispatch 前保留，任何不明不再发送。三笔召唤上限、零移动/经济/显式resync由路径白名单约束；过期/errors只许正常关闭。
- preparation_lifecycle/positive_lifecycle 的现签名适配0..2，按原有快照时间界及PetLifecycle重放，不从UI公开值伪造原包。候选after在proof之前落档；只有 confirmed 才前进下一stage。RX不是outbound发送捕获；发送计数与HTTP请求另核。
- prior845实际 report/raw/audit/released的SHA绑定、normalclose/source稳定/errors空、步骤名、原refined_recovery_raw字段与三只地址/资源已纯数据核同。前像映射复用 cross.compare_fresh 的完整八口袋/noactive、owner预算/空效果/位置和九timer真实在线时窗约束，未删除原门。新的fresh尚不存在，因此未声称新fresh映射通过。
- scope使用map.current/party_motion，允许原生宠76不含position_valid但要求真实generation；owner与所有当前party仍静止。没有新增移动权限。

## 未作过度结论

T1413完整资产实现仍由作者冻结和root组合；本审查不替代它对被动BC/45、完整roster/ownerbudget/九timer/尾包的审计。旧当前543/2035/2034组合资料不能预测当前194:25装备下所有owner变化；不放宽非vital或budget。PetUI会在busy/flight/gate时忽略选择，现草稿未额外记录只读settle诊断；这是异步时序风险，不是已复现或本次实际UI原因，不能force点击或重发。

recall_pets现由main明确拒绝，尚待T1413跨entry接口，属于预定未完成边界。没有把该拒绝说成游戏失败。也没有长期保存、活动宠vital修复、收益或Windows实际结论。

## 产物

`probe.py` / `probe.log` / `checks.json` 保留原缺口重现与前像绑定；`cleanup_patch_probe.py` / `patch-probe.log` / `patch-checks.json` 保存仅AST补丁时序验证；`close-state-proposal.txt` 为未应用的最小建议；`sha256.json` 记录上述产物。
