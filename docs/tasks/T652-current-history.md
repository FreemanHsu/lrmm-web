# T652之前的当前状态快照（历史，不作为实时状态）

保存于a5efd37之后；原段落中的“当前/下一步/活跃”均属当时记录，最新入口为../CURRENT.md。

# 当前任务与运行状态

完整1707复现仍未完成。主库 `/Users/jun/Repos/lrmm-web`，集成分支 `codex/1707-complete-client`，HEAD以Git为准；main143063a保留、无remote。统一范围FEATURES、公共约定CONTRACTS。阶段过程见tasks/T615-current-history.md、T618-current-history.md、T616-current-history.md；原failed/partial报告和旗标不改。

## 唯一操作权与授权
root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。用户全部测试服虚拟资产使用授权长期有效，无须逐笔审批；无现实付费、删除/重置存档、DB/服务规则/GM修改、无关玩家或公共暴露授权。
**当前无网关、无实服、无SQL。** T649冻结aee2f58正常UI只读合成查询已完成：268入图/唯一C1→C2，269恢复，正常offline270/retry1/closed269三角色complete。网关16351已停、wrapper15585 exit143及driver52604 exit0已收，自有隧道释放、五端口无监听；var/t649-root-lease-01.json released。下次新网关必须现场核fresh270/retry0/last_closeNone。最近SQL仍T643，不能冒称覆盖slot2复活后的当前存档。
**任务2已实际提交完成；绝不可再次提交或自动打开已完成NPC251（choice1会写switch10）。** 后续仅重入/刷新/恢复及存档核验。

## 当前角色与资产
专用slot2 **1707120702** / type0 / serial7716523971272904706，地图057；T649恢复269新66确认[130,97]。Lv14、HP56/56、GP1717867、free44/SP9、skill1lv1 allocated4。任务1=2、任务2=2；无装备，槽0/1角色未操作。主人XP不在新66暴露，不冒称保存已核。
12占用背包槽：0=8326×1 duration10800；1=8593×99；2=8115×9；3=5905×1、4=5904×1（T636真实交换恢复后保留），5/6=5906/5907各1；7/8=5908各1；9/10=5909各1；11=5910×1。普通3704槽12早已使用；本批357×1入同槽后已被任务提交真实消耗，当前槽12空。不可重跑旧T616准备或T615提交。
无出战宠，六只均口袋。slot0 resource208/Lv17/variant0/HP68/132、XP36569/base30753/next39848；slot1 resource208/Lv16经T641真实单9F/BE→A4复活，variant0、HP131/131；slot2 resource208/Lv16经T644首BE中断后266新67确认variant0、HP121/121；slot3..5资源341/327/278、Lv38/38/35、variant1保持。T626历史固定8SELECT：任务2 state2/end_count1/end1796703708，switch9 count1、10缺行；完整12槽/GP1719915/空装备与恢复快照一致。其他地面物品未拾。

## 已验证闭环与当前边界
- T616冻结94e9248：正常UI3704回血、8115复活10→9、召唤；原driver因active67 budget3→0 failed，root65原包/全资产/T622独审限定接受，不改failed。T616/T617工作树已验清理。
- T618 actual01/02：真实宠物单独击杀、主人/宠物成长、自然357、正常收回与重入。actual02冻结988aef2，root89原包确认宠物Lv17/XP33969及召回/reentry。原partial半血分类先后已修，不冒称原driver成功。
- T625冻结75f3771：232重新入图原叶子已不在，零移动/战斗/拾取，safeoffline233。33原包全资产根审，无叶子分支通过；未伪造拾取。
- **T627冻结5ffc2b6真实完整采集通过**：234正常召唤，BC59/BD60→67达到门槛，actor0一次击杀197，宠XP36569、GP1719915；收回、恢复235、两个真实75、唯一本人87+85+currentconfirmed，357槽12×1。offline236。245原包/全资产/源/截图根审及T628独审通过。恢复在拾取前，保存由下次T615新66/68真实确认。见evidence/t627-root-verification-01.json，tools/review_pet_collection_cycle.py。
- T615 actual01冻结e238c56：237新023核叶子保存，32真实75，经238/059入239/017。神树中心格flags7，driver错误寻中心失败，零NPC/经济；safeoffline240。root397原包/三图/全资产/关闭证明见t615-root-verification-01；原failed/false/poisoned保持。a0574a1启用既有NPC邻域路径并允许根审017续跑，不重走已证两图。
- **T615 actual02冻结a0574a1真实提交已完成**：241两次75接近、菜单1、取消零POST、唯一choice32；原42任务2=2、85清槽12、原A7与confirmedreceipt `3f1a8744-4b50-44ea-9902-e4201b6bf819` 齐全，GP1719915与全其他资产保持。driver随后错误要求42/85 protocol诊断而failed；生产只emit对应typed事件/计数。原failed/unresolved/root_action标志保留，root15原包重放ConsumptionQuestIntent独立确认经济已完成，见evidence/t615-root-verification-02.json及tools/review_quest2_submission.py。提交后刷新/恢复已由T630另行实测；SQL由T626另行核对，不把全客户端标完成。

## 当前执行与交付
- T630实际新243/刷新/恢复245/offline246与T6268SELECT均已根审，任务2完成闭环已归档。
- T631/T632：NPC262当前type52/map0/x0/y0，原正常放置需map匹配；任务3在057的常规入口外部阻塞，未知动态入口未全排除，不改服/虚造NPC。证据t632-npc262-configuration-01及t631-npc-spawn-code，暂停深入006，完整范围保留。
- T633纯模型685a87b→c3d6182，root session/UI ecfeed1/f13f4dd。同API普通不同item/单件/零附加属性交换，写前完整前像+写前包隔离；T635独审发现并复核修复通过。
- **T634实际冻结57aaeb1通过**：247正常背包5904槽3/5905槽4交换，真实双85；取消零POST/刷新零POST；248新66/六67/68/43确认交换后保存，再明确新UUID双85换回原位；正常offline249。root核24非认证原包、全部源/静态/截图及完整资产，evidence/t634-root-verification-01.json。无移动/NPC/战斗/消耗，GP1719915/六宠/任务状态保持。首85中断及第二次复位新入图保存已由T636补足；serialSQL未验。
- T634原5614094→57aaeb1，15专项0.529s通过，已停工；T633已停工。T635已只读独核实际交换通过并停工，见tasks/T635-swap-review.md。
- **T636实际冻结e000d79通过**：250新完整68核T634最后复位保存；生产API唯一83，真实source3/85完整应用后pending切断；251自动恢复新66/六67/68/43显示完整交换后布局，旧history仍unconfirmed，不补ACK、不重发、不换回。实际Chrome initial/refresh/reload只读历史提示与当前资产保持、零POST；正常offline252。root核20原包/231源指纹/全资产与截图，T635独立原包复核通过。证据evidence/t636-root-verification-01.json；本次不冒称正常UI发起或SQL serial。T636原4efb8cd→e000d79，13专项0.817s通过，已停工。
- T637有限只读收束已完成：T627历史恢复图已显示197/247/256，root目视复核；023临时标记精确为NPC39/223，不是四怪未接。T638原7ba6647→f6c639d已接39/223原np005资源与39已知SCT布局；root维护11NPC/124缓存项全hash核验，新增4unit/5资源专项通过，原九NPC不变。root将新资源测试改沿既有配置/临时目录，无硬编码本机或任务树依赖。31必要产物归档于var/milestone-archives/t638/delivery；T639已完成实际视觉验收、树已清理，不开放NPC业务。继续复用已验路线，不深入受阻006。
- **T639冻结bd1bf97真实通过**：253017→254059→255023，共27真实75；正常选中/原图绘制39守城队长与223爱卡，硬刷新零POST，256恢复新66/六67/68/43/新鲜实体和两原图，再正常offline257。root核300非认证原包、27网关wire_update与浏览器SSE/请求/计数、226源指纹及全资产；两恢复截图已目视，evidence/t639-root-verification-01.json。原raw捕获不含75，根审初假设纠正，未重构假包或改原passed报告。9专项0.275s通过；后续仅移除静止通行更新误称“继续移动”的文字，相关碰撞JS回归通过，实际证据仍绑定bd1bf97。T638/T639已停工且两树/临时分支/附件已验清，必要产物及完整bundle已归档。

## 当前回归
最近整条默认exit0仍1917a58（5132Python及后续Node/资源skip0）。当前ecfeed1的sh scripts/test.sh：5191Python全部通过190.448s，随后旧HUD测试仍要求已移入debug的代次文字而失败；保留原exit1。生产HUD未改，仅修正测试显示约定、保留全部增长与旧epoch断言；从该项到脚本末尾的所有Node/图标/缓存地图步骤续跑exit0、资源skip0。另129背包Python/42转移UI组、inventory UI、play-shell通过。详evidence/t633-regression-01.json，不能冒称重跑整条默认exit0。T634普通swap正常/刷新/恢复及T636单证中断已实测，serialSQL未验。

## 下一步与里程碑清理

T640合同6879a4d、T642独审2b74aa7均已停工。T641原eebc029→3c01990，真实正常UI付费复活driver已集成，root13专项0.676s通过；T643原ca122f5→f8c4a99，五SELECT保存核对已集成，root7专项0.558s通过。两agent均已停工，实际子范围已验并集成；两树/临时分支/附件已验清，完整bundle已归档，无独有var产物。root在执行前发现并协调修复了确认文字、057保存路径及不存在的resync按钮三处driver问题，未改生产代码。
T641冻结a1829e4实际passed：258023→259059→260017→261003→262057，62实际75；唯一resource28/税100报价，取消零POST、口袋1单9F计数及真实BE1718891→A4slot1完整confirmed，服务关闭/硬刷新零POST；263恢复新66/六67/68/43保存目标存活和全其他资产，正常offline264。root943原包/62原wire_update/全源与完整资产重放通过，evidence/t641-root-verification-01.json；已目视付款确认与恢复截图。9F以生产API/codec/发送计数证明，不能冒称raw outgoing9F。独立T642实际复核通过；T643冻结838a58a已实际完成一次console/五SELECT并正常退出，金币1718891与完整六宠选定字段匹配，root原数字行/schema/全部源复核通过（evidence/t643-root-verification-01.json）。root验证器首次deepcopy遇immutable mappingproxy失败，改沿生产copy语义后通过；独立终态仅bridge_ms不同，关闭/资产字段严格比较，原actual passed报告未改。口袋2首BE中断保留独立后续样本，不自动重付本次UUID。

1. 交换正常入口与首85中断恢复子范围已验；T633/T634/T636三树/临时分支/附件已清，完整证据/历史bundle保留（evidence/inventory-swap-milestone-cleanup.json）。SQL serial连续性未验，不重复已有新68保存验证来凑检查。
2. 下一完整功能单位优先收束已有NPC付费宠物复活入口：复用T339/T340/T343已实现协议/UI/报价与当前六宠资产，不重复原机制研究；真实正常路径、拒绝/取消/恢复及选定保存仍在范围内。
3. 继续按可操作功能闭环推进；全物品类型、其它任务/多人/资源与稳定性范围保留FEATURES，不将本子范围当整体完成。

任务2里程碑已清T600/T615/T618/T624/T626/T627/T630七树/分支/附件（evidence/quest2-milestone-cleanup.json）；完整bundle保留，无独有var丢失。历史T606/T599/T605/T609/T610/T612/T616/T617也已清。本次地图资源收束又清T604/T614两树/分支/附件：65/61归档文件（含manifest）逐字节一致，完整bundle先验证，原→集成binary补丁相等，见evidence/map023-assets-cleanup.json；剩余视觉范围保留于主库，不依赖旧树。本次交换里程碑另已清T633/T634/T636三树/临时分支/附件，完整bundle验证、原→集成binary补丁相等、无独有var。本次NPC里程碑另清T638/T639两树/临时分支/附件（evidence/map023-npc-milestone-cleanup.json）。当前仅保留T613/T625原正向driver未验；main及主集成分支保留，不推送或改历史。

本次付费复活正常闭环里程碑已清T641/T643两树/临时分支/附件，见evidence/paid-revive-milestone-cleanup.json；两原→集成binary补丁逐字节相等，完整bundle先验证，无独有未保存产物。当前仅保留T613/T625未验原正向driver和主集成/main。当时的下一项首BE中断已由T644完成，最新事实见下节。完整客户端仍未完成。

## 最新里程碑与下一功能
T644原88a1281+fb23ec0顺序集成0a0d5b3+afac816；root11专项2.620s通过，T642独审先发现并复核修复BE早于drain的竞态。实际唯一guard批准/9F drain trace，20原包包含265真实BE1717867且无已应用A4；切点目标仍死、receipt pending。266新66/六67/68/43确认目标slot2存活，全其他资产保持，旧receipt仍unconfirmed、不重发。真实Chrome只读initial/refresh/reload零POST，截图已目视；正常offline267。root核368源指纹/原包/完整资产，T642实际独核通过。见evidence/t644-root-verification-01.json。此项为生产API发起，不冒称正常UI发起或原始出站9F，不新增SQL/崩溃耐久结论。
T646原615c2d8→a5796b2，root四源/22窗口10438B及两dispatch复验通过。当前六宠全sex0，普通无材料合成要求异性；先接type4/mode1服务与C1→C2只读查询。C2只有成功率和失败扣级参数，不含金币；A0成功/随机失败与保存仍未实现。下一任务为可操作查询入口，随后准备有效组合完成真正随机合成，不能把只读入口称完整合成。
T645（0989256）已修正已存活宠物仍显示“暂未取得费用”的误导文字，改为服务器variant0驱动“当前存活，无需复活”；既有付款21组及复活10组Node检查通过，只属离线UI修复。
本里程碑T644/T646均已停工并验清：两树/临时分支/附件移除，T644两提交完整范围及T646单提交的原→集成binary补丁逐字节相等，完整bundle先验证，无独有未保存var产物。见evidence/paid-revive-recovery-milestone-cleanup.json。保留T613/T625未验原正向driver、main及主集成分支。

## 最新已验查询入口与下一步
T647原c4fd27f→35e83be，T648原856d63c→7df6e5c及d226d79→20456b9，T649原4194584→80282ee均已集成并停工。后端type4/mode1+C1/C2、正常宠物合成查询面板、共同请求锁及取消/关闭/源失效/恢复已接。后端/UI交叉复核发现生产snapshot先ready=false再无epoch ready，已修复并用真实LiveConnection.sync时序测21组；旧HTTP悬挂退出也可重新登录。
T649实际aee2f58：268057[130,97]当前resource28，正常UI主0/副1取消零POST，再唯一C1；真实9C060164/C20000000304，显示0%无法合成及3..6级失败扣级参数。硬刷新零POST保留当前结果、清选择，关闭服务、显式生产API resync→269全量新66/六67/68/43，无旧选择/服务/结果及自动重查；正常offline270。root44原包/完整资产/源静态哈希复核通过，结果截图已目视，见evidence/t649-root-verification-01.json。GP1717867、全12背包/六宠/成长/任务保持。无A0/随机成功失败/本次SQL/原始出站C1声明。
回归如实分段：25240a3默认收集失败，修T644同名unit/browser为_driver；2dbfafe默认5287项211.825s，6个旧仓库恢复fixture手动入图遗漏新session reset而error，未改原断言，补完整reset后129相关检查2.773s通过。默认余下Node/资源首轮又发现两个旧paint-group fixture缺新UI对象，补该对象后所有余项exit0（含21新UI组）。失败原日志保留于var，evidence/t647-t648-regression-01.json；不能冒称整条默认exit0。
下一完整合成功能仍需有效组合、A0权威成功/失败及恢复保存。当前六宠全sex0，普通无材料需异性；先按T646最小schema/候选配方只读调查确定可自然取得的匹配组合，同时落实执行协议与状态，不重走已验只读UI。不得用只读查询代替完整合成验收。

本里程碑T647/T648/T649三任务树、临时分支与附件均已验清；每个原提交到集成提交的完整binary补丁逐一相等，完整bundle先验证、无独有var产物。清理记录evidence/pet-synthesis-query-milestone-cleanup.json。保留T613/T625未验原正向driver、main及主集成分支。

## 活跃任务 · T650/T651
共同代码基线55c0646；两新工作树已关联当前聊天。T650（codex/t650-synthesis-config）只写有限只读配置驱动/专项/任务记录，复用现有console，仅候选宠物数值与定向配方；root以后唯一执行SQL。T651（codex/t651-synthesis-intent）只写A0/A3纯编码及实际91/67/BE/A3证据模型/专项/任务记录，无API发送接线。两agent均无任何实服、SQL、配置、凭据、进程或共享缓存操作权。root保留公共接口、会话/UI接线、集成和验收。当前仍无网关/游戏/SQL，offline270事实未变。
目标是有效组合的真正合成及异常恢复；配置调查只解决自然取宠方向，不重跑已验C1流程或无限扩展全库研究。全测试服虚拟资产授权有效；全客户端及合成执行仍未完成。里程碑完成后照常核补丁等价、bundle和独有产物再清理，不保留已验临时树。

T652 root执行适配层与公共接线正在工作区实施，尚未集成提交/实服；费用模块b442787已提交且3专项通过。T653 codex/t653-synthesis-execution-ui已从b442787建立并关联，仅合成UI/index局部/JS专项/任务记录，执行接口见CONTRACTS；无任何真实操作权。当前角色/资产仍T649，网关仍停止。

## 本批最新状态 · 执行适配与实际配方调查
T650原61a35e2→5ee48f7、ed35647→c8b2dbc已集成并停工。真实schema01在2SELECT后因原整数schema假设失败，正常退出；失败报告完整保留。修正严格十进制文本后冻结c8b2dbc，schema02三SELECT、candidate01五SELECT均正常退出；35源码/原数字帧/固定查询根审通过，见evidence/t650-root-verification-01.json。S_Data十选列均varchar可NULL；七实际候选197/208/247/256/278/327/341对应race3/1/6/7/5/7/6、base11/16/11/11/35/38/38、forbid全0；候选彼此的type2/1/0配方为0行。只说明所选组合无配方，不能称本环境合成不可用。所有SQL lease已released，控制台正常退出，无网关/游戏会话，仍offline270、角色及资产不变。
T651原028840f→129bf4d、T653原9f2b082→7ecb4d0已集成并停工；root执行适配711e5e5已接API/owner/BE/A3/共锁/恢复历史，生产配方provider仍None且capability仍read_only，尚不开放实际A0。T654独立复核发现同profile_id内容漂移guard遗漏，root冻结完整profile并增加零发送回归。实际技巧经验前像/成长和保存尚未接验，不能冒称完整合成。
sh scripts/test.sh本轮完整exit0：5348Python/214.706s及后续全部Node/资源检查，资源skip0。运行从711e5e5对应工作树启动，过程中仅T650元数据修正另行集成；该修正14专项0.127s单独复核，执行profile修复后12专项0.288s通过，不冒称整条默认绑定最终单个新commit。报告evidence/t652-regression-01.json。
下一最小缺口为当前宠物的可匹配伙伴配置（不能局限七种互相组合），随后自然取得异性核心并查询真实有效组合；保留配方优先级/原规则。已验C1入口不重复跑，地图及移动沿已验路线。

本批T650/T651/T653限定交付已审并停工，三个任务树/临时分支/附件已验清；每个原→集成完整binary补丁逐一相等，完整bundle先验证，无独有var产物，见evidence/pet-synthesis-execution-preparation-cleanup.json。T654只读审查无树。保留T613/T625未验原正向driver、main和主集成分支。执行实现只离线验收，真正合成及技巧/存档仍未完成，不用清理状态代替功能验收。

## 当前活跃任务 · T655/T656
共同基线6d5fad5；两工作树已关联。T655 codex/t655-synthesis-partners：只改有限只读配置工具/专项/任务，复用已验schema，查询当前四宠资源/种族的其他匹配伙伴及必要结果数值，不重复已验三metadata流程。T656 codex/t656-synthesis-technique：只新增有限原消息/技巧数组证据、纯解析模块/专项/任务；不改公共entry/standalone/UI，先确认真实数组消息和索引域，禁止猜offset。两者无任何真实操作权、凭据/配置/缓存/进程访问，root保留全部公共接线及实服/SQL执行。
已集成执行模块保持providerNone/只读能力，没有真实A0或虚拟资产消耗。后续先审接伙伴/技巧必要证据，再准备自然异性核心的可操作完整合成。任何外部材料缺口保留完整范围，不以只读/离线完成代替总目标。
