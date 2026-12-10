# T1165 · 876取得与prepared施用有限合同

承接T1158，root已一次T1163固定只读核当前201/876/5910全部49数值、唯一876效果(3,1,1)，3×54全部匹配，console退出且offline794不变。不是库存或实际施用证明。T1162路线建议见归档；角色0历史在111、有876×10但无201/5910。

## 分工与复用

- T1166只扩展既有`tests/browser/test_equipment_enchant_live.py`，提供无CLI/认证/服务控制的`run_refined_acquisition(session, raw_path, entry_offset)`与`run_refined_prepared(session, raw_path, entry_offset)`，root分别显式调用。旧main及所有旧模式不变，绝不可默认购875或银行取款。有限测试归`tests/unit/test_refined_attack_live.py`。复用OwnedSession、原Flow购买/取消/收据/原包、现回城与地图walk、入图/恢复原证。
- T1167只提供`tests/browser/refined_attack_assets.py`纯函数`asset_observation(initial, previous, state, receipts)`及窄测试`tests/unit/test_refined_attack_assets.py`。复用tree_handoff_flow.asset_observation，以完整真实收据逐字段验证合法变更后，仅归一比较副本；不改原快照。receipts为按完成顺序的list，每项`{kind: 'return_scroll'|'purchase'|'enchant', before: 完整snapshot, after: 完整snapshot, receipt: 完整实际操作收据}`。只有已完成的真实业务可加入；最多各一笔，prepared不含旅行/采购。
- root拥有公共接口、源冻结、进程核对、认证/关闭/自动恢复cleanup-only、dispatch守卫、租约、集成、唯一实服执行和验收。子任务无网络/浏览器/SQL/登录/服务/缓存/主库写权限。各自独占worktree/var，完成提交待验收停止。

## 流程及回调

两函数均要求root已认证slot0/arlen1707，完整八口袋、无active、peaceful、原14属性/九已知timer全守卫。每阶段调用`session.refined_attack_boundary(stage, before, after)`；stage仅`fresh`、`return_confirmed`、`gate_arrived`、`purchase_confirmed`、`enchant_confirmed`、`cancelled`、`reloaded`、`before_resync`、`recovered`、`before_close`。回调前将实际完成记录append至`report['refined_attack_receipts']`，完整收据+前后像不得以人工结果补证；root独立确认后才归一。原始快照/全部逐包/请求不压缩丢弃。函数不login/logout、不自动重试，不直接请求API绕正常UI。root最后正常关闭。

取得：仅fresh111/003/057；111至多一次普通8593正常预览取消后确认，完整源八字段，当次真实B0/66若057直接采购，003仅原attr103→057一门，其他落点保存并停止。fresh057/003不消耗卷轴。总72段/900秒（过门至多60，靠NPC33共12），禁止探新路线。NPC33当次唯一实体/9C/tax100、唯一201报价≤2500GP，开关目录各2、预览取消0POST、一次购买201×1，首空背包普通八字段，实际85/BE双证，关店、保存前后全资产。无需强加取得后resync；prepared另次fresh会复核。没有足够GP/空槽或已持201时停止采购，不取款/交易/买材料。

prepared：fresh057（若未来已有合法目标其它map需新有限确认，不扩大本合同），当前唯一普通876 count1..999、唯一普通201 count1。完整精确四profile能力中选876，不改旧顶层875。600秒、0移动/采购/回城/装备/宠物动作，一次C3；取消0POST，实际材料85/C4(1)/目标85三证；材料N→N-1（1清槽），目标option2/level1、GP不变。结果2/3/4或未知/缺证立即停止，绝不补发。硬刷新0POST、一次完成态resync，仅认证64/69，新66/八67/68/43/44/4A/46完整投影、旧confirmed收据保存在report历史，按现inventory_history语义新world.inventory_operation为None，不强造prior_session confirmed；现有inventory_previous若有仅原样旧历史。不再独立二登录。root关闭并完整验收。

任何自动重入只用于认领自有连接并关闭，不继续业务或把恢复投影当ACK。完整九timer只允许已证非增且时间有界，八宠原120B跨entry只沿既有96..99例外，非目标资产严格；活动宠vital保存债务仍未修复。原失败保留，工具假设错误与产品缺陷分开记录。不声称攻击收益/Windows/随机/完整保存已验。


## T1176剩余采购覆盖原取得预算

T1170已真实完成796→797的唯一8593回城，槽1 94→93；资产工具时间窗错误使原报告failed，原件完整保留并经root/T1175独立核明，正常offline798。T1174只修完整未变prewrite前像的时间窗判断，部分经济变化仍拒绝。此回城不得重放。

后续T1176明确仅fresh057接续：固定绑定T1170原报告/原包/根审计与offline798，fresh再次核全部资产。原取得72段/900秒及可选回城/003门权限全部被本续接覆盖为12段/600秒、零回城/零过门、一次NPC33购买201×1≤2500GP，开关目录各2。prepared仍独立一次876/零旅行/600秒/一次完成态resync。root保存arm/dispatch完整快照；操作前后沿已有唯一所有权/关闭/原包/资产验收。有限续接守卫及恢复材料见evidence/t1175-return-and-continuation-review。
