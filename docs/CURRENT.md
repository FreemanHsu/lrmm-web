# 当前持续任务
完整复现1707原客户端并交付可长期使用的猎人MM网页客户端。整体未完成，不报百分比。统一历史入口PROGRESS、功能范围FEATURES、公共接口CONTRACTS。

## 仓库与运行事实
- 仓库 /Users/jun/Repos/lrmm-web，分支 codex/1707-complete-client，无remote/适用AGENTS；不维护旧目录第二份实现。当前已集成4828d76（T245–T249验收/工具已冻结；加载生产仍c4aaff5）；复活只读接口/UI已集成，后续以git为准，其他修改以git为准。
- 自有网关PID42453/session18882，cwd本仓库，127.0.0.1:18800；加载c4aaff526341dcb6bf79aa52bf11d1dc0f46621f，gateway与436243b字节相同。旧39791已在offline3/完整close2且核实来源后停止，旧session62225退出143、端口释放后启动本进程。
- T216-02最后正常退出：offline5/retry0/connectedfalse/readyfalse，last_close epoch4 complete=true、login+manager+zone；root随后GET复核一致。全部实服/SQL操作权释放，再次操作必须先读取实际状态。所有subagent无实服权。
- 入口 http://127.0.0.1:18800；启动 LRMM_PYTHON=.venv/bin/python sh scripts/start.sh。现有本地配置/缓存可用，不公开、不依赖Windows客户端运行。
- 新进程启动offline1/last_close null来自已完成创建journal水位，不是游戏活动；T212严格门禁核固定T186公开record及空packet/transport，不删除或改写journal。

## 测试角色与资产
- 新角色1707120701，uid1/slot1/type0/level1/head8569/属性6,5,5,5，serial7716319698333339649。T186已创建，T193已首次入图；禁止重跑创建/首次入图工具或删除存档。
- T216-02新版实际菜单验收后仍130/(134,157)，gold0/hp16/max16，空背包装备宠物技能、skillpoint0。资产SHA ff4103795673f4a800c26d609eaf32d0a51eacf4b517e595a9a934914e4bb02c。无移动/攻击/消耗；仅NPC383打开一次、本地关闭一次。服务器43完整任务表{}、66称号0，网页投影一致。
- 新角最新SQL仍T200（98181f2）后置只读：同serial、130/(134,157)、gold0、init_layer0/revive130/speed4、hero1其余guild/item/pet/quest/skill五表0。不是T212源码重新SQL验证。
- 旧arlen1707最新完整入图仍T175：111/(176,116)、gold4172224835、8宠31items（20bag+11equip）；active1318/2035/2034、pocket0/1/2=543、3/4=419。3704槽18×986、79空；806槽17×1未用未卖、6162槽5×1、107槽6×3、170槽10×1。稳定资产SHA58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4。
- T216-02只核旧slot0完整02公开行未变（SHA5ea3a42b09fe03ea9259399dfe6191b5336f46d9ef94c5fffb164a25385b80e9），不是旧资产SQL重验；旧最新SQL仍T128merged。
- 用户806×1/100GP许可已在T099执行/T115独审，不再购买。旧806 serial7716259040861298689。

## 已验与重要边界
- T193首次新角入图及T200后置SQL已归档；T212实际Chrome159在a0733cf工具/48d38eb同字节生产下被动重登，1→2→3、正常三POST/三连接关闭、零retry。root复算246源/49资源/6图并查看，evidence/t212-created-character-reentry-live-01。
- T212实际kind5/383/(134,151)映射np028成功加载；截图仅当前renderer孤立帧，非世界合成或Windows视觉。T208为28合成时点像素检查，二者不混称完整视觉验收。
- T211工具1f0ce56在旧665360d/offline6网关下完成3次固定只读console，各自退出。两Zone各125Lua、NPC383配置[383,51,130,134,151]及映像一致；不证明运行Lua VM。证据evidence/t211-starter-npc-deployment-01.json及static-binding-01.json。
- 383 choice1基于部署/原脚本只读取名并返回菜单，仍写Lua全局name/req；3f3821d已含open-only策略和原名下拉显示。choice2是25调用的复合奖励/任务/六宠/称号/传送/复活点写入，无整体ACK/回滚。普通npc/select仍禁用；T243专属首次入口已接工作树，运行网关未加载，不能冒充普通免费传送。
- 普通variant0召唤API/UI已接，T210实际离线Chrome8合成场景通过，不是实服召唤；收回/交换主动入口仍待。T215 A4严格口袋variant1→0/HPMP=max接owner投影，原字节证明6E与record30同状态字节，已修死亡variant与A4旧status残留。root75定向tests及alias archive/full-source复验通过；无9F/实际费用/复活/召唤证据。
- T21359原字节窗口+1975B Lua、T215状态别名17窗口均仓库内可复验；默认不依赖临时原源。T217进一步证明43才是任务全量、44是合成技能；42/57/66称号字段已接线；T216-02实际43空表及66称号0通过，未实际触发42/57变化。
- 最新完整默认回归1958Python+全部配置JS通过（var/t250-253-integrated-default-01.log，无资源跳过；基线4828d76+本次T250–T253准备/规则接线）；运行网关尚未加载此批。01事件顺序回归已修，未改旧期望；436243b仅再修菜单工具选角审计竞态，22mock通过。
- T216-01工具把已发06但仍有旧lobby误判为未选角，正常清理，无Zone/NPC；保留失败。修正后T216-02实际Chrome159五POST、一个A6/A7、关闭零追加包通过，offline3→online4→offline5，完整三连接关闭。证据evidence/t216-starter-menu-live-01/02；02源码436243b，loadedc4aaff5。只有菜单/初态验收，未奖励/复活/新SQL。

## 活跃任务与下一步
- root：公共接口/顺序集成/独立验收/全部真实操作。至T234基础模块已顺序集成；真实操作权释放，尚未重启42453。
- T220已实际03通过：250f931工具，两固定console正常退出/6次offline5 close4一致/8源指纹稳定。057配置type4资源16@(152,42)、17@(152,155)、28@(119,108)、1348@(150,93)、1420@(148,93)，两Zone映像一致；不是实际kind5/客户端资源/税价证明。01/02失败保留，02定位工具错误数字排序假设，已改为校验唯一后本地排序；无库或游戏修改。全部真实操作权释放。
- T221复合奖励契约已交付04e64d8：delivery/postcondition/persistence分轴，首版专用首次领取限制不冒称原once规则；配置manifest未核不能报完整结果。T233/T234纯模型/耐久存储已落地，T236具体业务journal实施中。
- T222/T224纯codec及服务状态已提交9546366，26新tests通过；T226独立复核通过，未接线前提已记录。未接API/报价/实际操作。T223真实等级record35字段已交付，root四源映射复验及99相关tests通过，已集成5280b0e。
- T225已交付：原s_item/s_monster loader与13窗口1722B，root full-source通过；当前11item/4monster值未读。T228工具及root实际配置已完成并归档。T227完整1456B已归档87bf7c7，16/17/28为type4，1348/1420为51冲突待解释。无subagent实服权限。
- T219证实服务9B npc 00→严格4B 9C npc 00 tax；tax为百分比原字节兼相等校验。原UI基础价与服务器税后收费有差异；057文字标签不能确定type4资源。root archive/full-source32窗口3341B复验通过，当前税/实体/精确费用未验。
- T232已交付并root独立验收04：真实离线Chrome10组/9guard，196源/48缓存/10图一致，root查看税率/关闭迟包/同epoch飞行锁截图。03暴露仅提示缺陷，root修复后04通过；01/02失败和03修复前证据完整保留。T233/T234已集成45b2936，root24+26定向tests过，均未接API。
- T235独立复核59项/937整数子向量未发现确定缺陷，root另跑9项通过并集成4e1cfe8。T237固定证据loader已集成fe59c34，3tests过。
- T236/T238已集成d7e7505：root24journal、43snapshot测试通过；T239接五坐标和成功包屏障，5实际dispatcher测试及11相关旧回归通过，已提交d5b87fa。运行网关尚未加载，仍无领取API。
- T240独立审查完成，7新组合/105相关tests通过，root另跑7项通过；未发现journal/snapshot当前生产确定缺陷，旧fixture隔离遗漏已修并5/5临时路径独证。
- T241已交付并提交acd3fb2，27session tests通过；T242已交付19组组件tests。root T243已接Standalone/公共接口/HTML事件，新增4项API/dispatcher通过，修关闭菜单镜像/SSE残留；T245独审7项（15个动作路由子向量）root复跑并6源SHA复算一致；T246实际离线Chrome08共11组已由root验图及全SHA，修传送按钮锁/处理中提示，01–08已归档。T244已交付4个recovery fixture隔离修复、45定向tests/74次构造路径审计，root已审差异并纳入完整默认，所有agent无实服权。
- T247纯只读存档模型17tests/root13字节窗口full-source已过，时效及部分宠物映射仍unknown。T248首次normalUI领取+重登工具已写，T249独审发现两工具缺陷并由root修复，10+3定向过，尚未运行。T245–T249已交付并停止修改；当前活跃任务见末尾复核记录。下一步冻结本批，组装T247固定只读SQL执行driver及故障后的仅观察入口，准备后重新核网关/操作权再调度首次领取。尚未取得真实奖励样本，不消费旧重要资产。
- 全范围仍保留：创建拒绝/中断、成长技能、宠物完整管理/合成、经济任务多人、原版视觉、全地图/资源、长期与浏览器兼容。任何单闭环不代表总目标完成。

## 授权与秘密
本地实现及普通移动/切图/战斗/拾取/关闭自有连接实验已获授权；不得删除重置、消耗重要或不明价值旧资产、DB写入、改概率、影响共享服务/无关玩家、付费或公开发布。凭据仅现有helper内存使用，不进入stdout/argv/报告/截图。T102旧system.dat误读已披露，禁止重读/复述；只读精确已知源。历史证据不重写，新增记录区分静态/离线/合成/真实。

## 最新配置与实施中接线
T228实际d7341c1工具通过，五console退出/12次offline5 close4保持/12源指纹一致；操作权全部释放，evidence/t228-starter-manifest-01.json。11item/4monster列和值已核；8326 duration180/type1，8593/8115 maxCnt999，5904..5910 nonstackable，pet配置208等级输入16、278=35、327/341=38，sp62；不是生成样本/运行内存。T229 pure模型从该证据派生configuration_supported，真实奖励仍未领取；完整manifest归档独立文件。
T230只读复活适配器已交付19新tests/92相关，root已接Standalone公共门禁/路由；T231 root新查询UI/10 JS场景已过，全链4项与1706默认Python/全部JS通过，待冻结后Chrome离线验收。378ff24已冻结代码，尚未实服加载，不可将当前新代码声明真实通过。1348/1420类型冲突保留待解释，未移出总目标。

T240发现旧test_standalone共有fixture只patch WEB，constructor会读真实创建journal/加固sidecar；root已将standalone.RUNTIME和bridge.RUNTIME双重指向独立已resolve临时目录，20相关tests通过。未修改创建数据；后续本批故障测试不访问运行journal。尚未做新实服操作。

## 2026-12-07 01:09 UTC 当前复核
root只读GET再次核：offline5/retry0/connectedfalse/readyfalse/worldnull，last_close4完整login+manager+zone，当前没有starter_reward能力字段。lsof确认为PID42453、本仓库cwd、127.0.0.1:18800；ps确认PPID42447/Python。未重启或POST/SQL；var/t248-runtime-preflight-01.json为本次有限摘要，loaded c4提交沿用此前启动证据，不把进程名当源码证明。新活跃T250固定SQLdriver、T251仅观察重登工具、T252物品8326时效精确静态链研究；均无实服/SQL/进程权限，root继续独占后续真实操作。

T250/T251/T252现已交付停止修改，无活跃subagent。root审查及T253集成完成：63组合tests通过，8326/type1未改变背包规则静态闭合为10800秒；T248与T251等真实工具仍未运行。下一步完整默认/冻结后，root再次核offline并协调自有网关加载新代码，再只执行一次专用奖励正常路径，失败只观察不重发；正常close后固定只读SQL核对。
