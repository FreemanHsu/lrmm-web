# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。总目标未完成，无整体百分比。范围见FEATURES，接口与授权见CONTRACTS，历史见PROGRESS。本次承接前完整状态保留在tasks/T354-363-current-history.md；更早历史按其中链接读取，不将历史角色位置当当前事实。

## 当前代码、运行与操作权

- 主库 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`；main保留143063a，无remote/适用AGENTS。当前HEAD以Git为准；a7c2622包含T360续验工具，9de3520保存最新资产授权，60693f5为卷轴产品实现。
- 自有网关PID43715/父43709/session39789，cwd主库，loaded60693f5b7ae298b5ba7170d01f8ecdd17bde1dce，70个gateway Python源已核，证明var/t354-loaded-runtime.json。仅回环 http://127.0.0.1:18800 。源码修改不会自动变更加载代码。
- **最新实际T361：offline40/retry4、connected=false/ready=false/world=null，last_close39完整关闭login/manager/zone。** T354之后出现4次90秒静默误重连，root已核自有恢复会话并正常退出。下次操作前重新GET核事实，不重复旧会话编号。
- root唯一实服/SQL/console/进程/共享cache操作权；所有sub-agent只有明确文件及离线权。目前无在线角色。不得停止未知进程、争抢端口或重复已完成操作凑证据。
- 启动：`LRMM_PYTHON=.venv/bin/python sh scripts/start.sh`。独立配置/缓存可用，无Windows客户端运行依赖。下一次需T364通过后协调重启自有离线网关并核loaded/fresh来源。

## 最近实际角色与资产

专用uid1/slot1/type0/name1707120701，hero serial7716319698333339649。T361实际恢复epoch39：057/(107,108)、level1、HP16/16、gold0、称号1、无出战宠、装备空。

- 背包12项：槽0=8326×1(duration10800)，1=8593×99，**2=8115×9**，3..6=5904..5907各1，7/8=5908各1，9/10=5909各1，11=5910×1。
- 六只口袋宠：**槽1=208 lv16 variant0、HP121/121 MP35/35，已复活**；2=208 lv16 variant1 HP126，3=208 lv16 variant1 HP136，4=327 lv38 variant1 HP717，5=278 lv35 variant1 HP514，19=341 lv38 variant1 HP689。全部装备槽0。T304交换布局未改变；generation/hash不是永久身份。
- T354只发一次C3，operation `1b7488a1-5264-4117-b4ce-4535ddd6e0e4`，A4→85 confirmed；卷轴10→9，其他资产不变。之后4次恢复未重发，T361新入图完整120B仅原variant与HP/MP按复活语义变更。此为重登入图观察，**没有本轮新SQL保存核验**。
- 原T248奖励墓碑 `b3162d4e-a9ee-4fa7-85f2-18b4a65e124f` / SHA704a1dcb3dedcc3f9d47034fef8627876ead173c0ee0e9b37cf7bd27a0cfdb43 保留，不再次领取；旧806购买授权已执行，不重复消费。
- arlen1707未动：历史T175为111/(176,116)、gold4172224835、8宠31物品；806槽17未使用，3704槽18×986，6162槽5×1，107槽6×3，170槽10×1。旧SQL T128不冒充新核验。

## 当前批次成果与失败边界

- T348–353卷轴协议/权威双证/正常预览取消确认/界面互斥已60693f5集成；T352独审修复，T353离线Chrome最终05九场景通过，前四次失败保留。完整默认2903 Python/76.556秒+全部JS，无资源跳过；末尾paint/CSS由相关UI及Chrome覆盖。
- **T354实际单次复活成功，但整份报告仍failed**：reload后工具未点正常“同步当前连接”，随后共享cleanup的64KiB config界限拒绝合法完整地图。消费confirmed和截图已归档，未改为整单通过。根报告SHA045a3e72ddc0e35ffc045903921050051b3ef166139098e4fd8ee78700cd318d。
- T360正常同步续验在预检发现已自动重连而拒绝，零POST，保留failed。T361 root严格核完整自有恢复前像后仅logout，报告observed，SHAf475aa81c00ada0fd364155fb3a1bf6e1e1eb9beef60ba61031de946fd5e1828。证据统一evidence/t354-scroll-live-and-recovery/。**不再次运行消费工具**。
- T356实际只读两Zone进程磁盘配置均korea（差15），与hero1/pet16条件相符；不是实际召唤结果。evidence/t356-summon-locale-01.json。NPC正价9F尚未真实付款，完整等级/批量复活未完成。
- 已验地图正常移动/受阻/刷新/一次恢复复用T330，正常六面板/快捷键/390px/画布复用T334；不重复区域研究或历史经济实验。

## 活跃任务与下一步

1. **T364 / t362_idle_timeout**：独占gateway/client.py及相关测试，修复在线recv(90)把合法无消息误当断线；69成功前保留入图期限，第一字节后保留完整帧期限，监督绑定Zone的心跳失败，handoff/close清理。T362已定位原心跳无pong，独立现状6tests；生产实现待主审，禁止吞半帧超时重读。
2. **T359**正常召唤→收回工具已交付停写，root17离线tests通过；选择口袋1→出战0，真实8F/BC确认后8C→53/8E/67收回至首空0；准确90拒绝单独报告。正常reload显式同步，不再消耗卷轴。**T365 / t357_scroll_live_review**独立审查，仅自身任务文档。
3. **T363**共享cleanup合法config上限改4MiB，5新边界+13旧关闭tests通过；root已复跑5项。待提交与T359冻结。无真实请求。
4. root完成证据归档、顺序集成/相关回归、协调新网关，仅自有角色做真实召唤收回及超过90秒静默稳定性验证；再按可玩闭环自动进入下一依赖项。阻塞项保留矩阵，不移除。

## 里程碑清理与授权

**T358已实际清理31个旧任务工作树、31个临时本地分支及31个chat附件。** 审计38个独有提交的patch等价/两处人工集成差异，所有任务停止、状态干净；先归档337文件/297620254字节至忽略目录var/milestone-archives/t353，并保存已验证Git bundle。公开审计及执行/后续附件结果evidence/t358-milestone-cleanup/。保留main、当前主集成分支及主库活跃未提交成果；当前仅主库worktree。每里程碑照CONTRACTS执行，无需再问。

用户明确授权测试服任意虚拟资产使用，无需逐次审批；仍保持真实规则、单一操作权、前后数量归属核验、不盲重发。未扩大到现实付费、角色存档删除重置、DB/规则概率/GM写入、共享中断、无关玩家交互或对外发布。凭据仅既有helper内存，不进stdout/argv/报告/截图。
