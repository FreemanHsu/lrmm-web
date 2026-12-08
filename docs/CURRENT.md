# 当前任务与运行状态

完整1707复现仍未完成。主库 `/Users/jun/Repos/lrmm-web`，集成分支 `codex/1707-complete-client`；HEAD以Git为准。main143063a保留，无remote、不对外发布。FEATURES为范围入口，CONTRACTS为公共约定；历史见tasks/T652、T660、T664、T666。

## 唯一操作权与运行状态

root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。所有测试服虚拟资产已获长期使用授权，无须逐笔询问；不授权现实付费、删除/重置存档、DB/规则/概率/GM修改、无关玩家或公共暴露。子agent只按有限任务离线工作。

当前无网关、游戏会话、SQL或Chrome。T666 actual04冻结47f67c9真实通过，303从003/[192,48]返057→304有效查询/取消→305生产resync→正常offline306/retry1/closed305，一zone及login/manager完整关闭。自有44969已停，var/t666-root-lease-04.json released。下次启动必须现场核fresh306/retry0/last_closeNone与五端口，不能沿用旧PID或会话。

## 最后实际角色与资产

专用slot2 **1707120702** / type0 / serial7716523971272904706；305新66为057/[130,97]。Lv15、HP59/59、GP2827812、free49/SP10，skill1lv1 allocated4、任务1=2/2=2，无装备，完整44十槽均0。主人XP不在66，不声称累计XP保存已验。

背包12占用槽：0=8326×1 duration10800；1=8593×99；2=8115×8；3=5905×1、4=5904×1；5/6=5906/5907各1；7/8=5908各1；9/10=5909各1；11=5910×1；12空。3/4交换已保存不复位；任务2的357已提交。

七宠全部口袋、无active：0=208/Lv17/sex0/variant0/HP68/132、XP36569；1=21/Lv9/sex1/variant0/HP39/39；2=208/Lv16/sex0/variant0/HP121/121、XP23569；3/4/5=341/327/278、Lv38/38/35、sex0、variant1；6=原active0的208/Lv16/sex0/variant0/HP131/131、XP29269。无宠物装备。最新新67及全资产恢复见T666 actual04；最近SQL仍T643，不冒称覆盖之后成长/复活/召回。

**任务2已完成，不得再次提交或自动打开NPC251**（完成后choice1写隐藏switch10）。NPC262/task3常规配置入口受阻，未知动态入口未排尽，保留范围；不为此重开006研究或改服。

## 最新验收与未完成

- T660 actual08自然21核心：真实自有击杀/新70→唯一81→新67+本人87/confirmed、恢复290、offline291已根审；原失败01–07保留，见t660-root-verification-08.json。
- T664 actual01冻结b6af56f：真实唯一C3/A4/85复活新21、8115 9→8，8C/53/8E/新67召回首空6，全资产已核。新059全七口袋但旧manager名单屏障未69，原failed不改判；root正常关闭294。78d93c8修为当前owner lifecycle active+generation、socket guard复核，8专项/T66758专项通过。
- T666 actual01实际295新059/69/ready证实生产修复；旧坐标30,64假设与新66的30,66不符，正常关闭296。actual02已31段75、059→017→003，画布hitbox点击前挡住而failed，正常关闭300。actual03又3段75，第四pointer无HTTP/选择/待确认/新75超时，正常关闭302。各失败、正常操作和全资产独立核验原样保留，不因后续通过改判。
- T666 actual04真实23段75及003→057，NPC28 mode1唯一9B/C1→C2 `c21e021e0304`：显示30%、技巧2、基础30%、损失3+span4。当前tax100/费用2600；正常预览包含无辅助物品和双结果代价，取消零POST/A0；305恢复全资产和44、旧服务/查询/选择隔离，正常offline306。root685源/107静态/7图/553原包核验，evidence/t666-root-verification-04.json。**仍无实际A0/合成随机结果/技巧增长或选定SQL证明。**

## 活跃任务与下一闭环

T664/T666已验收；T667/T669只读复核停工。T668独立交付1b550a42（共同32beb3f），18专项通过、T669独审通过，root已读代码，已顺序集成1b550a4→dfdb355，root18专项1.961s通过，真实T666 baseline离线校验通过；worktree codex/t668-synthesis-execute保留。只新增一次正常UI合成driver/专项/task；root已将其walk接入当前有限native合法且画布可点的端点选择。当前无其他活跃执行者。

下一闭环直接复用T666真实passed基线：057当前新66位置→一次9B/C1当前有效查询→正常预览并确认唯一无材料A0（主0的208Lv17sex0、副1的21Lv9sex1，2600GP）→实际91/67/BE/完整A3与技巧核对→生产resync全资产/旧receipt隔离→正常关闭。接受服务器真实成功或随机失败，不挑选结果、不自动重复A0。独立raw捕获路径、前缀长度/SHA与root lease绑定。材料、其它配方、随机另一分支、SQL保存及完整复现范围仍留FEATURES，不以单闭环代替总完成。

## 回归、工具与里程碑整理

默认02：5439Python/220.891s+全部JS/缓存地图检查 exit0、无资源跳过，evidence/t664-entry-regression-02.json。默认01的三处旧夹具失败保留：历史manager断言及直接造entry未owner context；root修夹具保持真实socket排队/写后失效断言，T667独审支持。生产其后未改；T666最新26专项3.531s通过，36合成UI组通过。

导航工具复用原native双路径与当前碰撞，最多8个未遮挡候选、实际画布检查后再派发；最多3次严格已证未派发pointer尝试（无HTTP/pending，epoch/retry/context/motion/75计数/全资产不变）。实际已派发或未知请求绝不重发；正常当前位置来自新66而非历史坐标。仅工具适配，不改服务器规则。

T664本里程碑已核停工、完整binary patch5dde429→2a95a10等价集成、干净且无ignored独有产物/进程CWD，bundle验证归档后工作树/分支/附件移除，evidence/synthesis-core-return-cleanup.json。此前T660/T613/T625已清，证据保留；当前仅main、主集成与待实测T668。每个验收里程碑继续安全清理，不动活跃/未验/用户成果，不推送。

当前将启动T668 actual01，root持唯一实服操作权。运行中先核var/t668-root-lease-01.json、var/t668-synthesis-actual01/report.json及现场PID，不能沿用上方离线状态重复登录。冻结后零源码编辑，基线仅T666实际04；一次A0，真实成功或失败均记录，未知结果不重发。
