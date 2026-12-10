# T1224 · 普通1018首次真实流程有限合同

继承T1217产品合同、T1213原机制、T1216固定配置设计、T1221唯一51列实际配置核同（report SHA c172ff1d439b9dc09f120c12194d7d997660b32f3dda59898bd16770cf7cf116）。T1223复用审查见evidence/t1223-live-review。新产品已正常隔离Chrome通过，尚未部署/实服；旧877实际业务及T1215保存完成，禁止重放。共同代码基线为root冻结本合同的提交。root独占实服，所有子任务仅离线。

仅fresh自有slot0/arlen1707/type0/Lv200/057，八storage1宠、noactive，完整66/67/68/44/4A/46，所有服务关闭/无移动战斗拾取/未知意图，owner原权威静止。正常9004能力 `{item:9004,required_level:140,allowed_slots:[6],ordinary:true,can_equip_type:true}`、独立1018能力及现配置来源核同。唯一普通1018动态定位，唯一9004在装备6/count1/duration0/synergy_level1..24，袋内无第二9004，至少一空格。所有其它字段取fresh完整前像，不把历史810袋14/装备6/首空21及L24当操作指令。

复用现 OwnedSession、Flow.cancel、wear_raw、refined_current(maps=('057',))、refined_entry_proof/refined_interval、packet_rows/snapshot_rx_prefix、root make_session/auth_progress/16MiB metadata/close。现driver仅新增可导入 `run_synergy_upgrade(session,raw_path,entry_offset)`，无新CLI/main、登录/退出/直接HTTP栈。内部可以有限SynergyFlow组合，不直接继承5910/slot2 WearFlow.run或伪装876/877 profile。旧模式和参数保持。

600秒双层预算：最多1正常unequip89、1synergy C3、1equip88、1完成态resync；零移动/切图/回城/购入/仓库/技能/宠物动作。每次发送尝试前占用，超时不退还。预览/取消/硬刷新零新增POST/zone写。driver不调用logout；最后交root正常关闭。一旦root开始cancel/close，不再业务。

正常序列：fresh → 正常equipmentUI脱下预览/取消 → 唯一89（body无pocket_slot，expected_item完整，动态首空）→ 原85/33B BC03/自己8B全确认 → 正常synergyUI预览/取消 → 唯一C3 → 原C4(kind2,result0或2,同target)/源85恰减1/目标85仅synergy_level±1 → 唯一正常88把实际后像穿回空装备6 → 原85清袋/BC03/自己8A完整 → 硬刷新 → 一次完成态resync/原完整入图/仅64与69 → before_close。0与2任一确认都停止施用，绝不追成功。

本合同显式允许clean rejection_restore：唯一C4 5或6、同代完整所有资产仍前像、零材料/目标85、锁已release/rejected且原拒绝收据绑定当前UUID时，正常单次穿回未变9004，再刷新/恢复/退出。最终outcome只报rejected_restored，不能报真实升/降或消费。此分支也消耗本批唯一C3尝试预算；穿回仍独立全核。任何partial/unconfirmed/conflict、额外BC/45/BE、错误前像或自动恢复均停止业务，交root既有认证恢复与normal close；不盲穿、不补ACK、不再C3，后续补救另核fresh并冻结仅恢复目的。

T1225拥有独立纯 `tests/browser/synergy_upgrade_assets.py`、`tests/unit/test_synergy_upgrade_assets.py`、task及var。接口：`synergy_selection(state)`返回 `{material_slot,expected_material,equipment_slot:6,expected_equipment,empty_slot}`；`synergy_equipment_proof(before,after,body,rows,kind)`与`synergy_upgrade_proof(before,after,body,rows)`返回可JSON证据；`synergy_asset_observation(initial,previous,state,receipts,rows)` 返回完整资产审计。receipts严格有序列表，每项 `{kind,before,after,body,receipt}`，kind为unequip/synergy_upgrade/equip；初始为空，第二项可以明确rejected。raw rows为该次自fresh开始的完整公开原包，不包含认证；函数自行按真实before/after桥时界截取，不能信外部fabricated proof。EXTRA列明所有执行依赖。

各proof重用真实EquipmentIntent/SynergyUpgrade和wear_raw，绑定body完整预期/UUID、唯一zone计数及当前epoch/owner，原包顺序/完整正文核实；EquipmentIntent局部重放序号只证明有序，真实write floor归属仍由root/SSE独立核。所有非目标库存精确保持；原穿脱只在当前阶段的85/唯一33B BC03/自己8A或8B完整核同后，才在比较副本归一对应库存与14stats/hp/max_hp/free_points/budget/appearance。不能整体覆盖player，也不能要求升降后穿回stats等于历史24阶。明确记录所有真实变化，free_points恒定；只有有包支持的自然BD03 10/11单调有界可另核。1018阶段不允许BC/BE/67/A4/45，只有两袋变化及有包支持的自然BD03。来源不同的远端实体不能作为本人证据。

全资产比较沿tree_handoff_flow.protected_assets，严格九已知timer类型/时间预算、所有其它库存字段/GP/XP/技能点数/quests/完整44/八宠raw120B及decoded字段保持；same-entry原raw全同，跨entry只允许既有96..99规则，不吞活动宠生命债务。显式保护该helper原未覆盖的owner budget、同点/cell/target/实体身份和完整skill_effects（本次要求空effects）。每一record.before/after及所有root前写/driver边界快照都核；归一仅比较副本，不改原报告。末态恢复与最后已证穿回映射，不以恢复全68补旧经济ACK。

T1226只拥有现 `tests/browser/test_equipment_enchant_live.py`追加有限入口及相关新 `tests/unit/test_synergy_upgrade_live_driver.py`、task/var；不改旧main、旧profiles/选择/资产比较和已有原失败。复用T1225公共纯接口；root新会话回调为 `session.synergy_upgrade_boundary(stage,before,after)` 必须strict True。阶段固定fresh、unequip_confirmed、cancelled、synergy_confirmed或synergy_rejected、equip_confirmed、reloaded、before_resync、recovered、before_close。操作后先把完整receipt/body/前后像写入report再调用根审。report用独立 `synergy_upgrade_receipts`、`synergy_upgrade_observations`、`synergy_upgrade_raw_proofs`，不得重用refined_attack字段冒充来源。

driver run返回最新在线state，不自行关闭。root负责 fresh810/T1215 predecessor映射、auth/lease/source/deployment、最终close及是否接受。硬刷新前后 inventory_operation及equipment_operation真实收据分别保持；恢复后inventory_operation=None、inventory_previous按真实旧历史，equipment_operation为真实last_equipment_operation+prior_session=True，不要求它清None。

root未来wrapper单独固定已审810 recovered/before_close/raw68/close811与T1215所选保存SHA，调用冻结纯CROSS.compare_fresh核长离线九timer与八宠raw；不复用from_876/from_acquisition，也不声称网络证明SQL串号。新部署代次可重置，fresh当前原66为准。陌生进程/共享服务不动，部署只操作fresh核实归属且offline无使用者的原网关。

有限测试须为真实模型的升25/降23/拒绝归位、缺扣源但目标已改、乱序/部分/new68不得续穿、完整BC非目标stats/budget/effects污染、八宠/timer差异、取消/硬刷新零写、恢复的两类历史形状。原报告/日志/失败/指纹保留。子agent无网络/SQL/凭据/浏览器/实服/共享缓存权限，root审后顺序集成、正常Chrome/实际玩家流程分别验收，不以测试计数代替玩法闭环。
