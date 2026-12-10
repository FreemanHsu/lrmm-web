# T1419 — 技能7首次学习前的一次普通返城

已完成有限离线复用审查、纯资产候选和root会话适配候选。只写var/t1419，未改公共源码、旧实际582来源、文档、HEAD；未读凭据/system.dat/启动参数，未登录、执行SQL、浏览器或服务。原860只是已关闭历史前像；CURRENT中的其它角色/native操作不授予本任务权限。root已另接var/t1422_return.py外层并交T1425独审，本报告不冒称已审该新增外层。

## 正常玩家路径与复用

T700/T703已证明7来自057/NPC267原前向1→53→72→88→121→201，4000GP/0SP，成功7lv0/allocated_sp0，原46/BE/49/A7齐全；T1360/T1364的真实3和完整旧技能保存不是7已学习证明。当前只是补合法地图前件，不能使用旧9学习/加点/施放流程。

返城阶段独立180秒、一登录、至多一卷、零移动/购买/学习/施放/显式resync。fresh057立即零回城；fresh111普通袋1/8593完整源，正常背包预览取消零POST，再一次确认。原目的地是server_saved_return_zone，不能预填057。确认后的真实B0/B1/原66归属须先认领以便正常退出，再判学习前件；非057正常退出并停止，不接003门、不探索、不重发。成功057也先正常关闭、根审/released，下一独立fresh才进入7学习。

可原样复用的函数：

- `test_return_scroll_live.choose(s)`：slot2/type0当前普通8593袋1及完整能力、存活/静止/六口袋、无装备；`after_source`只减一。
- `proofs(rows,entry,destination_epoch,item)`与`verify_receipt(before,current,item,rid,proof)`：slot2身份、完整意图、原85、唯一B0/66/68及实际新目的地；原函数允许仅新entry库存证消费，本批候选额外要求实际唯一源85。
- `dye807_assets.entry_proof(s,rows,moves=())`：已有057/111范围、真实66/68、六个120B/生命周期、43/44/4A/46精确双捕获、owner BD和最新位置。不使用固定颜色/GP的Dye807Assets构造器。
- `command_writes`/`heartbeat_progress`：精确None空心跳单列、真int/非负/上界/同连接单调；B0不重置计数。
- `m.make_session`原登录/选角归属、单次写锁、正常cancel/logout；root return_transition沿T1170同client B0/B1端口/关闭链，只把8宠计数改为6并采用slot2收据。

不能直接跑旧test_return_scroll_live.run（包含额外resync与重登），不能套slot0 RefinedFlow或test_owner_weaken_live.return_receipt（arlen身份、8宠/其它业务），不能把counter_learning_assets的057门删除。旧return.check_assets并非本批唯一保护：它省略owner budget，旧全raw比较也不承认96..99已证差异。

## 实际808前像绑定

`predecessor.json`固定7个已存在文件：T1400 report/raw/root-audit、var/t1404/audit.json、T1400 released、T1405所选保存及released。报告SHA aeb8feab56282bba645ec55925da051e340cb968f8be38776714670f668a001b，raw SHA c52f825afa33cde3e5112982882e40433063008f7c5833712f9ee8884121d55e。已核root808_actual_verified、independent808_actual_verified和释放绑定；selected save complete/matched/console退出/源与证据稳定及result SHA均核同。

取唯一`root_final808`：860/111，GP7982624、颜色22176、8593袋1×98、8326袋0完整时长10800、六口袋无active、SP8和旧五技能含3。下一fresh必须用完整原entry证明及prior_mapping映射；不可从旧807/856继续，也不能以当前网关offline epoch等同slot2资产前像。fresh057的零消费分支是合同明确许可，报告保留旧111→当前057的地图差异，不称其成因已证明。

## 已冻结候选

`return_assets.py`是纯验证模块，核心接口：fresh_proof(state,rows)、prior_mapping(before,fresh,rows)、idle_proof(before,after,rows)、check_return_counts(before,after)、return_proof(before,after,body,rows)。真实原包仍按文件顺序和snapshot时界，不拼接重排两个epoch，不伪造原RX含TX。源85必须一条完整正确原包，模式2或其它槽不能替代；B0/66/68/六67/43/44/4A/46及相关计数互证，真实ReturnScrollUse重放与公开收据相等。

资产保护包括完整库存/8326时长、GP/颜色/XP/预算/free_points/14stats、全技能/SP、任务/原44、六宠完整decoded与120B（跨entry只96..99例外，地址和其它116B不放宽）。旧尾BD只能按原自然单字段重放，再核新66；新entry BD也从原包重建，不删HPMP。只有已经证明的源减一和原66位置/身份进入比较副本归一。完整原文、变化offset及收据保存，不称保存或全库核同。

`check_return_counts`直接使用严格command_writes比较唯一84+69及可选跨zone64，None单独<=7并按30秒窗口核。现旧test_pet_heal_live.writes其实已排None，故不存在“旧函数必把None算业务”的事实；新候选明确收束严格键/类型门，而非捕捉失败后泛放宽。

`return-root.py`是有限build_session(...)/run_prerequisite适配器，不含新CLI/transport/进程启动。mandatory source_guard/prior_guard由root接入：前者冻结自己/helper/租约，后者验证固定808证据并调用prior_mapping；无默认True。原make_session鉴权及normalclose保留，T1415 in_close/state防递归40秒cleanup等待不回退。唯一return在arm/dispatch核当前完整源；提前未dispatch可撤销anchor，进入continue即保守不回退、不重发。

root return_transition把归属证明与业务成功分开：正常B0/B1/同client新66完成即可先adopt供cleanup，不能据此放行学习；后续才验证实际完整收据/费用与057。其它目的地只留证正常关闭；不把收据未知等同未消费。自动恢复仍只能沿已证明归属清理；若无法证明归属/地图/完整链则停止交root，不能为退出盲adopt陌生会话。

## 有限检查与未决边界

check.py首轮读取实际860完整entry通过；之后全部业务/新entry明确synthetic，使用现夹具构造和真实ReturnScrollUse。四轮窄检查日志保留：source98→97且GP不变、完整六新67仅96..99变化、fresh057零回城；14个有界反例覆盖8326原包+投影同时改变、GP原66+投影同时改变、非057、未知/bool/额外写、源85计数/缺失/重复、宠/SP/技能、旧收据、错retry等。逐项列于checks.json，不用测试数代替完整玩法。正常一次None心跳通过；消费85却无完整转图时真实模型保持unconfirmed/source85，不回滚或授权重试。

root-check.py只提取本候选build_session AST，以真实资产模块核arm/dispatch，鉴权/IO明确mock；验证零resync/move/buy/learn/第二卷、bool源拒及六宠同clientB0、新66非057先认领供cleanup。未运行wrapper import/main/attest、真实UI、B1实测或真实认证。root另复跑check.py的root-check01.log由root写入，同值重写checks.json；本agent控制probe结果独立为root-checks.json，不将root外层验证计作亲验。

本任务没有新的返城/学习结果，没有源数量97、057落点或7技能的实际后像。候选source SHA已发root冻结，后续不再修改；root仍须在T1411/native及其它同账号操作权真正结束/释放后fresh核当前来源/离线/独占，才可单独prepare。保存查询留到实际7完成且独审后，不现在预填新技能/GP行。原失败没有改成成功。
