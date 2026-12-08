# 当前任务与运行状态

完整1707复现仍未完成。主库 `/Users/jun/Repos/lrmm-web`，集成分支 `codex/1707-complete-client`，HEAD以Git为准；main143063a保留、无remote。统一范围FEATURES、公共约定CONTRACTS。阶段过程见tasks/T615-current-history.md、T618-current-history.md、T616-current-history.md；原failed/partial报告和旗标不改。

## 唯一操作权与授权
root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。用户全部测试服虚拟资产使用授权长期有效，无须逐笔审批；无现实付费、删除/重置存档、DB/服务规则/GM修改、无关玩家或公共暴露授权。
**当前无网关、无实服、无SQL。** 最后offline242/retry0；closed_attempt241，login/manager/zone全部complete。自有PID89100已停、wrapper93287退出143，var/t615-root-lease-02.json released；旧PID87986/87163/84961/82766/79712/75912也已停。下一网关必须重新只读确认fresh242/retry0/lastcloseNone，不能拿历史terminal当新网关。
**任务2已实际提交完成；绝不可再次提交或自动打开已完成NPC251（choice1会写switch10）。** 后续仅重入/刷新/恢复及存档核验。

## 当前角色与资产
专用slot2 **1707120702** / type0 / serial7716523971272904706，地图017；最后实际native保存候选[137,79]/[136,79]，新66位置待核。Lv14、HP56/56、GP1719915、free44/SP9、skill1lv1 allocated4。任务1=2、任务2=2；无装备，槽0/1角色未操作。主人XP不在新66暴露，不冒称保存已核。
12占用背包槽：0=8326×1 duration10800；1=8593×99；2=8115×9；3..6=5904..5907各1；7/8=5908各1；9/10=5909各1；11=5910×1。普通3704槽12早已使用；本批357×1入同槽后已被任务提交真实消耗，当前槽12空。不可重跑旧T616准备或T615提交。
无出战宠，六只均口袋。slot0 resource208/Lv17/variant0/HP68/132、XP36569/base30753/next39848；其余1..5资源208/208/341/327/278、Lv16/16/38/38/35、variant1保持。新提交后无SQL，其他地面物品未拾。

## 已验证闭环与当前边界
- T616冻结94e9248：正常UI3704回血、8115复活10→9、召唤；原driver因active67 budget3→0 failed，root65原包/全资产/T622独审限定接受，不改failed。T616/T617工作树已验清理。
- T618 actual01/02：真实宠物单独击杀、主人/宠物成长、自然357、正常收回与重入。actual02冻结988aef2，root89原包确认宠物Lv17/XP33969及召回/reentry。原partial半血分类先后已修，不冒称原driver成功。
- T625冻结75f3771：232重新入图原叶子已不在，零移动/战斗/拾取，safeoffline233。33原包全资产根审，无叶子分支通过；未伪造拾取。
- **T627冻结5ffc2b6真实完整采集通过**：234正常召唤，BC59/BD60→67达到门槛，actor0一次击杀197，宠XP36569、GP1719915；收回、恢复235、两个真实75、唯一本人87+85+currentconfirmed，357槽12×1。offline236。245原包/全资产/源/截图根审及T628独审通过。恢复在拾取前，保存由下次T615新66/68真实确认。见evidence/t627-root-verification-01.json，tools/review_pet_collection_cycle.py。
- T615 actual01冻结e238c56：237新023核叶子保存，32真实75，经238/059入239/017。神树中心格flags7，driver错误寻中心失败，零NPC/经济；safeoffline240。root397原包/三图/全资产/关闭证明见t615-root-verification-01；原failed/false/poisoned保持。a0574a1启用既有NPC邻域路径并允许根审017续跑，不重走已证两图。
- **T615 actual02冻结a0574a1真实提交已完成**：241两次75接近、菜单1、取消零POST、唯一choice32；原42任务2=2、85清槽12、原A7与confirmedreceipt `3f1a8744-4b50-44ea-9902-e4201b6bf819` 齐全，GP1719915与全其他资产保持。driver随后错误要求42/85 protocol诊断而failed；生产只emit对应typed事件/计数。原failed/unresolved/root_action标志保留，root15原包重放ConsumptionQuestIntent独立确认经济已完成，见evidence/t615-root-verification-02.json及tools/review_quest2_submission.py。当前仍未完成提交后刷新/恢复/SQL，不能把整个任务2或全客户端标完成。

## 当前并行任务
- **T630活跃离线**：`/Users/jun/.codex/worktrees/t630/lrmm-web`，codex/t630-completed-quest-recovery，base93b8621，仅新增completed_recovery driver/unit/task。只从根审实际02启动新login/select、新66/67/68/43、硬刷新零POST、一次resync、logout。禁止NPC/移动/经济。报告tool=T630，historical_submission明确来自旧报告，当前quest_action.operation必须None，不用新43/68补旧ACK。root负责实跑。
- **T626活跃离线续项**：原t626树、原四文件归属；54b5c76已集成7daa23f。适配T630真实恢复报告+明确旧提交来源，保留原T615正常成功路径；固定8SELECT不变。待实服恢复正常闭合后root执行一次只读存档核验。
- **T629已只读复核通过并停工**：actual02十五原包、完整资产与关闭独立相符，tasks/T629-submission-review.md；不冒称保存/恢复/SQL。
- 其余agent已停工。源码/公共接口由root统筹。新正常HUD把代次/速度/队列诊断移入debug，T627实际截图已查看。

## 当前回归
完整默认冻结1917a58，sh scripts/test.sh整体exit0：5132 Python测试186.968s及所有后续Node/图标像素/缓存地图阶段通过，资源skip0，evidence/t627-default-regression-01.json。此前失败与分段报告保留。
稍后变更分别验证：T626 root11专项1.165s；T62715专项0.779s；HUD语法和play-shell；最新T61533专项4.546s。最后一组使用actual02原typed事件/计数作反例，纠正旧合成fixture虚构42/85诊断形状；不修改真实证据。以上不合并冒称93b8621重新跑过全套默认。

## 下一步与里程碑清理
审查集成T630/T626→唯一实服完成态重入/刷新/恢复→正常下线并停止自有网关→T626固定8SELECT核任务2/end/count、switch9及完整背包/金币/空装备，switch10只观察→证据根审/必要独审→本里程碑分支工作树清理。
清理只针对停止使用、已验收集成、补丁等价/实际集成已核、clean且无独有未归档成果的任务；先保留必要var与完整Git bundle。保留main/root/用户分支和活跃/未验任务，不推送或改历史。T606/T599/T605/T609/T610/T612/T616/T617历史已清。当前T600/T604/T613/T614/T615/T618/T624/T625/T626/T627/T630均保留至本轮对应边界验收；T604/614视觉剩余范围须单独核定，不能因任务2完成宣称全资源一致。
