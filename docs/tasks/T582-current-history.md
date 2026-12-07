# 当前任务与运行状态

完整1707复现仍未完成；FEATURES列范围，CONTRACTS列公共约定。优先完整玩家流程，复用可靠证据，具体未知点才继续研究。历史详见tasks/T569-current-history.md、T560-current-history.md。

## 仓库、授权与操作权
主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client，HEAD以Git为准；main143063a保留，无remote。root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作权。所有测试服虚拟资产已授权，无须逐笔询问；不现实付费、不删除重置存档、不改DB/服务端/GM规则、不影响无关玩家、不公开服务。每里程碑清理已停工/集成/验收且必要产物已归档的工作树与临时分支；核精确独有提交、完整补丁等价及独有var，不仅看祖先关系。

## 当前实际：offline176（T581真实击杀/成长/随机掉落，未拾取）

T581冻结964d59b：fresh174→175新66实际003[148,156]；正常一次普攻当前252/4:258/entry12，实际伤害3/7/7/0/5、6E死亡/HP0。自然70掉落普通4367×1、5904×1、任务珠356×1与kind1核心252/variant1。实际B8角色6→7→8、free34、HP25/25、MP15、技能点3，B6经验1900/base1400/next2100，BE金币4100→56295（+52195；未推公式）。driver固定金币断言错误中止，零move/stop/pickup/resync，一次正常logout关闭175→offline176/retry0。除真实成长/金币外全部13原物品/六宠/技能已学/任务1=1保持。root核214源/155Git/70原包、伤害/死亡/四70/B6B8BE/完整其它资产，evidence/t581-root-verification.json。最后真实75为003[148,156]→[151,155]且战斗位置污染，保存位置待新66；不能用旧player.cell当位置。自有44277已在offline后停止，wrapper143/五端口free/lease released。

已知新增正常UI缺陷：网页顶端摘要仍Lv6，权威world已Lv8；待补增长事件更新HUD。当前任务珠尚在地面历史样本，不在背包；不声称取得或持久化。

以下T580为此前状态（非当前epoch）：

T580冻结f2dc0d1：fresh171→172新66实际003[140,180]，5次真实75至[148,156]；一次resync关闭attempt172，新173完整66/68/43确认003[148,156]/任务1=1/全部资产不变；正常logout关闭173→offline174/retry1。零attack/pickup，脚本报partial/no_current_resource252_in_finite_search。root核214源/155Git/129原包及恢复截图，evidence/t580-root-verification.json。实际事件中252曾在142178等位置，但被driver固定出生框排除；不得以此说服务器没有任务怪。下一次按当前可见实体选择而非出生框。自有43876已在offline后停止，wrapper143、五端口free、lease released。

以下T578为此前失败记录（非当前epoch）：

T578冻结855757e：fresh168→169新66确认057[169,89]，正常B0新003[23,179]/public170，18次真实75移动；随后脚本额外三格避怪门禁因resource5走近旧路径中止，零攻击/拾取/恢复。实际最后75为003[142,182]→[140,180]，最终保存落点待下一新66核，不能用旧player.cell23,179或target冒充存档坐标。全部原资产/HP22/GP4100/任务1=1不变；正常logout关闭attempt169→offline171/retry0。root源/静态/18wire/327非认证包/完整前后资产已核，evidence/t578-root-verification.json。自有43163在offline后SIGTERM、wrapper143、五端口free，lease released，无网关。

以下T569为此前可靠资产与任务基线，当前连接epoch以上段为准：
T569实际01冻结cda70de82f7360f0400f0656ddef38e1eccda800：fresh165→166正常slot2新66确认057[177,87]，一次真实75到[169,89]；当前NPC210为5:20/[163,89]。正常1..5→6预览取消零POST后领取一次，42/1/1与原A7确认；重开1→12缺三珠提交一次被原A7拒绝、无额外42。刷新零POST，一次自有resync关闭attempt166，新167的43保持task1=1，旧拒绝收据prior_session不补ACK；正常logout关闭attempt167→offline168/retry1。实际终点057[169,89]。

root核207源/148Git/84静态、47原非认证包、两完整66、两43和一42、八A7，完整其它资产不变，目视领取/拒绝/恢复三图。原driver首次预览截图被第二次覆盖的缺口保留；8存留图可核，取消另有零POST证据，后续命名已修复，不重做领取。证据evidence/t569-root-verification.json及t569-quest-live-01，终态t569-offline-final-state.json；可离线运行tools/review_quest_acceptance_live.py。driver62639 exit0；确认offline168后只停止自有idle35951，wrapper65651 exit143，五端口free；var/t569-root-lease.json released。当前无网关、在线角色或SQL会话，registry168ready按需重核。

角色slot2 1707120702/type0/lv6，HP22/22 MP15、free24/SP1、技能1lv1已分4；钱包4100，无装备/出战宠，六口袋宠0..5。任务1进行中，三珠354/355/356均0。最新完整public在T569报告before_normal_close.state。原槽0:8326×1 duration10800、1:8593×99、2:8115×10、3:5904、4:5905、5:5906、6:5907、7/8:5908各1、9/10:5909各1、11:5910；槽12普通3704×3/五附加字段0，首空13。完整其它资产与T560/T557保持。

最新selected SQL仍T554：charserial7716523971272904706；六宠serial7716543578150952967..972（resources208,208,208,341,327,278）；仓库GP4199989900/state5/60×60/空物品宠物库。T569没有新SQL；T572已新增任务日志/隐藏开关SQL，不重查其它资产。未操作slot0/slot1。

已用请求禁止重发：T569accept e427ef8e-923c-4375-a720-76f01d98d5aa，submit e2abb611-d2e8-4763-8740-f8736302a99a；T552取10000 dbb3a694-c0c0-41a1-9727-1e3acbb54858、买3704×2 762707b4-e27d-45d1-a3ec-23aa27088e72；T553买×1 97ca6759-7919-4f58-af22-36733805972a。旧收据不得由新快照补ACK。

## 已验收与当前范围

- T560：原003资源接入、057↔003实际B0往返、小移动/刷新/恢复已验；不是全003战斗。T563原NPC210与怪149/201/252缓存已接。
- T569：任务1实际领取、缺三珠拒绝、预览取消、刷新/恢复已验，详上文。任务1齐珠成功提交及其它任务仍待。
- T572：实际一次只读console/五固定SELECT，日志state1/start1796684025/end0/end_count0；switch1000=1/time0，7/8缺行。身份前后/12列schema/27源已核，证据evidence/t572-root-verification.json。无SQL前态，不声称隐藏增量；其它资产SQL沿T554。
- T575：普通拾取升级当前drop代次/UUID/写锁重验/实际85+本人87双证、迟到矛盾恢复提示、共享锁及历史收据。50普通专项、8SQL工具纯测试、Node与实体代次专项通过。真实本版本普通采集仍未验；历史6162/107不冒充本次。
- T576：离线Chrome03在a02c5ee生产网页上10组/13图/7合成API通过，两处矛盾提示root目视。02因一次资源连接重置失败，保留报告；03新增URL诊断，无失败请求/console错误，未削弱断言。证据evidence/t576-root-verification-03.json。全部合成，不是实服或存档证明。
- 完整默认01在1a79f4f失败10项：9共享锁检查顺序、1import闭包测试污染，已修；a02c5ee完整默认02已通过4796 Python/152.973s及后续全部Node/资源/地图/轨迹检查，无阶段skip，证据evidence/t575-default-regression-02.json。01失败记录保留。

## 活跃任务与归属

仅T578活跃：/Users/jun/.codex/worktrees/t578/lrmm-web，codex/t578-quest-collection-live，共同基线1a79f4f。只编写新的有限真实采集driver/纯测试/task，不运行Chrome/网络/API/SQL/服务，不改生产和共享缓存。root已在a02c5ee提供entity.entry_generation，三种新entry递增，78/6E保持，绑定epoch+key+代次+resource。

T572/573/574/576和T577复核均停工；前四树/分支已逐提交完整补丁等价核对，无独有var、均clean；完整bundle验证后已清理四树/临时分支/附件，证据evidence/t572-576-worktree-cleanup.json。T578活跃树保留。main和root主分支保留，无remote。T564/565/568/569已在a5e6602清理，T559–563已在1437dd2清理，不重复处理。

## 下一步

1. 默认02、Chrome03与四子树清理已验收归档，不重复无变化的全量回归。
2. 审查集成T578有限driver；root确认端口/registry168/专属lease/冻结源码后运行一次003自然采集：正常入口、真实移动、最多3目标×20秒、80移动、3单次普通拾取、1恢复；半血停止。
3. 自然结果未出现只记录partial，不改概率、不无限刷、不伪造样本；若未知意图只恢复/关闭自有连接，不重发。实际新66未公开的三经验字段不得以缺失补0或声称保存通过。
4. 继续三珠成功提交、相关保存与其它完整功能，整体1707复现远未完成。

本阶段历史与失败解释：tasks/T575-current-history.md、T575-ordinary-pickup-integration.md、T577-ordinary-pickup-review.md。公共接口见CONTRACTS；完整范围见FEATURES。

T578首交付a9273e5/13纯测试已停后续接有限修正；T579独立只读复核发现临发旧state、HTTP等待未计20s、自动恢复后cleanup继承三问题，任务详T579。root尚未集成/启动网关，T578仅修这三项再交，不扩大研究；T579已停工。registry168ready与五端口free已重核。

T578 a9273e5/91eff79已顺序集成2ba6a55/b09fb76，root16纯测试通过；T579三处限定修正已审，临发观测非原子限制保留。T578已停工，树待实际验收，不清理。root准备本次实际01，唯一操作者root，slot2 1707120702，起点offline168/057[169,89]，不重做任务领取；按T578有限计划移动/最多三战三拾取/一次恢复/正常关闭。启动前冻结本提交、源指纹与PID，私有lease记var/t578-root-lease.json，运行结果var/t578-quest-collection-live-01。任何失败先保留并精确关闭自有连接，不重发经济意图。

T578实际01未通过采集，失败是driver额外动态3格避让与已发送路径混用，非已证生产寻路故障；原生路径142182→141181→140180 statusok，普通resource5当前141183触发。下一次取消driver额外怪物距离禁行，保留原地图碰撞/门禁、当前目标绑定和半血停止；从当前003新66恢复继续，不重走057。root归档失败后准备有限续跑修正，不停止总目标。

T580 root已为现有driver增加只接受T578证据的offline171续跑，初始新66要求003与最后实际native段一致；去除额外动态避怪墙，保留原地图与半血门禁。待18专项后冻结新HEAD，root唯一实跑；其它agent停工，T578树仍待最终验收。

T580实际partial已归档，已确认新003保存/五次移动/真实恢复；仍无攻击/随机/拾取。下一步去除driver固定出生框筛选，按当前resource252+entry代次+距离/native路径选择，从offline174/003148156继续。保留半血与有限预算，未把任何未完成项排除。

T581 root仅修改验收driver：当前252实体不再受静态出生框限制，仍12格/代次/存活/无门native路径及半血门禁；搜索153128、142178、157108，最多原预算。新续跑仅接受T580固定证据offline174和新66实际003148156。待19专项后冻结source/PID，root独占，无生产修改，不重复全量。

下一步T582：driver按实际BE记录战斗自然金币，不预测奖励，未授权POST仍由action audit拒绝；从固定T581证据offline176恢复，先新66核成长/资产与位置。当前可见珠优先拾取，否则最多有限新252战斗；不得复用旧drop代次/旧请求。T583可独立补正常HUD等级摘要更新，不改协议或实服。旧已验地图/任务领取不重复。

T582 root完成战斗BE归因ledger/固定T581的offline176续跑/已知新66不可见字段处理，20专项通过，待冻结实际运行。T583独立树codex/t583-growth-hud基线18387bc，仅world-player.js/新Node/task，修正常HUD等级摘要增长更新；无实服权。root仍offline176无服务。

T583 caebfc2已审查集成ed6b38d：正常HUD复用paintSessionStatus，当前player_growth归约后更新，旧epoch/stream保留。root将新Node加入默认入口，专项通过后与T582一起实际验收；不重复无关Python全量。T583停工待验收树保留。
