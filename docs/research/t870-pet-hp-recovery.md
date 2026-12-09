# T870 · 活动宠 HP 恢复回退的关闭与保存边界

2026-12-09。有限离线结果：**T867再次确认恢复首67已回退；没有足以认定客户端关闭错序或原服务器具体保存缺陷的证据。** 复用T751已证字段链，新增查清本地close含义、正常状态1→2→快照路径、保存执行的分离调用。当前应保持“即时结果已证，活动宠恢复异常未闭合”，不扩大调查或猜测修复。

## 原包与完整快照独立核验

输入是不可变 `docs/evidence/t867-area-heal-actual01/report.json` 与 `packets.ndjson`。只用完整steps与原包，不用asset_observations.differences的before/after数组。标准库struct独立解码67（body83开始四个LE u16）、BC（body22开始四值）、BD（slot/index/u16）；对每个step按epoch和received_ms≤bridge_ms重放三只活动宠所有stats，与完整steps逐项断言相等。

|epoch / 原包行|目标与值|含义|
|---|---|---|
|468 / 39|宠0/1318首67：41289/334/60724/705|HP/MP/maxHP/maxMP|
|468 / 51–54|宠0HP41301、MP346；宠1/2MP731|自然增长；fresh_entry和before_cast已含这些BD|
|468 / 55|`bd000a05a9` → HP43269|相对41301增加1968|
|468 / 56–59|宠1/2HP65535、主人HP39543、主人MP815|实际BD，非95名义恢复量替代|
|468 / 60|真实95，四目标|晚于上述BD；不重复宣称技能完整验收|
|469 / 99|宠0首67：41289/334/60724/705|本次回退在服务器新完整记录中已经存在|
|469 / 111–115|主人MP837，宠0HP41301/MP346，宠1/2MP731|恢复后的下一自然tick；不与首67混用|

recovered快照bridge_ms=2199342875.748666，早于line111（2199342878.266291），故其中主人MP815、宠0HP41289/MP334与raw一致；这不是报告漏应用后来BD。cast_result为43269/346；recovered为41289/334，HP差1980包含本轮治疗1968与此前自然回复12。首67时间2199342771.819041，距真实95约2665.842ms；这个间隔不是服务器保存耗时或ACK证据。

HTTP顺序仅login、选角、一次area-heal、resync、logout。正常offline470/last_close469发生在回退之后，不能用它证明“治疗后直接正常退出也回退”。T751的370/372首67同样已旧值、其正常close也在回退之后，旧缺口未被本样本关闭。

## 客户端顺序：本地关闭已证，服务端保存确认未证

本次被采集hash与当前 `gateway/standalone.py`、`gateway/client.py`、`tests/browser/live_owned_session.py` 全部匹配；脚本固定这些hash，避免把后续driver修复混入当时行为。

- standalone1196–1203：resync持request_lock，检查epoch/ready及idle，切reconnecting后`zone.writer.transport.abort()`，立即返回resyncing。没有保存请求/ACK。
- standalone363–412：连接失败进入finally，`await client.close()`，记录旧attempt_epoch的close结果，释放旧client；然后有限退避再开下一轮。已online失败设failures=1，所以这次代码退避为1秒；并非等待数据库保存。
- client451–473：撤销发送身份，先对所有writer调用close，再以2秒上限gather各Connection.close()/wait_closed。没有原服务器存档成功判据；abort也不能未经抓包直接断言远端收到RST或特定注销reason。
- 正常logout（standalone345–362）先desired=false/epoch递增，cancel并await runner，由同finally close收束，清投影并offline；它与resync的区别是没有预先zone.abort、也不自动重入。两者都不是已核原Windows显式注销协议的等价证明。
- recovered.transport.last_close=`{epoch:468,complete:true,roles:[login,manager,zone]}`；terminal=`{epoch:469,complete:true,...}`。OwnedSession.close235–243据此标normal_close_verified，含义限于自有本地transport收尾。

因此可排除本样本中“没等本地close就创建新GameClient”的简单解释；不能排除旧服务端保存/新加载的异步竞态。当前没有依据加任意sleep、补发动作、跨67保留旧HP、绕过权威数据或改关闭顺序。

## 原服务端保存门禁的可区分证据

复用T751：B=Hero+s*0x554+0x214，H=B+4，HP setter写B+0x76，67与存档读H+0x72，地址相同；自然回复也用SetAsyncSTS(index10)。不重新全服检索。以下新增窗口均由固定原ELF抽取机器码并配同hash ASM：

|VA / 函数|本次确认|可排除或不能推出的结论|
|---|---|---|
|080e61d5–080e623a、080e6453–080e6476 / ZC_UnRegist(XPACKET&)|状态1且zone指针有效时先调UnRegistClient，再回AddTo_GameSaveList；状态2直接入快照；常规后续才置4|不能看见最终状态4便倒推快照时已被门禁拒绝|
|080d3d6f–080d3d9c / UnRegistClient|正常实体注销路径设置ZC+0x1da80=2|原在线1→2可保存；不是“先注销必丢数据”|
|08058503–08058535、0805858c–080585a9 / U_SAVE_LIST_DATA|记录reason/state，只有state1或2分配U_DB_USER_DATA并复制；其它state保持data=null，但非空client的返回仍可为true|AddTo_GameSaveList被调用或返回成功不等同于已建立宠物数据快照|
|08056d10–08056d29、08056ec9–08056ed9 / U_DB_USER_DATA|活动槽存在字节ZC+s*0x554+0x284非零才进入；对应HP/MP照H+0x72/+0x74复制|还需运行时目标存在、快照内容证据；静态地址一致不代表actual01实际值已复制|
|08087271–080872fd / AddTo_GameSaveList|同步构造快照后加mutex入队|入队不等同于SQL完成；本地close没有等此队列的证据|
|08086f0c–08086fb0 / DB_Save_MyGameData|reason3/4走另支；普通项需有效身份/索引及data非空才调SaveGameDB；失败会写`[E] Save Failed %u`|这些运行时值和结果不在本次原包中，不能把abort绑定到某reason/state|
|08082dd9–08082efe / SaveGameDB|主人SQL先执行，随后宠物DELETE和逐宠MakeUHenchQuery/SQL，各自检查结果|主人MP815保存不能单独证明宠物保存；此有限窗口不推断全事务/运行时失败|

另一个无参ZC_UnRegist队列分支也有状态1→UnRegistClient→快照路径（080e6b8d/080e6ba6→080e6a43/080e6a4e）；不据两个静态入口猜测T867具体走哪一个。T751同字段/保存格式证据仍成立，本次没有找到把当前HP强制置回41289的静态锚。

## 假设与下一最小必要实验

|仍可区分的假设|需要的边界证据|
|---|---|
|旧连接未建立对应宠物快照、快照内容旧、或写入未完成|旧退出时state/reason/data存在性、所选宠快照HP/MP、保存结果，或稳定离线DB只读值|
|已保存正确值，但重入读取旧源/初始化覆盖|离线同宠已是新值，而新会话第一个67旧；进一步才需要限定加载前后锚|
|仅abort/快速重连路径有问题|相同活动槽通过普通logout-first仍保留可辨增量；须保持出战且不先收回|
|一般活动宠退出/加载都有问题|普通logout-first同样回退；此时不继续仅调整resync等待时间|

优先复核已有非秘密保存日志的468退出窗口，原固定字符串0812c0aa=`[E] Save Failed %u\n`、0812c0be=`[E] Save Failed\n`。没有这些行也不证明宠物成功保存；本调查没有读取实服日志或DB。

若无现存边界证据，root下一次只需一个**自然增量→普通退出first**样本：取得当前租约/fresh，同宠首67基线→等待一次真实自然BD形成可辨HP/MP增量→保持活动状态直接正常logout（无治疗、无用药、无resync、无收回）→自有连接结束后固定只读同宠离线HP/MP及必要身份→重登采第一67→正常收尾。若读取时保存尚未确认，须标“离线早读未决”，不可把任意等待秒数冒充完成门槛。若无安全DB核查条件，普通退出/首67仍可区分部分路径，但不能区分保存与加载。

自然回复与治疗共用setter，足以低消耗调查共用保存边界；自然样本通过不等于实际治疗增量持久化通过。普通退出新值保持会提高resync相关假设可信度，但与既有治疗样本仍有动作差异，不能单样本宣称abort根因已证。当前不需要再执行一次12或3704来重复证明已知即时结果。

## 缺陷判定和停止条件

玩家层面已存在“已生效活动宠HP恢复后回退”的未闭合异常，原包权威回退是真实结果。未证网页解析、投影或重连本地错序缺陷；也未证这是原版有意规则、服务器确定bug或具体门禁触发。不能由原服务器参与便认定正确，亦不能伪造客户端持久化掩盖。

本次完成有限结论后停止，不阻塞其它技能/物品/地图覆盖。未查运行镜像/DB/实际队列/Windows/正常退出first；无网络、API、SQL、浏览器、配置秘密、服务操作、共享缓存或原资料写入。没有产品修复、提交或后台工作。

## 复跑材料与 hash

`python3 -B var/t870/replay.py > var/t870/replay.json` 已成功：标准库独立包/完整steps验证；10个新增机器码窗口；复制T751的15个既存窗口作为复用证据。源码hash变化时按原基线审查，不放宽pins。脚本依赖既有 `var/t751/replay.json`，root应连同现有T751材料或其已归档副本保留；本次不修改它。

|输入|SHA256|
|---|---|
|T867 report.json|56406f7dba84094464d3e967cdf29aff2b2bd3c12e78ef500c4fc908fa818545|
|T867 packets.ndjson|c540f4cdcb6486705d5e81dcf831dfabe971ad5e2690b27ca64ca7bcd0591391|
|T751 replay.json|5e94285ef60c1a5701b07254c470fd211ffc947c590735204596722ef8b7119b|
|gateway/standalone.py|c6b06b7087d66fbd08e2b328769edaf91ee2014190aeac7e8c51627083458a60|
|gateway/client.py|d56e29d7f530b6949b115814c263f73ff5e1623088d13e06c255c5b2bd8b20aa|
|tests/browser/live_owned_session.py|3cc129ce0fcbb5c39c17ed45f5b5dad55272168bca3fb0e6fe74f961845b22fd|
|ZoneServer|5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb|
|ZoneServer.asm|dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea|

独有var仅 `var/t870/replay.py`（5864字节，02fde6c9a4d270dc91a78c94ef4f810454f485ec8d923001782d394a209c3b99）和 `var/t870/replay.json`（87225字节，fd9413e7344228fdcdc7c53d43846b75265be5b1d92b04ddbe7288dfc3f46f1e）。root归档后方可清理。

## root补充历史覆盖边界 · T874起点

本文有限输入为actual01与T867；仓库另有较新的T747 actual02及root-verification-02、selected-save-01，应一并复用：374治疗后直接正常offline375、376首67仍41289/334、377后SQL41301/346。普通退出也回退已经实测，不能再以“普通退出是否回退”重复立项。仍缺第一次正常退出后且首次重登前的SQL/加载边界。root下一有限调查T874核已有证据和加载基础上限夹值假设，不重复消费。原报告保持其输入范围，新增证据索引不伪称本文当时已读。
