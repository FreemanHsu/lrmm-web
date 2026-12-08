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
- T634原5614094→57aaeb1，15专项0.529s通过，已停工；T633已停工。T635现仅只读独核实际交换结果，不操作实服。
- 当前T633/T634树保留至交换异常恢复里程碑，不按正常两次交换宣称全交换已验收。root继续复用T118/T128原source85切断机制准备单次交换未明恢复，禁止重发或自动换回。

## 当前回归
最近整条默认exit0仍1917a58（5132Python及后续Node/资源skip0）。当前ecfeed1的sh scripts/test.sh：5191Python全部通过190.448s，随后旧HUD测试仍要求已移入debug的代次文字而失败；保留原exit1。生产HUD未改，仅修正测试显示约定、保留全部增长与旧epoch断言；从该项到脚本末尾的所有Node/图标/缓存地图步骤续跑exit0、资源skip0。另129背包Python/42转移UI组、inventory UI、play-shell通过。详evidence/t633-regression-01.json，不能冒称重跑整条默认exit0。T634普通swap正常/刷新/恢复已实测，单证中断/serialSQL未验。

## 下一步与里程碑清理
任务2领取→自然宠战采集→返程提交→刷新/恢复→选定存档字段闭环已根审。全任务系统仍部分支持；完成后神树隐藏进度和下一阶段保持待做。当前清理已停工且成果已集成验收的工作树，T631已只读确认下一任务3依赖NPC262与显式神树switch10交接；T632实际单次SELECT证实262/type52/map0/x0/y0，console已正常退出；当前常规入口疑阻，未认定全环境不可用，不改服补NPC。T633纯模型原685a87b已集成c3d6182；root已接同API/session/UI与写前全背包复核，129相关Python+42UI组通过。T634独立离线准备正常交换/刷新/恢复/换回驱动，T635独审发现写前误确认并复核修复通过，已停工。无实服操作；root仍独占实际操作。
清理只针对停止使用、已验收集成、补丁等价/实际集成已核、clean且无独有未归档成果的任务；先保留必要var与完整Git bundle。保留main/root/用户分支和活跃/未验任务，不推送或改历史。T606/T599/T605/T609/T610/T612/T616/T617历史已清。本轮T600/T615/T618/T624/T626/T627/T630七树/分支/附件已清理，所有原提交逐份binary补丁相等；T618唯一merge仅合入已在主线的内容，完整bundle均已归档验证，无未提交/忽略/独有var。见evidence/quest2-milestone-cleanup.json。保留T604/T614剩余视觉范围、T613/T625原正向driver未验分支，main/root不动。
