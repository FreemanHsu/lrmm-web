# T944 · 复用普通地图驱动接014真实路由模式

共同基线为建树HEAD。root已将T942014原图/消费者/cache接正常页：62原源+18会话/JS+Chrome4通过，当前gate14/103→23/102、23/102→14/103及zone14/23固定只读核同，evidence/t942-root。无014实服；006↔023是新实际前置，不冒充旧003↔006。用户要求尽快接实际移动/恢复，不新造登录/导航/资产框架。

仅扩tests/browser/test_map113_live.py MODES/必要CLI为--map014，复用其全部OwnedSession、PLAN、门属性保护、逐段原始导航、原包、刷新/恢复和完整资产核对；仅新tests/unit/test_map014_live_mode.py及自身task可写。公共helper/api/UI、原源、sharedcache、主库docs等禁写。不得因方便放宽vital、代际、门属性、旧结果和取消检查。没有网络/API/SQL/Chrome/游戏/进程/凭据访问权限。

必读CURRENT、CONTRACTS、T942 task/research/source/root证据、T924 source和evidence/t924-map006-config、test_map113_live.py与test_map006_live_mode.py、tests/browser/live_owned_session.py。专用自有slot2 1707120702，最新历史529003[76,35]/offline530、无装备/无出战/6口袋宠，18bag/GP771112（都是历史，实际fresh为准）。同一账号root0最近normaloffline554，不能你并发登录。

有限路线从fresh003/006/023任一起点沿003→006→023→014，014当前可行内侧移动、刷新零POST/一次恢复，再014→023正常返回/退出。006上选attr101→023/104，023上选attr102→014/103；复制确切当前原bbox与到达layer范围，不自行猜坐标。其它gate继续排除。starts不含未研究地图。初步预算140段/1800秒，可据现最短原网格路长收紧，别无限行走。若真实HP受伤/死亡或保护资产变化，保留停止/正常退出，不自动喝药战斗，不改现守卫。不会重做已有经济验证。

额外source/cache指纹应只包含这4图与精确关联证据，cache worktree没有不算回归。测试固定mode/门前后范围/角色选择/拒绝未知起点/复用同一driver，不堆源码字符串镜像。可用主venv和已有证据离线。交付最小提交、窄测、范围/仍未实服、独有var清单后停止，root审执行。不要构建资源或另写全新driver。

## 有限交付 · 2026-12-09

基线`a395a457`，只修改既有`tests/browser/test_map113_live.py`、新增`tests/unit/test_map014_live_mode.py`及本task。新增互斥`--map014`选择既有Flow：专用自有slot2/1707120702，fresh起点仅003/006/023，003→006→023→014内侧移动→刷新零POST→一次恢复→014→023正常返回/退出。014本身不是允许的fresh起点；需要恢复其它实际失败场景时由root单独审现态，不让本模式猜测续跑。

四图每图只允许一个已核出口，原bbox及到达layer来自T924 source和T942 source；当前gate对应T924 root-review和T942实际配置两证。006/101→023/104仍是新实际前置，不借旧003↔006往返宣称已验。预算140段/1800秒：003最多48、006最多40、023最多36、内侧最多4、返回最多12；不无限行走。014内侧只复用当前PLAN预览四个有限相对候选，实际点由fresh位置/原碰撞决定。

014专属no_active_pets在fresh及每次check生效；共享普通地图PLAN、门属性排除、逐段原始导航、同代原包、当前transition、刷新/恢复、完整fresh资产及HPMP/时效守卫、未知停止和正常退出流程全部保留。未增加喝药、战斗、召唤、回城或其它业务。额外cache指纹精确四图×五输出；其它额外文件只有driver依赖、全局manifest和本路线原证据/当前配置。

### 已做检查

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover \
  -s tests/unit -p 'test_map0*_live_mode.py' -v
git diff --check
```

9项通过（原006三项+新增014六项），零skip。新增测试直接比对已有证据的attr bbox、gate目的地与arrival layer，行为验证三起点只走尚未完成路线、精确角色选择、未知fresh起点移动前拒绝、无出战/错误角色/资产或生命下降拒绝、同一driver的离线digest选择及模式互斥。无浏览器/API/网络/SQL/实服或进程操作，没有执行实际`--digest`读取缺失工作树cache，没有构建资源/修改共享缓存，不将缺cache报回归。

### root接续及未验边界

root在集成和加载当前产品之后，用主树已有完整四图cache运行`tests/browser/test_map113_live.py --map014 --digest`冻结源指纹，再用同一driver的`--map014 --execute --gateway-pid <root已核PID> --source-digest <该指纹> --output var/t944-map014-actual01`执行；仍须独占自有会话、以fresh角色/资产为准。目标状态只是代码待root审查和实际执行。未验006→023、023↔014真实通行、014原生移动/刷新/恢复、正常返回后的资产核对；另一014支路、025、特殊拒绝与罕见断点、全部实体/动画、Windows对照仍在既有欠项中。本子任务不宣称新增真实验收。

### 独有产物与停止

没有创建任何独有var文件或后台进程；无需另归档缓存。复现材料为本提交三文件及已有跟踪证据。提交后停止，待root审查/集成/实服；不自行清理工作树/分支，不推送。
