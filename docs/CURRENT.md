# 当前任务与运行状态

完整1707复现仍未完成。主库 `/Users/jun/Repos/lrmm-web`，集成分支 `codex/1707-complete-client`，HEAD以Git为准；main143063a保留、无remote。统一范围FEATURES、公共约定CONTRACTS。阶段过程见tasks/T615-current-history.md、T618-current-history.md、T616-current-history.md；原failed/partial报告和旗标不改。

## 唯一操作权与授权
root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。用户全部测试服虚拟资产使用授权长期有效，无须逐笔审批；无现实付费、删除/重置存档、DB/服务规则/GM修改、无关玩家或公共暴露授权。
**当前无网关、无实服、无SQL。** 最新offline249/retry1，closed_attempt248，login/manager/zone全部complete。自有T634 PID96027已停、wrapper90292退出143，var/t634-root-lease-01.json released。下一网关须重新确认fresh249/retry0/last_closeNone，不把历史terminal当当前连接。
**任务2已实际提交完成；绝不可再次提交或自动打开已完成NPC251（choice1会写switch10）。** 后续仅重入/刷新/恢复及存档核验。

## 当前角色与资产
专用slot2 **1707120702** / type0 / serial7716523971272904706，地图017；完成后新66与恢复均确认[136,79]。Lv14、HP56/56、GP1719915、free44/SP9、skill1lv1 allocated4。任务1=2、任务2=2；无装备，槽0/1角色未操作。主人XP不在新66暴露，不冒称保存已核。
12占用背包槽：0=8326×1 duration10800；1=8593×99；2=8115×9；3..6=5904..5907各1；7/8=5908各1；9/10=5909各1；11=5910×1。普通3704槽12早已使用；本批357×1入同槽后已被任务提交真实消耗，当前槽12空。不可重跑旧T616准备或T615提交。
无出战宠，六只均口袋。slot0 resource208/Lv17/variant0/HP68/132、XP36569/base30753/next39848；其余1..5资源208/208/341/327/278、Lv16/16/38/38/35、variant1保持。T626已完成固定8SELECT：任务2 state2/end_count1/end1796703708，switch9 count1、10缺行；完整12槽/GP1719915/空装备与恢复快照一致。其他地面物品未拾。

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
- **T634实际冻结57aaeb1通过**：247正常背包5904槽3/5905槽4交换，真实双85；取消零POST/刷新零POST；248新66/六67/68/43确认交换后保存，再明确新UUID双85换回原位；正常offline249。root核24非认证原包、全部源/静态/截图及完整资产，evidence/t634-root-verification-01.json。无移动/NPC/战斗/消耗，GP1719915/六宠/任务状态保持。首85中断、第二次交换最终存档/serialSQL未验。
- T634原5614094→57aaeb1，15专项0.529s通过，已停工；T633已停工。T635已只读独核实际交换通过并停工，见tasks/T635-swap-review.md。
- 当前T633/T634树保留至交换异常恢复里程碑，不按正常两次交换宣称全交换已验收。T636活跃离线实现：/Users/jun/.codex/worktrees/t636/lrmm-web，codex/t636-inventory-swap-recovery，基线5f6afe4。仅新增test_inventory_swap_recovery.py、test_inventory_swap_recovery_driver.py及任务记录；复用T118/T128原source85切断机制，禁止实服/配置/缓存和生产文件修改，root独占实际操作。
- T637有限只读收束已完成：T627历史恢复图已显示197/247/256，root目视复核；023临时标记精确为NPC39/223，不是四怪未接。T638活跃树/Users/jun/.codex/worktrees/t638/lrmm-web（codex/t638-map023-npc-art，基线cbb05a8）仅补39/223原np005资源与39已知SCT布局、专项/独立产物；不开放其业务，不写主缓存，不进行实服。继续复用已验路线，不深入受阻006。

## 当前回归
最近整条默认exit0仍1917a58（5132Python及后续Node/资源skip0）。当前ecfeed1的sh scripts/test.sh：5191Python全部通过190.448s，随后旧HUD测试仍要求已移入debug的代次文字而失败；保留原exit1。生产HUD未改，仅修正测试显示约定、保留全部增长与旧epoch断言；从该项到脚本末尾的所有Node/图标/缓存地图步骤续跑exit0、资源skip0。另129背包Python/42转移UI组、inventory UI、play-shell通过。详evidence/t633-regression-01.json，不能冒称重跑整条默认exit0。T634普通swap正常/刷新/恢复已实测，单证中断/serialSQL未验。

## 下一步与里程碑清理
1. T636交付后root审查/集成/专项，使用T634末态绑定fresh249的新完整入图先核复位保存；唯一swap首85受控切断→恢复后两槽交换完成、旧收据仍未确认→正常下线。未知不重发、不自动换回。
2. 按需复用固定只读存档查询核新布局及已有T626两件serial连续性，不扩展数据库或研究范围。
3. 完成交换异常恢复里程碑后清理已验收T633/T634/T636树。必要证据/var与完整bundle先归档，停止使用、binary补丁等价/实际集成、clean/no unique成果均须核。

任务2里程碑已清T600/T615/T618/T624/T626/T627/T630七树/分支/附件（evidence/quest2-milestone-cleanup.json）；完整bundle保留，无独有var丢失。历史T606/T599/T605/T609/T610/T612/T616/T617也已清。本次地图资源收束又清T604/T614两树/分支/附件：65/61归档文件（含manifest）逐字节一致，完整bundle先验证，原→集成binary补丁相等，见evidence/map023-assets-cleanup.json；剩余视觉范围保留于主库，不依赖旧树。当前保留T613/T625原正向driver未验、T633/T634当前交换里程碑、活跃T636/T638；main及主集成分支保留，不推送或改历史。
