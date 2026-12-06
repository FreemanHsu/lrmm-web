# 当前持续任务
完整复现项目1707原客户端在现有测试服的功能，交付可长期使用的猎人MM网页新客户端。整体仍未完成，不报百分比；统一历史/范围入口为PROGRESS、FEATURES、CONTRACTS。

## 代码与工作树
- 主仓库/分支：/Users/jun/Repos/lrmm-web，codex/1707-complete-client；无remote/适用AGENTS。不回退或覆盖用户改动，旧Documents仅研究。
- 最新生产提交6bfbd65：同Manager连接玩家选角、上下文保护取消、刷新只读附着、关闭摘要；原7e50d57严格09处理仍保留。
- 默认检查942 Python+全部配置JS通过，无地图/资源跳过；docs/evidence/t156-selection-offline.json。实际Chrome离线8场景/5合成截图见t160-character-selection-browser，不冒充实服。
- T158实际Chrome选角已通过并归档；本批文档提交另记录证据，实际HEAD以git log为准。

## 自有运行与单一操作权
- 当前游戏/SQL操作权已释放；T158两轮自有会话完整关闭，所有agent仅离线。
- 自有HTTP PID20959，父20953 scripts/start.sh，工具session38865（仅线索），127.0.0.1:18800、cwd本仓库，加载6bfbd65。最后实际正常logout后offline epoch4、readyfalse/connectedfalse、retry0。操作前重新核实。
- 旧17856/17850核实offline7和来源后只SIGTERM子进程，脚本清理自有隧道，端口全空闲才启动新版本；未停止共享服务。
- 可玩入口http://127.0.0.1:18800；sh scripts/start.sh。当前正常入口“选择角色登录”→明确选择→“进入游戏”；刷新后“同步当前连接”；“取消选角”/“退出并下线”关闭自有连接。配置/缓存可用且忽略，未公开服务。

## 最新实证与资产
- T150第二轮7e50d57真实Manager03 PASS：wire types0/1/2/3，四项基础属性各4、points5；角色列表仅slot0/type0/level200；auth1，manager仅00/02/03各一次，09摘要gms_num21/morefalse/count0。无05/06/Zone/SQL。两连接完整关闭，旧HTTP前后offline4、源码稳定。docs/evidence/t150-character-templates-live-02；T152已独立复核。列表空槽不证明无关联遗留资产，也不是创建/保存证明。
- 首轮T150 d253c91先收到09被严格拒绝；真实失败保留live-01。T153固定Manager证明02后另外排队09，不保证整个09序列先于03。新读取只保留实际收到摘要，不声称完整guild同步/创建门禁已就绪。
- T154普通入图回归首轮FAIL：manager result0→既有自动恢复→result1/online2，工具因期望初次epoch1而失败，正常退出offline3。脱敏phase链与报告保留docs/evidence/t154-normal-login-live-01；根因未证实；T155独审确认字段/顺序/0拒绝语义未变，不能认定为新回归，亦不能排除时序影响。
- T154第二轮同版实际Chrome159 PASS：offline3→online4→reload/refresh4→logout5→online6→logout7；累计retry1无新增。每次zone TX仅64/69，8宠/31item/gold及稳定字段一致，资产摘要58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4；3截图/报告归档live-02，root核源指纹并目视pet面板。第二轮通过不掩盖首轮拒绝。
- 最近实际角色arlen1707，地图111/(176,116)，gold4172224835；8宠：active0=1318、1=2035、2=2034，pocket0/1/2=543、3/4=419。31item=20袋+11装备；3704槽18×986、79空；806槽17×1未用/未卖，6162槽5×1、107槽6×3、170槽10×1。没有召回/管理/创建或资产消费。
- 最新SQL仍为历史T128 merged：原31item稳定字段/serial、8pet查询字段/serial/位置与T113/T099基线一致；806 serial7716259040861298689。T150/T154未SQL，不把旧SQL冒充当前重新实测。HP/MP/status/duration等自然变化另记录，不宣称全部120B或DB列不变。

## 本批成果与归属
- root负责公共接线、主审、真实操作与验收。T156/T157交付模块、T159独审已修复帧中途读取取消、logout旧HTTP/旧hydrate隔离、JSONnull取消绕过；任务与失败复现均保留。
- T160真实Chrome离线、T161验收工具独审均已交付；T158新实服通过：6bfbd65，Chrome159，offline0→selecting1→同身份刷新→cancel/offline2→selecting3→旧select409/旧cancel409→online3→logout/offline4，零重试。
- 等待/取消轮零06/Zone；选择轮06仅一次，Zone只64/69；两轮last_close complete真且角色集分别login/manager与login/manager/zone。8宠/31item/gold稳定摘要58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4一致；root检查源摘要、实际报告和3截图。docs/evidence/t158-character-selection-live-01。
- 以上不证明多角色、长时等待/断网恢复、创建/删除、Windows界面对照或当前SQL。T154首次Manager0拒绝的根因仍未解决。
- 上批T145纯PetSummon、T146创建解析、T147四类头像、T148共享认证关闭、T150真实03模板、T151名称规则、T153通知研究均已集成；详细依据见任务单，不重复实测。

## 授权与研究边界
- 用户唯一806×1/100游戏GP许可已在T099执行并保存、T115独审。不得重复购买，T101第二笔partial未执行；无现实支付。
- 原重要active宠物/装备和未知价值物品受保护；不能召回旧三宠腾位置。自然419尚未管理或消费，优先专用测试角色/明确普通资产。新角色尚未创建；创建前必须核实际槽关联资产、原27B/服务端读28B兼容、单意图/不明不重发/只读存档核验。
- T102旧system.dat曾误读导致工具输出凭据，历史已披露，严禁重读/复述。原源研究只固定EXE/ASM/已明确SCT或过滤资源；镜像仅受审指定可执行文件成员，不遍历账号/配置。秘密不入提交/报告/截图。
- 任何公共发布、付费、已有重要资产消耗/转移/删除、DB写入或共享服务中断均未授权。缺少条件先完成可逆实现与验证再提具体必要确认。

## 下一步
1. 选角里程碑主审归档完成；继续创建draft/属性分配/原头像和名称资源，接同一Manager的只读03与取消。05发送仍须27/28兼容证据和当前空槽关联资产核对；不明结果不重发。
2. 将T145召唤意图接共享资产锁、写前/await后上下文与代际守卫、实际owner前后模型、正常UI、未确认恢复。旧三出战宠保护，不为验证强行召回。
3. 继续矩阵其余地图/资源、成长技能、装备经济、NPC任务活动、多自有账号社交、Windows关键对照及长时多浏览器；单个里程碑不是完整客户端。

## 活跃批次 T162–T166
共同基线49792d8。T162纯draft已交付待主审；T163构建原创建12外观的实际着色图层，仅var独占；T164复核原27B/服务端对象内多读，待交付；root T165同Manager03队列/API未提交，T166独立离线审查。各自独占任务文件，root拥有client/selection_session/standalone/CONTRACTS/CURRENT接线。没有任何agent真实操作权。当前HTTP仍6bfbd65/offline4，未加载新源码；不为新功能消耗/转移旧资产。

T162/T163/T164/T165/T166有限交付root主审通过，最终默认996 Python+全部配置JS通过、地图资源无跳过；T163原资源4测试/原12头发裁片目视通过，T164固定38源窗复验通过。证据docs/evidence/t165-creation-foundations-offline.json。仍未加载新网关/实服03或05；T167空槽只读工具及T168名字策略在各自独占新文件实施，禁止真实执行。
