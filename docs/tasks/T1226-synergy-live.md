# T1226 · 普通1018有限正常流程

共同基线 `1f6107b3`，遵守 T1224/T1217。只在既有 `test_equipment_enchant_live.py` 追加可导入 `run_synergy_upgrade(session, raw_path, entry_offset)` 与有限 `SynergyFlow`，没有新 CLI、认证、HTTP 或退出栈。旧 62 个顶层 AST（含 main/Flow/RefinedFlow/旧模式）逐项保持。

根必须提供真实 `OwnedSession` 和 `synergy_upgrade_boundary(stage,before,after)`，回调仅接受 strict True。导出 `SYNERGY_EXTRA` 供根与 T1225 `EXTRA` 合并冻结。所有原包从本次 fresh 的 `entry_offset` 起读取；由真实 T1225 proof/helper按冻结快照时界检查，入图复用 `refined_entry_proof`。局部模型序号不冒充真实 SSE/write floor，后者仍由根独立绑定。

正常 fresh 动态选唯一1018、装备6的9004与首空；正常UI脱下预览/取消→一次89→正常协同预览/取消→一次C3→实际0/2确认或干净5/6拒绝→一次88穿回真实分支后像→硬刷新→一次完成态恢复，返回在线 state 交根关闭。每笔尝试先占预算，600秒、1脱/1施/1穿/1恢复；禁止其它路径与已开始关闭后的业务。partial/conflict/unknown、缺证/乱序/new68或自动换代均停止，不能借恢复补ACK或盲穿。

独立报告为 `synergy_upgrade_receipts`（严格 kind/before/after/body/receipt）、`synergy_upgrade_observations`、`synergy_upgrade_raw_proofs`、`synergy_upgrade_fresh_raw`、`synergy_upgrade_recovery_raw`、`synergy_upgrade_selection`。完整交易记录先封存再交根回调。最终 outcome 为 `upgraded`、`downgraded` 或 `rejected_restored`；不追成功、不把拒绝写成消费或升降。正常取消/刷新零新增POST与zone写。恢复只64/69；inventory_operation=None及真实 inventory_previous不变，equipment_operation保留真实末笔穿回收据并加prior_session=True。

8项新内存测试使用 T1225 真实 EquipmentIntent/SynergyUpgrade、完整synthetic66/67/68等原包、真实PetLifecycle及资产/helper，不mock原包/资产/proof。页面点击、OwnedSession/根边界为内存替身，source_hashes仅测试隔离替身；不代表真实页面/实服。覆盖升25、降23、5/6拒绝归位，缺扣源但目标已改、乱序/new68/部分/换代停止，不相关budget/effects/宠物/timer变化、取消/刷新写入、两类恢复历史、strict True根回调和未知派发预算不退还。旧876/877/穿脱装38项与新8项合计46项通过；追加乱序/new68及根审helper修正后新8项再通过，未重复无关全组。

真实helper整链发现并交T1225修正新entry计数：Standalone新会话重置计数，恢复必须仅64/69各1，不沿用跨代累加。首轮fixture遗漏初始两计数与第二轮恢复累加失败完整保留 `var/t1226/flow-01.log`、`flow-02.log` 和原依赖副本；新driver恢复门未放宽。最终依赖helper SHA `6686522444873bbdd0845a4d90d3cba62f02fdb2dd4f49cc229f63982988906e`，fixture SHA `3b82c614bea5c61154f8b64f7f6695e646377424ded806a9411cafae7c9f0d1e`，只读复制在独占var，不提交stub或依赖源。

检查日志与sources SHA见 `var/t1226/manifest.json`。未执行网络、SQL、浏览器、游戏、服务或实际业务；本交付待根审集成与独立正常页面/实服验收，旧失败与保存结论保持。
