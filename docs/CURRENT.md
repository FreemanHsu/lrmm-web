# 当前任务与运行状态 · 2026-12-08

完整1707复现仍未完成，不计算整体百分比。主库`/Users/jun/Repos/lrmm-web`，集成分支`codex/1707-complete-client`，HEAD以Git为准；main143063a保留，无远程或公开发布。统一矩阵FEATURES，公共约定CONTRACTS；历史过程和失败解释在tasks/evidence。

## 当前运行与操作权

root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。所有测试服虚拟资产已获长期使用授权；不授权现实付费、删除/重置存档、DB/规则/概率/GM修改、无关玩家消息或公共暴露。

当前无网关/游戏/SQL/Chrome会话。最新T699 actual01冻结a37f24d：328真实技能升级/新入口施放/剩余MP药使用、329完整恢复、正常offline330/retry1/closed329（一zone）。自有网关78443及wrapper78435已停，lease01 released。T691三轮与其历史PID留在任务记录，不作当前进程事实。原包var/transition-packets.ndjson仅追加。T683/T690配置SELECT均已正常退出，不冒充本次存档SQL。下次必须核端口/PID/源码/fresh epoch，不凭旧编号直接操作。

第二自有账号尚缺：本地配置和原bat是同一凭据，原资料仅同教程账号；本地配置路径或普通注册入口已异步询问用户，仍待回复。不猜测其他DB账号归属、不改库建号；只阻塞真实多人验收，其余继续。

## 当前角色与资产（最后实测329）

slot2 **1707120702** / type0 / serial7716523971272904706；057/[114,93]，Lv15、HP59/59、MP15/15、GP2815212、free49/SP6，skill1lv2 allocated8、任务1=2/2=2，无装备，完整44=[0,2,0,0,0,0,0,0,0,0]。主人累计XP不在66，未声称保存已验。

背包12占用槽：0=8326×1 duration10800；1=8593×99；2=8115×8；3=5905×1、4=5904×1；5/6=5906/5907各1；7/8=5908各1；9/10=5909各1；11=5910×1；12已空（T699用掉余下3705×1，MP4→15）。3/4交换已保存不复位；任务2的357已提交。

六宠全口袋，无active：0新269「马尔伊诺」Lv16 sex0 variant0 HP5/116 MP5/33、XP23569、开放装备槽1但三items/durations全0；1空；2=208/Lv16/sex0/variant0/HP121/121/XP23569；3/4/5=341/327/278、Lv38/38/35、sex0、variant1；6=208/Lv16/sex0/variant0/HP131/131/XP29269。原208Lv17+21Lv9已消耗，不复用旧双源。最新全状态/原包见t699-self-effect-actual01/report.json；原269召回见t679-generated-pet-recall-actual02/report.json；此前T671六SELECT只代表当时选定保存字段，不能冒充本次新SQL。

不得重交任务2或自动打开NPC251（完成choice1写隐藏switch10）。NPC262/task3入口阻塞仍保留，未排尽动态入口，不改服制造成功。

## 已集成、最近验收与限制

- **技能族**：T692原1/2/3/7共24级，T697当前固定SELECT全匹配（t697-current-config-02），可信provider、共享MP/99/45三证/锁、正常I选择/预览/取消/历史已接。T699冻结a37f24d真实328：4SP升级skill1lv1→2/累计4→8/SP10→6；一次新入口施放MP15→3，99/45开始、真实45结束；329完整恢复技能/效果/全资产且零业务重放，330正常退出。root复解t699-root-verification。整体仍部分支持，其他23级不是实服已验。
- **物品**：T683/T688十项zero-delay普通HP/MP使用与T690普通购买族已接，当前DB配置核对保留。T691实际3705买2用1、满MP确认；T699使用余下一件MP4→15和85源删除/完整恢复，正增量欠项已关。其它机制、未决切点和所选保存SQL仍待，不重复已验普通成功路径。
- **地图/NPC**：T684正常小地图已接，T691真实057四次75移动及恢复联动。T695导出NPC总29种；最近057视野20种资源中18可用原图，14新增；T699实际地图截图原图目视可见。1348/1420 marked像素、所有NPC动作/Windows对照仍待。T680原201/207与T639原39/223等历史证据复用。
- **宠物**：T676新269实际召唤/两次联合移动，T679唯一8C→53/8E/67收回、完整恢复已有限收束；脚本初次BC前件失败和角色HP变化导致409/零发送均保留任务证据。合成其他配方/随机失败等排队，不再占唯一主线。
- **社交**：T688私聊正常面板/7E/7F、当前会话及正文有界内存/SSE，T689日志旁路修复；首批ASCII发送/GB18030接收，暂无送达ACK。离线Chrome通过，真实双账号验收仍受第二账号缺失阻塞。

## 验证与本里程碑清理

最近完整默认：冻结8d8694b，5661 Python/222.380s及全部JS/缓存地图通过，无跳过（t697-default-01）。新UI Chrome159合成API/状态02通过，01 fixture游标错误保留；两轮图/报告已归档。上述不能冒充新增实服。

T699实际01：7POST全200，零移动/NPC/购买；新RX技能记录45/46原样，47/4A每行无初始化保证末4B、99末2B清零且显式redactions，98私有identity不记录。当前7个driver专项、5共享、4脱敏capture及2公共API专项通过。root独立复解工具tools/verify_self_effect_evidence.py通过，已目视正常I确认/升级反馈与当前地图。仍未声称SQL存档、未决切断或Windows全视觉。

T694/T695/T696/T699均已停止、核精确binary补丁等价及增量bundle，有限验收后清理工作树/临时分支/附件。T695独有62文件整体归档var/milestone-archives/t695/delivery；其它无独有成果，T699只丢弃可再生__pycache__。证明见各t69*-milestone-cleanup.json。此前T684/T682/T683/T686/T687/T690/T692等按原证清理，无需重做。保留main、主集成和当前T700/T701/T702活跃树。

## 新增功能覆盖队列

1. **T700 原NPC技能学习族**：同一已验机制扩展2/3/7的学习前件，复用T418/T420菜单/函数，先落实精确原菜单、费用和前置group的纯模块及必要接线，不逐编号重复研究。root统一当前配置和生产接线、实服。
2. **T701 原表现扩展**：优先把已真实可玩的回避2级按原资源/动作/音效接全；有证据则同机制覆盖多等级/同族。保留既有1lv1像素混合、时间、去重与历史不重播。不同等级不因相似就假定共用。
3. **多人基础**：第二账号到位后独立配置/HTTP/LRMM_RUNTIME，真实可见/移动/离开/私聊；不把同账号多登当多人。T685仅离线双进程隔离证据。
4. 后续按NPC/技能/物品/装备机制与正常快捷栏、地图入口交付；原资源缺口并行。恢复/资产结果不明才优先中断覆盖，不让少数罕见边界拖住系统扩展。

## 验收欠项队列

同效果槽覆盖/未知拒绝/更多技能实际样本和原表现；普通物品未决切点/所选SQL；合成直接confirmed界面、真实随机失败、更多配方/伙伴；经济未覆盖的拒绝/中断；远端玩家完整装备/颜色/公会/效果尾；私聊中文/其它频道；原Windows对照、多浏览器/长时/多标签及跨服中断。每批新增覆盖同时关闭相关欠项，缺证保持部分支持，不缩减整体范围。

T673自然伙伴driver仅离线通过，不能按旧HP0前像运行；T691/T699有限driver亦不能在当前资产下原样重跑。复用共享登录/快照/单次写入/退出/恢复；脚本假设错误单独修，避免派生历史驱动链。

## 活跃任务与文件归属

共同bd72849；root唯一公共接口、当前配置、实服/Chrome/构建生产缓存、总状态和验收者。

- T700：/Users/jun/.codex/worktrees/t700/lrmm-web，codex/t700-skill-learning-family。仅新增skill_learning_family纯模块/原证工具/专项/任务记录；公共session/UI/provider需root协调后再改。
- T701：/Users/jun/.codex/worktrees/t701/lrmm-web，codex/t701-effect-presentation-family。self-evasion-presentation及对应JS专项、必要映射/资源工具；仅自己的var构建。index/world-player与生产缓存归root。

三个agent均离线，无SQL/浏览器/网络/实服权限，提交后停工，由root验收再清理。完整目标仍active、不编造整体完成率。

T702增量分派（共同bd72849）：/Users/jun/.codex/worktrees/t702/lrmm-web，codex/t702-learning-session-family，仅skill_learning_session/专项/任务。内部可信paths hook默认旧skill1；root后续绑定已核原profile。T703当前四技能学习GP/SP/前置group固定SELECT已完成并正常退出，root UI21组通过，尚待T700原证和T702会话集成再开放。当前无游戏/SQL会话。

T703当前集成：T700/e7eb1ce、T701/e076535、T702/2fa8ba5已接。1/2/3/7可信学习profile/path与NPC普通分支、正常UI已落地；原证+当前DB逐项匹配。Chrome离线family02通过、01资源加载取消失败保留。所有子agent已停止，任务树待本次有限集成验收后清理；root正在默认回归并准备强击学习→3SP→7MP施放→恢复。当前无游戏/SQL/Chrome会话。

T704/0eb0d22隔离树codex/t704-learning-playable-flow正在离线准备一次强击学习完整流程，独占共享OwnedSession追加approach/npc_menu的有限辅助方法，guard/close不变。所有实服仍root；当前无网关/SQL/Chrome。T705只读复核通过无具体阻断，已停工。T701原表现已Chrome历史回执回放通过0POST/不改权威效果/恢复不重播，图有非实服标识，不称新实服视觉。
