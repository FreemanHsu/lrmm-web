# T1041 · 正常神树后续询问集成

范围依[T1041有效合同](T1041-tree-handoff-integration-contract.md)。原251完成态choice1可累加隐藏10，普通打开仍禁；本批新增独立任务面板预览、取消和单次确认，原A7只确认回复观察，不确认隐藏值或保存。主动重复意图、任务3/NPC262另欠。

## 集成与有限验证

T1040纯模型已在8679a947。T1043 3bc3e543顺序集成为f6e1485b；T1042 66f2f60f及da759cb8顺序集成00cde826/12618796。子树与独有产物保留待里程碑归档。

root新增QuestHandoffSession，复用旧任务完整资产门、DialogSession和真实Connection write guard；独占A7先于通用parser。当前可信角色日志保留原意图、完整前像、实际水位和原A7；已写/存储不明不会恢复为可发送准备。宿主独占task由HTTP等待者shield隔离，旧连接/旧实体/晚drain异常不能撤销终态或影响新连接。候选绑定真实对象及完整前像digest，版本耗尽锁存。

正常QuestActionUI组合子组件busy/localBusy，原共享面板无自门递归；完整快照、SSE、清理和绘制复用原调用链。新增正常任务面板入口与quest_handoff事件过滤，旧NPC完成态提示转向显式预览，未开放普通open。隐藏值与保存三字段始终null/false/false。

本批证据位于[evidence/t1041-root](../evidence/t1041-root)：

- 99项相关Python（40journal、20host、4实际Standalone类链、原任务/消费/Standalone相关），主库依赖，不再依赖子树PYTHONPATH；全部通过。集合包含旧相关项，不作为新增功能数量。
- 25项组件UI、19旧任务UI、19硬刷新；两类quest事件transport过滤通过。
- 正常Chrome12项，随机loopback静态服务，所有游戏/API/外部网络被阻止；生产LiveConnection hydration/event与任务面板，显式模拟post和权威数据。预览/取消零请求、双向共享忙锁、真实DOM实体替换失效、一次确认、SSE终态优先、历史禁止误发而释放其它面板。3图已root目视。不是实服A6/A7、保存或恢复证明。
- 完整默认源1309份稳定，Python7781运行/7报告跳过/3error+3failure。修复下述两类host问题后79相关通过；全部默认JS/地图/画布余段最终exit0，跳过保留。原整命令exit1，不重复不变全套Python，也不称首次整轮通过。

## 原失败与修复

1. 初次host20错是macOS临时目录`/var`符号路径被安全journal拒绝；fixture改用resolve，原错误日志保留，无产品放宽。
2. journal独立审查发现全局revision9→10仍重复收取最大增长预留，极限容量下prepare可过而mark失败；固定MAX_COUNTER宽度预算。原独立probe与6个子用例失败保留，修后原probe/40journal通过。
3. 实际Standalone/Connection独立探针发现最终guard未覆盖合成、复活、回城三类入口门；修为own-permit内重核完整check_shop_idle。九类跨业务门在预约后逐项拒绝，均0帧/not_sent。
4. 候选版本饱和时第一次禁用、下一次可能重新开放同revision；已独立锁存，连续读取仍禁用。
5. 对话预约失败后准备记录终态落盘错误未独立锁存host故障；修为已知零发送not_sent/unconfirmed、storage_fault，禁候选并只清本ID预约。真实_store.write第二次失败探针证明，不伪装may_have_sent，也不保留可续发pending。
6. 首次Chrome静态server因sandbox禁止listen未启动；原报告保存。之后获环境执行权限的同一隔离检查通过，没有游戏服务/账号访问。

独立host原4项探针+修后12项实际类链探针、原报告均存档，不与99相关检查叠加成唯一通过数。根审后删去standalone未使用的旧import，行为无变；整个最终工作状态由默认回归源指纹绑定。

## 部署与执行边界

本批fresh只读确认自有94250/94249、offline725、world/pending空、zone0、724完整关闭。两次既有console只读取得两个Zone cwd的251脚本SHA与原证一致、可执行文件同原5746dc0f；均正常登出，lease released，网关状态未变。此为磁盘/执行文件，不是Lua VM globals或隐藏值。

仍加载旧4641abea；本批未登录、未移动或发出251询问。后续root先完成回归、冻结并在fresh空闲下正常重载，再按实际slot2起点复用现导航、唯一询问与原包、刷新、独占恢复、完整资产及存档观察；不重演任务2领取/提交。原活动宠HP/MP跨恢复回退继续未解决。

## 默认回归收尾

不完整selected character触发摘要AttributeError：改为严格dict绑定或安全不可用，不让辅助摘要中断普通入图。旧owner epoch/phase/private context包触发无关quest_handoff通知：仅当前handoff及owner上下文允许被动发布，不放宽原旧包隔离断言。原3error/3failure、源前后指纹、79相关复核均保留。

默认JS余段的旧monster-stun合成DOM夹具只载旧任务组件，生产构造切片新增组件后TypeError。补载真实QuestHandoffUI及其7个作用域节点；产品constructor不改成忽略缺失。10个bind夹具组及全部剩余默认JS/地图/画布exit0，原停止日志保留。

## T1045/T1046 有限实服收束

真实运行源码be46f46d：slot2 fresh726/023经727/059到728/017，共50次普通主人移动；六宠均口袋，五次entry原66/30份67/五份68与121次资产观察重核。写前一次正常恢复729/C=T，正常预览取消零POST；唯一tree-handoff六字段body、唯一A6 choice1与原89B A7精确指引，原sequence509→510。正常硬刷新零POST，写后730历史prior_session防重、一般锁释放，正常731完整关闭。root目视真实地图/NPC/回复/历史提示；不是Windows对照。

T1046前后各五固定SELECT、首尾实际身份核同且console正常退出。switch10从缺行变count1/time0，其它所选任务/hidden字段不变。只有区间与一次addw相容；不证明Lua即时前态、写函数返回、无延后旧写、保存屏障或完整存档。UI的null/false/false保持，未重发交接。before/after操作权均released。

证据：`docs/evidence/t1045-actual01`（89MB原report无损gzip，manifest含原始/归档SHA及本地保留路径）、`t1046-before01`、`t1046-after01`。root入口独立审查的原收尾/UTC重入失败及修复保留；执行本身无失败。完整默认检查复用原T1041结果，不因新编排工具机械重跑全套。

此项只收束一个可玩流程。主动重复询问意图、真实不同A7/未决切点、跨进程历史显示、Windows对照与任务3正常NPC依赖继续欠项，总客户端目标未完成。
