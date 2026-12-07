# 当前任务与运行状态

完整1707复现仍未完成；FEATURES列范围，CONTRACTS列公共约定。优先完整玩家流程，复用可靠证据，具体未知点才继续研究。历史详见tasks/T569-current-history.md、T560-current-history.md。

## 仓库、授权与操作权
主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client，HEAD以Git为准；main143063a保留，无remote。root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作权。所有测试服虚拟资产已授权，无须逐笔询问；不现实付费、不删除重置存档、不改DB/服务端/GM规则、不影响无关玩家、不公开服务。每里程碑清理已停工/集成/验收且必要产物已归档的工作树与临时分支；核精确独有提交、完整补丁等价及独有var，不仅看祖先关系。

## 当前实际：offline168
T569实际01冻结cda70de82f7360f0400f0656ddef38e1eccda800：fresh165→166正常slot2新66确认057[177,87]，一次真实75到[169,89]；当前NPC210为5:20/[163,89]。正常1..5→6预览取消零POST后领取一次，42/1/1与原A7确认；重开1→12缺三珠提交一次被原A7拒绝、无额外42。刷新零POST，一次自有resync关闭attempt166，新167的43保持task1=1，旧拒绝收据prior_session不补ACK；正常logout关闭attempt167→offline168/retry1。实际终点057[169,89]。

root核207源/148Git/84静态、47原非认证包、两完整66、两43和一42、八A7，完整其它资产不变，目视领取/拒绝/恢复三图。原driver首次预览截图被第二次覆盖的缺口保留；8存留图可核，取消另有零POST证据，后续命名已修复，不重做领取。证据evidence/t569-root-verification.json及t569-quest-live-01，终态t569-offline-final-state.json；可离线运行tools/review_quest_acceptance_live.py。driver62639 exit0；确认offline168后只停止自有idle35951，wrapper65651 exit143，五端口free；var/t569-root-lease.json released。当前无网关、在线角色或SQL会话，registry168ready按需重核。

角色slot2 1707120702/type0/lv6，HP22/22 MP15、free24/SP1、技能1lv1已分4；钱包4100，无装备/出战宠，六口袋宠0..5。任务1进行中，三珠354/355/356均0。最新完整public在T569报告before_normal_close.state。原槽0:8326×1 duration10800、1:8593×99、2:8115×10、3:5904、4:5905、5:5906、6:5907、7/8:5908各1、9/10:5909各1、11:5910；槽12普通3704×3/五附加字段0，首空13。完整其它资产与T560/T557保持。

最新selected SQL仍T554：charserial7716523971272904706；六宠serial7716543578150952967..972（resources208,208,208,341,327,278）；仓库GP4199989900/state5/60×60/空物品宠物库。T569没有新SQL；本轮T572仅新增任务日志/隐藏开关SQL，不重查其它资产。未操作slot0/slot1。

已用请求禁止重发：T569accept e427ef8e-923c-4375-a720-76f01d98d5aa，submit e2abb611-d2e8-4763-8740-f8736302a99a；T552取10000 dbb3a694-c0c0-41a1-9727-1e3acbb54858、买3704×2 762707b4-e27d-45d1-a3ec-23aa27088e72；T553买×1 97ca6759-7919-4f58-af22-36733805972a。旧收据不得由新快照补ACK。

## 已验范围与下一步
T559/560/561已验原003资源接入、057↔003实际B0往返、小移动/刷新/恢复；仅入口通道，非全003战斗。T563原NPC210及三怪149/201/252资源已全引用检查、缓存接入；NPC210实际可见，三怪实际表现仍待。T567已集成任务会话/正常UI/共锁/SSE/当前状态，87451fb完整默认4720Python/150.075s及全部Node/资源/五图无skip通过；之后仅增加验收工具、文档及截图命名修正，无新生产变更，不重复全量。

T56486ecc33→56d345e；T565c58c145→aec58b4、c1f76042→880e669；T568c9b1aae→ec72001；T569df89005→7a893db。有限交付已由root离线/真实Chrome/本次实服验收，四agent均停工，四树/临时分支/附件已于本里程碑安全清理；完整任务未因此完成。T566独立审查无可证实接线缺陷。T568明确合成Chrome7组/8图，T569真实证据独立。

T570已确认双表保存：u_QuestLog公开日志，u_hero_quest隐藏开关；固定原源/有限只读查询在tasks/T570-quest-save-scope.md。下一步补任务1限定SQL保存观察，然后进入003真实三珠自然采集/成功提交。没有before SQL不可声称隐藏switch增量。原Lua完成不扣珠、不实际给3000GP。

T571只读短任务已停工：复用现成003地图/原出生区域、T560导航与T415战斗，不重查资源；lv6裸装对三任务怪战力未知，需要有界真实观察。发现普通拾取目前无当前drop generation绑定和85+本人87合并收据；下一批补最小生产缺口并准备自然采集。随机未掉落必须保留未完成，不伪造/改概率。详细交付落tasks/T571-quest-collection-route.md。当前无活跃agent；root统一下一批接口与分派。

T564/T565/T568/T569清理完成：五个独有提交完整二进制补丁逐一等价，全部工作区干净且无独有var，verified完整Git bundle保留var/milestone-archives/t564-569；证据evidence/t564-569-worktree-cleanup.json。仅保留main与主集成分支，未推送/重写。

## 当前活跃任务（共同基线a5e6602）
- T572树/Users/jun/.codex/worktrees/t572/lrmm-web，codex/t572-quest-save：仅新任务1有限只读SQL工具/纯测试/任务说明，禁止联网与凭据；root后续唯一实跑。
- T573树t573，codex/t573-ordinary-pickup：仅新ordinary_pickup纯模型、session mixin及专项测试/任务文档；root独占standalone/history/公共接线。
- T574树t574，codex/t574-ordinary-pickup-ui：仅gameplay-ui.js与专用Node测试/任务文档；保持核心分支，普通代次绑定/双证提示/取消恢复。
三者无联网/Chrome/SQL/API/进程/配置/registry/共享缓存操作权，root当前仍offline168无服务。共同POST/API契约见CONTRACTS新增暂定段；新代码交付先待验收。主agent同时准备集成点及有限自然采集步骤，不重复已验领取。

T572已集成7ea25d8→5cb8426，root8纯测试及实际01五固定SELECT通过：任务1 state1/start1796684025/end0/end_count0，switch1000=1/time0，7/8缺行；27源/12列metadata/身份前后/正常console退出已核。没有SQL前态，不声称隐藏增量。证据evidence/t572-root-verification.json，lease released、无SQL/网关、offline168保持。T572停工树保留到当前批统一清理。T574cc0d651→552899a、285cbc6→7a3b867已审查集成并过ordinary/core/inventory Node；真实history envelope缺陷已修，仍待后端/Chrome/实服集成。T573当前实现后端，T576基线6236d70独立树codex/t576-ordinary-pickup-browser仅编写新离线Chrome driver/纯测试/task，禁止自行Chrome联网；root独占实际执行。尚未启动新生产网关，前后端接线待T575。

T575 root已接T573普通pickup会话与Standalone packet-tail/history/生命周期/共享锁，45普通+16core+5gameplay+5Connection取消专项通过；完整默认/Chrome/实际采集仍待，不启动新游戏直到后端前端一起验收。T573已停工，T5768aae13f仅离线Chrome driver交付待root审查集成/实跑；所有agent当前停工。下一步独立复核、完整默认及Chrome，然后有限003自然采集。

当前补充：T572/573/574/576与T577复核均停工；T578基线1a79f4f独立树codex/t578-quest-collection-live仅新有限采集driver/纯测试/task，禁止实服操作。root全量01发现10失败，已修共享锁检查顺序/独立import测试，详T575；下一次完整默认02待。T576离线Chrome01实际8组/11图已归档，补矛盾恢复提示后02待。当前仍offline168，无服务/SQL，不以模拟样本声称真实采集。
