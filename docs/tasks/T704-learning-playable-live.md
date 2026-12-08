# T704 原NPC学习、升级与新自效果的有限可玩闭环

共同基线0eb0d22，独立codex/t704-learning-playable-flow。root唯一实服、Chrome、SQL、进程、配置及共享缓存操作者；本任务仅离线准备一份执行工具，不运行实服、不导入历史driver链。沿用OwnedSession登录、精确一次POST守卫、源码冻结、快照及finally自有正常退出；只新增通用approach/npc_menu，接口已由root同意。原guard/close及导航算法未改。

完整前像读取T699 actual01的recovered（329），固定报告SHA `a2e3b79b0d9494f2b12c8619d28296e098cfcc574a3aa2e0a4cf050507001d85`。fresh实际选角slot2/1707120702/type0；新epoch、本人entity与当前位置一律现场取。当前GP2815212/SP6、skill1lv2/allocated8、12占用bag槽、3705已空、六宠完整成长/装备/14stats、装备及完整44与历史恢复状态核对。主人MP可自然变化，只允许合法当前0..max15，不假定满值；位置、entity及运动预算不与旧329硬比较。

有限执行：

1. 正常登录/选角；最多12次原有有界移动靠近kind5/resource267。历史[89,118]只作为未见NPC时规划目标，菜单操作须唯一当前NPC且完整权威reported route近距，不按动画/等待时长冒充到达。
2. 正常NPC面板按原前向路径1/53/74/83/121逐个按钮，每步绑定fresh NPC、request_id、revision及实际A7；helper禁止201。201按钮仅打开正常学习预览，取消零POST，再唯一确认skill2，精确费用5000GP/0SP。必须49/46/BE+A7齐全、收据confirmed以及完整非目标资产一致，才能继续。
3. 关闭NPC会话（零游戏opcode），按正常I入口，唯一3SP分配skill2lv0/allocated0→lv1/allocated3，SP6→3。要求47/46和完整技能表。
4. 新下拉2:1预览/取消零POST，再唯一7MP/effect2施放。当前MP不足即停，不买药、不消耗现有物品、不重施法。必须BD MP扣费、本人99、45开始及confirmed三证，随后本人真实45结束；20秒仅等待上限，不用定时器推效果结束。
5. 唯一resync核完整技能、GP2810212/SP3、全部bag/equip、六宠14stats/成长/装备、44不变，MP保持当前合法权威区间，效果结束且新epoch零业务重放。正常退出。

每阶段检查fresh epoch和精确真实opcode预算：移动75≤12、读菜单A6×5、学习A6×1、分配48×1、施放98×1；close无游戏包；恢复只64/69各1。合法空心跳None另行检查非负与每次同epoch观测单调。阶段计数在实际派发后等收到完成结果再核精确值，不将正在途中的授权请求误认为外来写入。任意守卫错误、epoch变化、未知/冲突/拒绝或资产偏差立即停止后续业务，finally仍正常关闭自有连接。

执行入口 `tests/browser/test_learning_playable_live.py` 必须明确 `--execute --gateway-pid <root核实PID> --output var/<全新目录>`；root须先核当前端口/PID/生产源码及单一操作权。无参/导入/help不启动Playwright。冻结包括当前gateway/web、共享helper/导航、新driver/专项、T699完整基线/rootproof、T697配置与T703学习配置。raw只读取root既有非认证capture；49/47/4A无定义尾4B及99尾2B保留网关清零与redactions元数据，98身份尾不进入捕获。

离线验证：T704纯状态/守卫9项、共享OwnedSession原5项（含既有两组导航边界）、旧T699 driver7项兼容检查及新工具help通过。测试只使用已归档状态与本地fake，没有HTTP、Chrome、账号或原资源操作；未跑全默认，不替代root实服。

仍未验证：实际skill2正常完整闭环、服务器拒绝、学习/升级/施放未决切断、更多技能/等级、同效果槽刷新、SQL保存与Windows原表现。此工具是待root验收准备，不把覆盖路径标实服已通过。无独有var产物；没有配置/缓存/进程变化。成果提交后停止，待root集成验收后按里程碑规则清理。

actual01冻结2128c7b：331 fresh资产与T699一致，唯一客户端72移向[108,105]收到服务器75/position_valid，脚本错误预算117(0x75)而实际发送114(0x72)导致停止。仅login/select/move/logout四POST全200，零A6/48/98/84/9D，未打开菜单或扣资产；正常offline332/closed331，own85230/85222及转发已停，lease01released。原包与完整失败状态归档t704-learning-playable-actual01。独立审查也遗漏该编号混淆，已明确反馈。

root修发送预算为明确十六进制0x72/0xA6/0x48/0x98，并新增用既有T691 actual03四条真实发送计数验证的用例，避免继续用同一错误常量造输入测试。无产品协议或资产逻辑修改。重试前重新fresh位置/全资产，不能假定仍11493；完整基线资产仍T699，位置本来就是现场权威值，不修改过去报告。

actual02冻结b075bb0通过：333 fresh真实位置11394（上一轮只走了一部分，未假定到目标），全资产仍T699一致；3个客户端72/服务器75移动到103106。NPC267五次原前向菜单1/53/74/83/121，201预览取消零POST；唯一学习确认A6→49/46/BE+A7，skill2lv0、GP2815212→2810212/SP6保持；关闭对话后I一次3SP→47/46，skill2lv1/allocated3/SP3；一次新族7MP→MP15→8/99/45，真实45结束时MP自然9。334完整入图恢复MP10、位置103106、技能1lv2/8和2lv1/3、SP3、GP2810212、12槽背包/无装备/六宠全部14stats/44保持，业务包零重放。16POST全200，3移动、6A6、1分配、1施放；正常offline335/closed334、retry1，一zone。自有85456/85448与转发已停，lease02released。

root扩展既有tools/verify_self_effect_evidence.py --learning，独立复解66/68/4A/46/49/47/BE/A7/99/45/75及全部非目标资产，通过t704-root-verification；完整actual02及清单归档。root目视正常UI截图：学习强击成功/5000GP、SP6→3、强击1级7MP三证和旧回避2级共存；地图与小地图位置103106一致。强击原动作/特效尚未接，此图不作原视觉验收；其它学习分支、拒绝/partial-cut/SQL均未冒称通过。当前已学2且SP3，不能原样重跑工具，后续以334实际新状态为基线。
