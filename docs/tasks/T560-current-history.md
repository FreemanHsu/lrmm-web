# T560前后承接历史（当前状态见CURRENT）

# 当前任务与运行状态

完整1707网页客户端复现仍未完成；FEATURES.md列全范围，CONTRACTS.md列公共约定。按玩家入口、权威结果及异常闭环推进，复用可靠证据。近期历史tasks/T557-current-history.md、T553-current-history.md。

## 仓库、授权与操作权

主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client，HEAD以Git为准；main143063a保留，无remote。root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作权。短期agents只做隔离分派文件。用户已授权所有测试服虚拟资产使用，不再逐笔审批；不现实付费、不删除重置存档、不DB/服务端/GM写入、不影响无关玩家、不公开服务。

## 当前实际：offline160

T560实际01在83ffaf134e48d535b0afd5c39084fe635f3e6358登录159、slot2进入057[86,90]，四次真实75均通过。到latest cell[122,86]/target[134,87]时离线规划报No new bounded native segment；未进003、未refresh/resync。立即唯一正常logout→160/retry0/close159完整login-manager-zone；资产完整不变。实际保存位置待下次fresh66确认，不把target当存档。保留失败docs/evidence/t560-map003-live-01及t560-root-failure-01.json，最新离线输入t560-offline-final-state.json。Chrome退出、root核offline后只停自有空闲30240，wrapper65383 exit143，五端口free、lease released。driver60505 exit1（失败不能因清理成功改为通过）。T560 agent离线修复规划，root负责续跑实际基线；当前无网关/在线角色/SQL。

前次T557原NPC84/90显示验收及资产依据保留evidence/t557-root-verification.json，不冒充本次003验收。

角色slot2 1707120702/type0/lv6，HP22/22 MP15、free24/SP1、技能1lv1已分4。无出战宠/装备/任务，六口袋宠0..5。钱包4100；完整最新public在T557报告before_normal_close.state，与T553保持。仓库GP4199989900/state5/60×60容量/空物品宠物库为T554最新selected SQL，T557未重开仓库或新做SQL，不冒充新目录；两余额和4199994000。

原槽0:8326×1 duration10800、1:8593×99、2:8115×10、3:5904、4:5905、5:5906、6:5907、7/8:5908各1、9/10:5909各1、11:5910保持；槽12普通3704×3、五附加字段0，首空13。T554六宠永久serial7716543578150952967..972，char7716523971272904706；普通物品serial0合法。未操作slot0/slot1，历史状态见接力文件。

已用UUID禁止重发：T552取10000 dbb3a694-c0c0-41a1-9727-1e3acbb54858、买3704×2 762707b4-e27d-45d1-a3ec-23aa27088e72；T553合堆买×1 97ca6759-7919-4f58-af22-36733805972a。T553旧收据必须保持unconfirmed，不由T557新快照补ACK。

## 刚完成的子里程碑

T555原NPC84→np004/90→np044已接正常缓存，旧五NPC完整actor/PNG不变；root29专项通过。T556实际离线Chrome774次生产绘制零差、12原帧RGBA/锚点/时钟通过；T557实际地图登录与刷新显示通过。仅验上述两NPC的当前地图显示，不称Windows显示等价、全NPC生命周期或全资源覆盖。其它未映射NPC仍明确临时标记。

最新默认7a2f48d：4652Python/149.112s及全部默认Node/资源/五图导航通过无skip，evidence/t559-default-regression.json；已覆盖003接线、T556/T557工具。此前a12b5c1的4628Python及原资源证据保留，不冒充同一次运行。T552真实正常购买、T553真实85单证恢复、T554 selected SQL保存均沿用原实际证据，不重复旧流程。

T558原任务1有限来源已主核：057 NPC210德比(163,89)，菜单链至6领取，003三怪自然掉落普通物品354/355/356，回210的12提交。脚本无等级门槛，不扣珠、不实际发3000GP（原文字仍保留），实际任务42/43与隐藏switch由服务器决定。057 attr101→003 layer103，反向003 attr103→057 layer101。root再生成47568B源证与提交逐字同；当前部署/A7/随机掉落/任务写入均尚未实服，不把研究交付当可玩完成。

## 活跃任务与下一步

T559 /Users/jun/.codex/worktrees/t559/lrmm-web、codex/t559-map003-playable，基线4c57d7a，59e94bd→b057da4已集成，agent停工，待浏览器/实服验收。独占tools/build_world.py/map_registered_regions.py/map-registered-regions.json/build_playable_maps.py、新003专项与任务源证，另获8个既有map tests最小集合兼容更新，旧四图机制断言保留。仅自己var/t559-assets，无共享缓存/网关/web/实服权。003源有限核为256²、498对象、15region、背景0/无suffix；离线preview不当服务器出生点。

root已接gateway/map_collision.py manifestSHA、web/map-collision.js白名单和正常003地图脚本/离线选项；独占定向重建003与五产物原SHA一致，旧四图仅metadata的manifestSHA更新、8atlas/网格/对象保持。五图runtime collision严格消费者、36注册/资源测试、17碰撞会话和Node通行/五图导航通过；003离线48路径4101边/4跟随。evidence/t559-root-cache-build.json记录边界，003独有五产物已复制并核验var/milestone-archives/t559/source-assets。随后接任务210原菜单/任务面板与领取提交结果，实际057↔003移动/战斗/三珠随机样本和相关恢复一起验收；不等全任务盘点才实施。其它完整范围仍在矩阵保留。

T560 /Users/jun/.codex/worktrees/t560/lrmm-web、codex/t560-map003-live，基线b4a176c，e0c63c→329a0d5已集成，agent停工。仅新实际003浏览器driver/unit/任务，离线准备057→003小移动/刷新/一次自有连接恢复→057→正常下线；root执行，首轮159已执行并失败清理160，正离线修复。无经济/战斗/NPC，保护完整资产，动态处理公开map epoch与连接attempt epoch。

T561 /Users/jun/.codex/worktrees/t561/lrmm-web、codex/t561-map003-browser，基线b4a176c。a30d767→56a576b已集成，agent停工，root7单元0.008s及实际离线Chrome01通过。正常dropdown057→003→111→003，四图与五产物hash/完整网格/metadata/正常draw通过；229来源/39Git根核、两003截图目视，server/Chrome全关闭，evidence/t561-root-verification.json。无synthetic hydration/实服动作；保留待003里程碑统一清理。

T562 /Users/jun/.codex/worktrees/t562/lrmm-web、codex/t562-quest-action-model，基线7a2f48d，75a516c→057c5db已顺序集成，agent停工。仅gateway/quest_action.py/tests/unit/test_quest_action.py及任务单；任务1 accept/submit纯42+A7结果模型root17单元0.007s通过，零网络/运行接线。调用前由适配器核完整资产及非目标任务，偏移先finish(conflict)，没有新增双序号observe_world。root后续协调会话五坐标、菜单revision、共锁、去重及真实任务结果；当前尚未开放210写选项。

T555(0c11fdd→1148754)、T556(e33991b→e06b942)、T557(88bd08d→8ba11f2)、T558(a3f8fb1→7a6808d)均停工、集成且各限定子范围主验。T555独有20文件已核并复制var/milestone-archives/t555/source-assets，T556独有单元日志已逐字复制var/milestone-archives/t556/unit；T557/T558无必需独有var。本里程碑已核精确独有提交/完整binary patch等价/无未保存成果，verified Git bundle归档var/milestone-archives/t555-558后清四树、临时分支及附件，evidence/t555-558-worktree-cleanup.json。保留root、待验T559及活跃T560/T561/T562树；保留main/root与用户分支，不推送或改历史。

T563 已停工，e8c1a36→b7e3c2a已集成于 /Users/jun/.codex/worktrees/t563/lrmm-web，基线8e61084，仅NPC210与任务怪物149/201/252资源映射/构建和指定测试；自己的var产物，不能写主缓存或操作实服。T564 活跃于 /Users/jun/.codex/worktrees/t564/lrmm-web，同基线，仅新增QuestActionSession与专项单元；root负责公共接线和验收。两任务均不得在T560实服冻结期间集成。

T563 root39专项20.373s无skip通过；主NPC/怪物缓存重建与原源证所有SHA一致，旧7NPC/15怪物完整actor/PNG不变。manifest定向更新，独有68文件已校验归档var/milestone-archives/t563/source-assets（manifest列67项加自身）。实际显示/任务玩法仍待验，保留树。

T564 已停工，原86ecc33待独立复核与root接线；新QuestActionSession/22离线专项，无实际游戏验证。T565 活跃于/Users/jun/.codex/worktrees/t565/lrmm-web，codex/t565-quest-action-ui，基线5d8d9d6，仅新QuestActionUI/Node专项/任务记录，root拥有index与NPC接线。T566只读独立复核T564真实dispatcher/共锁/恢复链，无修改权及实服权。

默认回归c037134：4692Python/150.690s与全部Node/五图/资源检查exit0、无skip，evidence/t563-default-regression.json。T560修复8fbe6ef→1f90026（任务文档冲突保留两方追加），root19专项1.286s通过，下一轮显式resume-first-failure严格从offline160出发。T566独立复核86ecc33实际dispatcher/A7归属/共锁无可证实缺陷，39纯测试通过；未替代root运行接线或实服验收。
