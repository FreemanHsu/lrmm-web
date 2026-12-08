# 当前任务与运行状态

完整1707复现仍未完成。主库 `/Users/jun/Repos/lrmm-web`，集成分支 `codex/1707-complete-client`；HEAD以Git为准。main143063a保留、无remote、不对外发布。范围见FEATURES，公共接口见CONTRACTS。此前详细过程已归档[历史状态](tasks/T652-current-history.md)，不再作为活跃任务。

## 唯一操作权与运行状态

root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。所有测试服虚拟资产已获长期使用授权，无须逐笔询问；无现实付费、删除/重置存档、DB/规则/概率/GM修改、无关玩家或公共暴露授权。agent仅离线且按文件归属工作。

当前无网关、游戏会话或SQL控制台。最后实际游戏为T649：269恢复后正常offline270/retry1/closed269，login/manager/zone三连接complete。网关16351已停、自有隧道释放；末次现场五端口18800/34005/33286/33167/33168无监听。T650三次SQL均已正常退出，所有lease released。下次启动须现场核fresh270/retry0/last_closeNone，不能把旧PID/坐标当运行事实。

## 最后实际角色与资产

专用slot2 **1707120702** / type0 / serial7716523971272904706；T649新66为057/[130,97]。Lv14，HP56/56，GP1717867，free44/SP9，skill1lv1 allocated4，任务1=2/任务2=2，无装备。槽0/1角色未操作。主人XP不在66，不声称已验其保存。

12占用背包槽：0=8326×1 duration10800；1=8593×99；2=8115×9；3=5905×1、4=5904×1；5/6=5906/5907各1；7/8=5908各1；9/10=5909各1；11=5910×1；12空。3/4交换已实际保存，不能照旧布局复位。357已被任务2提交消耗。

六只均口袋、无出战宠：slot0资源208/Lv17/variant0/HP68/132、XP36569/base30753/next39848；slot1资源208/Lv16/variant0/HP131/131、XP23569；slot2资源208/Lv16/variant0/HP121/121、XP23569；slot3/4/5资源341/327/278，Lv38/38/35，variant1。全sex0、原选定SQL mixnum0；无宠物装备。slot1/2分别由T641/T644真实金币复活。最近SQL保存核验仍T643（在slot2复活前），不得冒称覆盖之后存档。

**任务2已提交完成，不得再次提交或自动打开NPC251。** 完成后choice1会写隐藏switch10。NPC262/task3配置type52/map0/x0/y0常规入口受阻，未知动态入口未排尽；保留范围，不为它重开006地图研究或改服。

## 已集成的本批功能与证据

- T647/T648查询入口已由T649冻结aee2f58实服验收：正常UI mode1/唯一C1、真实9C060164/C20000000304、取消零POST、硬刷新保留结果、269恢复清旧服务/选择、正常offline270。root44原包及完整资产/源码检查见evidence/t649-root-verification-01.json。六宠同性的0%不代表随机失败。
- T651纯A0/A3模型原028840f→129bf4d；T653执行确认UI原9f2b082→7ecb4d0；root会话711e5e5和完整profile guard修复57897b2已接单写、源/金币/完整其他资产、owner91/67+BE+A3共同确认、关闭pending锁及恢复旧未确认history。T654独审发现同ID profile漂移，已修并12专项通过。**生产profile provider仍None、capabilities仍read_only，尚未发送真实A0。** T656已补离线技巧经验前像/成长校验；新的真实44、实际成功失败、执行恢复及保存仍待。
- T650原61a35e2→5ee48f7、ed35647→c8b2dbc：schema01实际2SELECT因原整数schema假设拒绝，正常退出，failed证据保留。c8b2dbc冻结schema02三SELECT+candidate01五SELECT成功，35源码/原数字帧根审见evidence/t650-root-verification-01.json。S_Data十选列均varchar可NULL；严格数字文本后才转换，未读全行/秘密。
- 实际候选197/208/247/256/278/327/341：race3/1/6/7/5/7/6，base11/16/11/11/35/38/38，forbid均0。七种彼此的type2/1/0配方0行；**仅说明该候选集合无匹配，不代表环境无合成。** 后续改查当前四宠可匹配的其他资源。

此前已验的完整玩法证据继续复用：T627自然357拾取/成长、T615任务2提交+T630恢复/T626保存、T634/T636背包交换与首85恢复、T639原NPC图像+移动、T641正常复活+T643选定SQL、T644首BE中断恢复。位置/资产以以上最新快照为准，原failed/partial报告不改判；详情见历史状态及各root-verification。

## 当前活跃任务

共同基线6d5fad5，两树已关联当前聊天：
- **T655 codex/t655-synthesis-partners**：有限只读工具/专项/任务记录。复用已验schema，当前208/278/327/341及race1/5/7/6至少一边锚定，查其他伙伴及必要结果数值；不因工具HEAD更新重复完整schema发现。实际查询仍仅root。
- **T656 codex/t656-synthesis-technique**：954601c→5fd6474已集成、agent停工。原44 exact22B/10技巧、A3 skill1..10已证，root已接world/SSE/成长确认及UI经验；88相关unit、29入图/执行、36UI通过。待本批验清树；新的实际44和成长/保存未验。

root负责公共接口、会话/UI接线、集成、真实操作及验收。两agent不得访问实服、SQL、Chrome、进程、配置、凭据或共享缓存。交付仅待验收，不能自称完整功能完成。

## 回归、清理与下一步

最近默认检查本轮完整exit0：5348Python/214.706s及全部Node/资源，资源skip0。开始代码对应711e5e5；期间T650元数据修正另行集成，14专项单独复核，之后profile guard修复12专项通过；不能冒称默认整条绑定最终单个commit。见evidence/t652-regression-01.json。新实服步骤必须记录新提交/工作树指纹，不复用旧实测名义。

本批T650/T651/T653三个已停工的限定交付已审并集成、逐提交binary补丁等价、无独有var；bundle先验，任务树/临时分支/附件已清，见evidence/pet-synthesis-execution-preparation-cleanup.json。T654只读无树。此前清理沿历史记录；当前仅保留T613/T625未验原正向driver、T655/T656活跃树、main及主集成分支。每个里程碑继续同样清理。

下一步：审接伙伴配置与技巧必要证据 → 用既有地图/真实移动及核心拾取机制自然准备有效异性组合 → 正常UI执行真实随机合成、拒绝/取消/中断恢复 → 新入图及必要选定存档核对。仅具体未知阻碍时继续调查；不重复已验C1或低风险检查。全系统、全部有效资源/原版对照/多人/长期兼容范围继续保留FEATURES，不能将本闭环当完整客户端完成。
