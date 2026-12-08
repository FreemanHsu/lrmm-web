# 当前任务与运行状态

完整1707复现仍未完成。主库 `/Users/jun/Repos/lrmm-web`，集成分支 `codex/1707-complete-client`；HEAD以Git为准。main143063a保留、无remote、不对外发布。范围见FEATURES，公共接口见CONTRACTS。此前详细过程已归档[历史状态](tasks/T652-current-history.md)，不再作为活跃任务。

## 唯一操作权与运行状态

root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。所有测试服虚拟资产已获长期使用授权，无须逐笔询问；无现实付费、删除/重置存档、DB/规则/概率/GM修改、无关玩家或公共暴露授权。agent仅离线且按文件归属工作。

当前无网关、游戏会话或SQL控制台。最新T660 actual07冻结2871e23：287真实023再击杀21并产生核心id15/[102,188]，尚未拾取/无81；角色仍15级、GP2457830/XP21100，active208Lv16经验27369。战后真实BD将HP128→130，旧peaceful比较未纳入被动更新而failed。root已按连续owner_pets/原包规则重放BD，全资产核对通过；现补仅实际BC/BD证据驱动的被动宠物状态账本，其他资产仍严格一致。正常offline288/retry0/closed287，三连接complete，gateway35011停/lease07 released；evidence/t660-core-actual07及root-verification-07。主人023/[106,184]，宠物最后[100,190]→[102,188]。下次现场核fresh288/retry0/last_closeNone及端口，以真实新66/67续接，旧地面核心不跨epoch归属。

## 最后实际角色与资产

专用slot2 **1707120702** / type0 / serial7716523971272904706；T660 actual06在023，最后主人75目标[106,184]。Lv15，HP59/59，GP2457830，free49/SP10，skill1lv1 allocated4，任务1=2/任务2=2，无装备。槽0/1角色未操作。主人XP不在66，不声称已验其保存。

12占用背包槽：0=8326×1 duration10800；1=8593×99；2=8115×9；3=5905×1、4=5904×1；5/6=5906/5907各1；7/8=5908各1；9/10=5909各1；11=5910×1；12空。3/4交换已实际保存，不能照旧布局复位。357已被任务2提交消耗。

六只，其中原slot1已实际召唤到active0；其余五只口袋：slot0资源208/Lv17/variant0/HP68/132、XP36569/base30753/next39848；active0（原slot1）资源208/Lv16/variant0/HP130/131、XP27369；slot2资源208/Lv16/variant0/HP121/121、XP23569；slot3/4/5资源341/327/278，Lv38/38/35，variant1。全sex0、原选定SQL mixnum0；无宠物装备。slot1/2分别由T641/T644真实金币复活。最近SQL保存核验仍T643（在slot2复活前），不得冒称覆盖之后存档。

**任务2已提交完成，不得再次提交或自动打开NPC251。** 完成后choice1会写隐藏switch10。NPC262/task3配置type52/map0/x0/y0常规入口受阻，未知动态入口未排尽；保留范围，不为它重开006地图研究或改服。

## 已集成的本批功能与证据

- T647/T648查询入口已由T649冻结aee2f58实服验收：正常UI mode1/唯一C1、真实9C060164/C20000000304、取消零POST、硬刷新保留结果、269恢复清旧服务/选择、正常offline270。root44原包及完整资产/源码检查见evidence/t649-root-verification-01.json。六宠同性的0%不代表随机失败。
- T651纯A0/A3模型原028840f→129bf4d；T653执行确认UI原9f2b082→7ecb4d0；root会话711e5e5和完整profile guard修复57897b2已接单写、源/金币/完整其他资产、owner91/67+BE+A3共同确认、关闭pending锁及恢复旧未确认history。T654独审发现同ID profile漂移，已修并12专项通过。**生产已接T655九条已验有向配方，capabilities执行入口已开放；必须取得真实有效C2及异性完整双源才能发A0，目前尚无真实A0。** T656已补离线技巧经验前像/成长校验；新的真实44、实际成功失败、执行恢复及保存仍待。
- T650原61a35e2→5ee48f7、ed35647→c8b2dbc：schema01实际2SELECT因原整数schema假设拒绝，正常退出，failed证据保留。c8b2dbc冻结schema02三SELECT+candidate01五SELECT成功，35源码/原数字帧根审见evidence/t650-root-verification-01.json。S_Data十选列均varchar可NULL；严格数字文本后才转换，未读全行/秘密。
- 实际候选197/208/247/256/278/327/341：race3/1/6/7/5/7/6，base11/16/11/11/35/38/38，forbid均0。七种彼此的type2/1/0配方0行；**仅说明该候选集合无匹配，不代表环境无合成。** 后续改查当前四宠可匹配的其他资源。

此前已验的完整玩法证据继续复用：T627自然357拾取/成长、T615任务2提交+T630恢复/T626保存、T634/T636背包交换与首85恢复、T639原NPC图像+移动、T641正常复活+T643选定SQL、T644首BE中断恢复。位置/资产以以上最新快照为准，原failed/partial报告不改判；详情见历史状态及各root-verification。

## 本批验收及活跃任务

- T655/T656已集成清理：实际9条有向配方/18物种、44十槽/A3技巧成长接线；原静态和离线结论保留各任务及证据，不代表真实A0已验。
- **T657已停工验收**：dbce200→643aadc，冻结643aadc实际五SELECT/单console正常退出，11mob/7zone/47冻结源根审，evidence/t657-root-verification-01.json。21在023层1、rate20/mob_able1；其他低伙伴在006，优先21已有路线。完整六组0/未知保留，无实际spawn/核心概率结论。SQL lease released。
- **T658只读复核已停工**：未见新增可复现接线缺陷，34unit/36UI及内存检查，tasks/T658-technique-integration-review.md。默认发现旧测试单字节44夹具错误已修，生产严格parser未放宽。
- **T659已停工验收**：74d3a31→162265a，默认32种含九伙伴，root共享cache已重建、manifest133文件全核，13原像素/引用/历史构建专项30.221s通过，evidence/t659-root-cache-01.json。配置选图≠实服出现/Windows视觉验收。
- **T660已集成待实服验收**：codex/t660-synthesis-core-live，关联独立树，基线643aadc。仅新增root真实浏览器driver/关键离线专项/任务：正常057→003→017→059→023、023新66静止时召唤满血slot1 Lv16 208（131/131），保留Lv17 slot0、有限资源21自然战斗/核心拾取、实际44/新67+87/恢复与归属关闭。最多30击杀/15分钟/300移动；无样本partial，实际sex0仍保留且不称异性配对。a628608→3d72649，agent停工，root14专项通过后实际运行。不是重交任务2，不打开NPC251。

- **T661已验收停工**：024132f→1d3250c；root实际Chrome发现兄弟面板未锁，536c0c4修复，5场景/7图/107源根核通过，正常关闭Chrome/静态服务。全部默认JS+缓存段通过。明确synthetic，无实服A0/资产结论。必要证据已归档，补丁等价/bundle验证后树/分支/附件已清，evidence/synthesis-execution-browser-cleanup.json。


root独占实服/API/SQL/Chrome/进程/共享缓存；当前全部无连接，offline288及资产如上。T662只读审查已停，无文件改动。

## 回归与后续

最新完整默认冻结**643aadc**：`sh scripts/test.sh` exit0，5389Python/201.603s和全部JS、缓存地图检查，无资源跳过；evidence/t656-regression-03.json。前两次失败保留：01旧44夹具等待由root中断130；02四文件五处旧44导致20errors/5379项，JS未执行。完整22B synthetic包修正后28专项通过再跑完整03；没有改预期绕过失败。

当前准备里程碑只接受有限配置/图像与离线接线，不升级完整合成功能。T657/T659已按停工、完整补丁等价、独有日志归档及bundle验证完成清理，两工作树/临时分支/附件已移除（evidence/synthesis-core-preparation-cleanup.json）；T660活跃保留，T613/T625原正向driver未验保留，main/主集成保留。每里程碑继续清理。

下一步：审T660 → 正常UI沿已有地图实际移动到023层1、召唤/自然核心获取并恢复 → 用实际异性核心与现存208组成有效C2 → 真实A0成功/失败、异常恢复与必要保存。配方208+21→269门槛0，只有当前完整44/有效C2/完整双源才能执行。材料/其他711配方/全部功能矩阵范围继续保留，不把单闭环当完整客户端。

T660 actual01暴露验证脚本假设错误：生产仅对选定opcode发generic protocol事件，44实际计数及synthesis_techniques事件齐全。修正为当前epoch完整数组事件+实际44接收计数；保留原包根审，不修改生产trace。fresh epoch由当次离线快照和root lease精确共同绑定，允许正常结束后的272。下一actual02沿相同已声明范围，不重做已验离线浏览器。

actual03从已根审的actual02当前位置续接；只在零POST、无pending/errors、epoch/latest及浏览器world/generation未变、明确新选中当前怪物且armed仍MOVE时，最多重试画布选择3次。任何已发请求或未知结果均不重发；新增指针诊断仅记录非认证UI和源码帧。

actual03失败原因已明确：region_metadata的label1原刷怪矩形不等于当前collision的metadata；后者静态label0只投影出口等通行标记。actual04改用已固定原XMP的ordered_regions label1矩形规划，仍以当前flags/metadata和原生分段路径验证；原03报告保留failed，不称核心已取得。
