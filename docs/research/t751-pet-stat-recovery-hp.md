# T751 · 宠物用药 HP 恢复回退有限调查

2026-12-09；仅离线读取 actual01、相关生产源码及已核原两端二进制/反汇编。未再次消费，未登录、访问网络/API/SQL/浏览器、读取秘密配置、控制服务或修改原资料；无提交。研究完成并停止，**具体运行时保存/重载根因仍未决**。

## 已确认与排除

actual01 的唯一普通3704确有当前宠物 HP BD=60724 与源槽85减1双证；恢复时服务器重新发送的67已回到41289，随后自然回复BD到41301。网页及OwnerPet投影如实显示原包，未发现本次HP解析或投影缺陷。

原服务端药品分支实际写当前宠物HP，不是只发送临时BD。完整67、存档快照和数据库加载使用同一字段，没有在已核静态路径发现药品专属“不保存HP”规则。**第一次差异仅能定位于369用药后主动resync至370重新入图之间。** 371/373的正常退出发生在回退之后，不能据此声称用药后直接正常退出同样丢失，也不能标为持久化成功。

## 独立原包解码

锚点文件为 `docs/evidence/t747-pet-item-actual01/packets.ndjson`，下表行号从1开始。67长度121：资源为body[3:5]，stats为body[63:91]的14个LE u16，HP/MP/maxHP/maxMP在body[83:91]。BC长度31：stats在body[2:30]，同四项在body[22:30]。BD长度5：slot/body[1]、index/body[2]、LE值/body[3:5]。独立struct解码逐项对照生产entry/pet_control，再重放PetView派生值；没有由旧origin.record_hex代替当前view。

|阶段/epoch|原包行|目标/HP、MP、上限|解释|
|---|---|---|---|
|fresh369|34 BC、39 67|slot0/resource1318；41289、334、60724、705|67目标资源已核；此前BC尚在入图初始化|
|用前369|54 `bd000a55a1`、55 `bd000b5a01`|41301、346、60724、705|自然HP/MP各+12|
|唯一用药369|60 `bd000a34ed`|HP60724|实际HP结果，不是预览|
|源85/369|61 `851201780ed8030000000000000000`|slot18/item3704/count984|LE item780e、countd803；用前985|
|恢复370|95 BC、100 67|41289、334、60724、705|新67即旧HP；并非网页缓存|
|恢复370自然回复|115 `bd000a55a1`、116 `bd000b5a01`|41301、346、60724、705|报告recovered/pre_logout与此一致|
|重登372|152 BC、157 67|41289、334、60724、705|再次原包旧值|
|重登372自然回复|171 `bd000a55a1`、172 `bd000b5a01`|41301、346、60724、705|报告relogged/final_assets与此一致|

每轮更早的11个BC00（369行1..31、370行62..92、372行119..149，间隔3行）四项均为41289、334、41289、334，随后最后BC建立加成上限60724/705。它们不是“用药后自然降回”样本，而是新入图初始化数据；最终67及随后BD足以确定回退。三个完整67目标记录相同。没有把其它宠物BD或主人BD03当作目标结果。

report逐阶段目标四项/源数量：fresh_entry=`41289/334/60724/705,985`；before_use=`41301/346/60724/705,985`；use_result=`60724/346/60724/705,984`；recovered、pre_logout、relogged、final_assets均=`41301/346/60724/705,984`。报告恢复资产差异列表没有包含HP，不等于HP持久化通过；必须另看目标投影与原包。

## 原服务端字段链

以Hero为XHERO地址，s为活跃槽，B为XBATTLE_HENCH、H为XHENCH_INFO：`B=Hero+s*0x554+0x214`，`H=B+4`。本次HP字段恒为 `B+0x76=H+0x72=Hero+s*0x554+0x28a`；MP为下一word。

|原函数/VA|精确行为|
|---|---|
|UseMyPocketItem `080bd934..080bda3d`|选目标；`080bd9e6`传B；`080bda08`从Hero+slot*0x554+0x276+2*index读当前值，index10即+0x28a；加effect/LimitWord后`080bda38`调用setter|
|SetAsyncSTS `080931c0..08093293`|`08093284`从B+0x7a夹maxHP；`080931ed`写B+0x62+2*index；随后排BD slot/index/value，没有绕开写入|
|MakeMyInfoPacket `080957fe..0809580d`|将B+4作为H交MakeHenchPacketData|
|MakeHenchPacketData `080952c0..0809530a`|H+0x5e起复制14个u16；HP index10=H+0x72→record+0x52（十进制82）；加opcode后body83。index7/8覆盖不影响HP|
|SetUserSaveData活跃循环 `08056cf6..08056d10`、`08056da9..08056de4`|ZC_CLIENT_DATA+0x270再加0x14得到H；XHERO=ZC+0x6c，故该H=Hero+0x218；后续每槽+0x554|
|同函数 `08056ec9..08056ed9`|H+0x72→U_DB_HENCH+0x50；H+0x74→+0x52。公共SetDBSaveData `08056908..08056918`完全相同|
|MakeUHenchQuery `0806a5d5..0806a5e5`|读U_DB_HENCH+0x50/+0x52作为hp/mp格式参数；`0806a660`引用0812aa04的INSERT格式，明确含hp、mp列；非“只存基础属性”|
|U_Hench_Handle `0806251d..08062571`|加载结果列24/25，分别写H+0x72/+0x74；没有用maxHP替代hp|
|ComState `0809361f..08093651`|自然HP回复也调用同SetAsyncSTS(index10)，与每次入图后的+12相容；不能反推存档已保存+12|

T709治愈目标分支 `0807d01d..0807d05e`也调用同setter；这只证明共用字段机制，不重新宣称其真实保存/恢复验收。

## 保存/重连顺序的边界

actual01 driver在use_result后先POST `/api/resync`。本次源hash匹配的 `gateway/standalone.py` 1101..1108将phase设reconnecting并调用`zone.writer.transport.abort()`；run_session关闭旧连接后再次connect。恢复新epoch只有64/69，没有重发84。driver在恢复完成后才close371，再重新选角372，最后close373。故这不是“用药→直接正常退出→重登”路径。

有限原退出链：`ZC_UnRegist@080e61f1..080e6205`调用`AddTo_GameSaveList`；后者`08087271..0808727f`同步调用快照建立；`U_SAVE_LIST_DATA::SetUserSaveData@0805851e..080585a8`仅当ZC+0x1da80状态为1或2时分配并调用实际U_DB_USER_DATA快照，其他状态不创建该数据块。退出的区分状态/队列结果不在现有实际包中。静态已读UnRegistClient/UnRegistHench的有限退出路径，没有发现直接将此宠HP写回41289的锚。**不由这些静态门禁猜测actual01具体经过哪个状态或何时完成SQL保存。**

最小未决点是：369的60724是否进入退出保存快照/SQL，或在370加载/重新初始化前被覆盖。现有包没有旧连接关闭时的内存、快照HP、保存结果及新加载来源，无法进一步区分；源数量984保持也不能单独证明宠物HP保存队列成功。没有读取当前运行镜像内存或数据库，原镜像hash不等于本次运行时状态证明。

原Windows使用同84目标请求，原BC/67接收按同字段更新（复用T743、T116原客户端证据），因此**若收到完全相同服务器序列，也会显示回退**；没有Windows同样断线/退出路径的实测，不可宣称原客户端一定复现同故障或该行为是正确规则。

## root后续最小安排

本次没有生产修复证据，不应保留本地60724跨67、伪造持久化、补ACK或重发药品。待验状态应保留“即时双证已通过，恢复HP异常未闭合”。

若root另行安排一个有区分力样本，可复用共享driver显式选择“新鲜当前目标→一次普通3704实际双证→直接正常logout（不resync）→重登”，并在合适离线时点固定只读核同宠HP/数量；这是新的有限区分实验，非本任务授权重复消费。先正常退出仍回退则收窄至一般保存/加载；仅resync回退则收窄至该重连路径。没有样本/当前条件不符则排队，不扩大全服。当前已有证据可先让root复核本次窗口的现存非秘密保存日志/部署差异；不要求新消费才继续其他系统覆盖。

## 可复现材料与停止

`python3 -B var/t751/replay.py`只读指定原文件和actual01，输出独立解码、PetView逐步对照、报告目标行、15个原机器码窗口/精确反汇编/窗口SHA及SQL格式字面；已执行成功。它不导入client/standalone，不运行原EXE，不发包，不读账户文件或凭据。所有被核当前parser/投影/driver/standalone源hash与actual01采集时相同。未运行全套测试或重做已通过经济测试。

|输入|SHA256|
|---|---|
|actual01 packets.ndjson|d8a5a96158f3d1989ffadb3c216c3c3f62e3e2b6ebfa4c7353ecb7e8fd9da5f1|
|actual01 report.json|26772082129bb7aacc40dbe7587c927176e8486deb5c68714b01fbe1df00ebad|
|MixMaster.exe|666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a|
|ZoneServer|5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb|
|client ASM|baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e|
|server ASM|dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea|

独有产物仅`var/t751/replay.py`、`var/t751/replay.json`；root归档后方可清理。未验证精确SQL/运行镜像内存/原Windows/直接正常退出/更多HP或MP药品/随机或罕见切点；未证明任何服务端修复。按root有限任务要求停止研究，无后台进程。

|独有产物|字节|SHA256|
|---|---|---|
|var/t751/replay.py|5643|dbdc85fb62eb63684882771f4f2e2171e924ab99866af1b715f526356f27f27d|
|var/t751/replay.json|47071|5e94285ef60c1a5701b07254c470fd211ffc947c590735204596722ef8b7119b|

重放脚本刻意核对被采集源码hash；root后续修改共享driver/standalone时应对actual01基线文件重放或审查明确差异，不能静默改pins。此次已成功执行的JSON可直接独立核机器码/包字节。
