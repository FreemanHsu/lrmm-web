# 当前任务与运行状态

完整1707网页客户端复现仍未完成；范围FEATURES.md、约定CONTRACTS.md。按玩家入口/权威结果/相关异常闭环交付，复用已有可靠证据，不重复迁移或无关大规模检查。最近历史tasks/T553-current-history.md、T552-current-history.md。

## 仓库与授权

/Users/jun/Repos/lrmm-web，codex/1707-complete-client，HEAD以Git为准；main143063a保留，无remote。root唯一真实游戏/API/SQL/浏览器/进程/配置/缓存操作权；短期agents只在独立树做离线分派文件。用户授权所有测试服虚拟资产使用，不逐笔再问；仍不现实付费、不删除重置存档、不DB/服务端/GM写入、不影响无关玩家、不公开服务。

## 当前实际：offline156

T553实际dbca784ebdb58a9390b978ce13f33186cd84ab0d，直接production session154一次新3704×1购买，真实85槽12从2→3单证（尚无BE、钱包仍9100）后断开自有zone，唯一自动155重入66/六67/68确认钱包4100/槽12×3；旧model/cache/last/world收据始终unconfirmed，prior_session=true，不由新快照补ACK。观察3212.863ms无重发，normalclose155→offline156/retry1/zerozone。单9D、单9B、两69、零72，原13槽除目标count外/六宠/装备/成长/技能/任务保持。root核67来源全部与提交一致、原85/新66和68/事件/资产及关闭，evidence/t553-root-verification.json与t553-stack-purchase-recovery-01。wrapper20529 exit0、自有SSH转发清理，五端口18800/34005/33286/33167/33168 free；无HTTP gateway/在线role/SQL。registry156ready，var/t553-root-lease.json released；当前输入evidence/t553-offline-final-state.json（SHA见根证），旧153非当前。

slot2 1707120702/type0；154/155实际66均确认057/[86,90]。lv6 HP22/22 MP15、自由点24/SP1/技能1lv1已分4；六口袋宠0..5，无出战宠/装备/任务。钱包4100；仓库GP4199989900和容量60/60/空物品宠物为T552最近实际F8，T553未重开仓库，不冒称新目录；T554已核当前selected保存一致。两余额预期和4199994000。

原槽0:8326×1、1:8593×99、2:8115×10、3:5904、4:5905、5:5906、6:5907、7/8:5908各1、9/10:5909各1、11:5910保持；槽12普通3704×3、五附加字段0，首空13。完整最新public取T553报告before_normal_close.state。

已执行UUID：T552取款dbb3a694-c0c0-41a1-9727-1e3acbb54858、购买762707b4-e27d-45d1-a3ec-23aa27088e72；T553购买97ca6759-7919-4f58-af22-36733805972a。均禁止重发或补偿。T553旧购买收据不能改成confirmed。宠物永久serial最新T554 SQL与T541一致六口袋7716543578150952967..972（宠5为972），charserial7716523971272904706；本轮T554已在2aee38d上一次freshconsole执行11固定SELECT并正常退出；29来源current/Git、13次registry156字节守卫、全部数字行根重验通过，evidence/t554-root-verification.json。最终selected保存钱包4100、store4199989900/state5、13槽（3704×3/serial0合法）、六宠永久serial与位置/resource、空库一致，不声称全成长/原子性，也不补旧购买ACK。主角slot0/slot1均未操作，历史状态见前述接力文件。

## 已验子范围与待验

普通购买通用模型/会话/正常数量UI+原版至少1空槽门禁已接；仅806/3704可信普通生成profile，9C动态价格/槽位/税、server结果、未知不重发。T552-02实际Chrome正常3704×2/10000GP新槽12、先仓库取10000、两75/取消零POST/数量4不足禁确认/同会话refresh零重发/正常153通过；根核真实原85/BE/F8和画面。首次01规划候选过窄失败零72/零经济保留，扩3..15合法候选后02通过。T553本次合堆购买真实85单证恢复通过，直接API/session证据，不重复称Chrome。当前最终selected SQL保存已通过，其他拒绝/切点/商品/零价/税/随机时效/多行等保留范围；不称完整商店或客户端完成。

T549独审/T551空槽规则、T547离线Chrome原门禁证据复用。最新完整默认a12b5c1：4628Python/149.345s及全部默认Node/资源/地图通过无skip，evidence/t555-default-regression.json；此前282988b为4560Python。T551后143Python/48JS、3704profile后144Python。T552root10专项；T553root11专项0.909s；T554root12专项0.497s通过。本次默认未包含后续T556/T557尚未集成交付。

## 当前子任务与下一步

T553 /Users/jun/.codex/worktrees/t553/lrmm-web、codex/t553-stack-purchase-recovery：5151bde→0d1109f已集成，root额外dbca784加自有SSH生命周期wrapper并指纹；agent停工，真实恢复root已验，已在本里程碑核补丁等价/归档bundle后清树、分支及附件。无独有var产物。

T554 /Users/jun/.codex/worktrees/t554/lrmm-web、codex/t554-purchase-save-observation：9533ffd→bc2f15c已集成，agent停工。固定11SELECT/单freshconsole/零retry，仅选定身份、钱包/storeGPstate、13物品字段、六宠serial与空库。root已绑定实际T553/offline156/count3执行通过，command34274 exit0/11 SELECT/正常console退出，var/t554-root-lease.json released。绝不写DB或用SQL补旧ACK；已核补丁等价并归档bundle，清树、分支及附件。

T555 /Users/jun/.codex/worktrees/t555/lrmm-web、codex/t555-service-npc-appearance：0c11fdd→1148754已集成、待视觉验收，agent停工。两服务NPC84→np004/90→np044原外观；root29专项通过（8 unit/21 assets，无skip），已独占定向重建web正常缓存并更新assets-manifest，旧5NPC完整actor/PNG保持，evidence/t555-root-cache-build.json。20独有文件已复制核验var/milestone-archives/t555/source-assets，原树保留。T556实际离线Chrome774绘制检查已通过；尚无新实服视觉结论。

T556 /Users/jun/.codex/worktrees/t556/lrmm-web、codex/t556-service-npc-browser：e33991b→e06b942已集成，agent停工。root10单元0.013s和实际离线Chrome01通过：84/90分别324/450次生产绘制、12原帧RGBA/锚点/时钟匹配，227来源/42Git源及两截图根核；browser/staticserver均关闭，evidence/t556-root-verification.json。纯offline/synthetic，未实服；保留树及独有var/t556-unit-01待本里程碑统一清理。

T557 /Users/jun/.codex/worktrees/t557/lrmm-web、codex/t557-service-npc-live：88bd08d→8ba11f2已集成，agent停工。root8离线专项0.166s通过，真实正常UI仅login/select/logout及鼠标相机拖动，保护完整资产/零移动经济/正常清理。准备root独占fresh156→157→158检查NPC84/90及刷新；当前仍156未执行，真实操作记录var/t557-root-lease.json（开始时创建）。

T558 /Users/jun/.codex/worktrees/t558/lrmm-web、codex/t558-quest-playable-entry：a3f8fb1→7a6808d已集成，agent停工，root重新运行有限提取工具与47568B源证逐字相同。选定任务1「传说的序章」057 NPC210德比→003三怪掉落物品354/355/356→返回12提交；脚本不扣珠、不实际发3000GP（原文保留），实际状态/隐藏switch仍服务器决定。当前部署/实服任务未验，不把静态来源当运行成功。无独有var，待里程碑清理。

T559 /Users/jun/.codex/worktrees/t559/lrmm-web、codex/t559-map003-playable：基线4c57d7a，活跃。按任务1玩家路径接003原地图构建，独占tools/build_world.py/map_registered_regions.py/map-registered-regions.json/build_playable_maps.py及新003专项/任务/源证。只写自身var/t559-assets，复用既有解析/region/metadata机制；无web/网关/root缓存及真实操作权。root后续接网页路由、正常缓存及实服入图，不宣称未验支持。已协调扩大8个既有map测试文件的集合兼容更新，旧四图断言保留；gateway map_collision manifestSHA和web map-collision白名单由root后续统一更新。

每里程碑核停止/完整binary patch等价及精确独有提交/无独有未存成果，归档必要var和verified Git bundle后清树/临时分支/附件；保留main、root、活跃/待验/用户分支。T552已清，evidence/t552-worktree-cleanup；T553/T554已清，见evidence/t553-554-worktree-cleanup；当前保留root、待验T555及待清T556/T558、待验T557及活跃T559树，不重建旧树，不推送或重写历史。
