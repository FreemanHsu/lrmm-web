# 当前任务与运行状态

完整1707复现仍未完成。主库/Users/jun/Repos/lrmm-web，分支codex/1707-complete-client，HEAD以Git为准；main143063a保留，无remote。范围见FEATURES，接口见CONTRACTS；历史见任务记录/T608-current-history及Git，原失败报告不重写。

## 授权与运行
root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。用户已授权全部测试服虚拟资产使用，无须逐笔审批；无现实付费、删/重置存档、改DB/服务器规则/GM、影响无关玩家、公开服务授权。
当前 **offline207/retry1，无网关或SQL，五端口空闲**。T612首次通行尝试冻结e123405，在选角前manager认证205/result0拒绝，生产自动重连206/result1后等待选角；没有选角、Zone连接、移动或资产操作。root核归属后通过epoch206/selection_id3精确取消，close206 login/manager complete；自有网关65281已停、wrapper93222退出143。原失败报告和root取消证据已归档，T612正在补入最新207起点，不放宽运行时自动重连断言。
历史T609终态：T609actual02冻结0221ccd，normalclose203含login/manager/zone complete；自有网关62264停，wrapper81330退出143。T610一console8固定SELECT正常退出，游戏/SQL lease均released。旧sessionID、旧坐标不能替代下一次实际核对。

## 当前角色与资产
专用slot2 1707120702/type0/serial7716523971272904706；最新新203实际017/(113,87)。Lv10/HP44/max44/MP15/free24/SP5，力量17/敏捷5/准确15/幸运5，skill1lv1 allocated4，GP282476。任务1=2，任务2=1进行中，无357。无装备/出战宠。
13槽：0=8326×1 duration10800；1=8593×99；2=8115×10；3..6=5904..5907各1；7/8=5908各1；9/10=5909各1；11=5910×1；12=3704×1。13/14/15的356/354/355已在领取任务2时各消耗1并清槽，不能重放。口袋六宠资源208/208/208/341/327/278、等级16/16/16/38/38/35，全部variant1、HP满；现有召唤要求variant0，不等于按等级即能直接召唤。永久宠serial最近历史7716543578150952967..972，本次未查宠SQL。槽0/1未操作。
跨entry宠物原记录仅T373已证96..99允许变化、完整原文/hash保留且每次PetView重解析；同entry与经济前后严格全记录。T609actual02本次两entry无新增此差异。不得推广为豁免duration/全部raw或SQL时间字段。

## 已验的本批闭环
- T599原d0d12a4→9b7eee4：017/NPC251资源，实际017入图/网页/8move/神树互动已过；T600117191b→7de9b7d消耗模型、rootT602公共session/UI/guard；T604bdfd0e3→4138f04与cb06e9e公共缓存，8图/19actor/9NPC。059/023实服及197自然掉落仍待。
- T606fb4918e→0f1c159，冻结205c880实际Chrome合成5场景/9API/7图；有界正常UI/取消/部分收据/旧会话隔离，非实服。
- T6058670ac9→205c880 actual01冻结824c437仍failed：24真实75，057→003 B0，003→017 B0+B1、20167→20168认证成功。root核新198017/37136及完整状态后关闭196两Zone至199。零经济POST；evidence/t605-root-verification.json只证有限进入/收尾。
- T60952cb378→4197abc，actual01冻结bca1554仍failed：新200017/37136网页及完整资产过，但先等远处NPC导致超时，零move/经济，正常cleanup201。root0221ccd修为原位置仅导航goal，出现后必须核当前实体再对话；14专项0.904s通过。
- T609actual02冻结0221ccd **passed**：新202→8实际75到11387→原251菜单1/2/101/预览取消/唯一领取，42任务2=1+A7+三85；原1/32/预览取消/缺357拒绝零42/85；硬刷新零POST；唯一resync203新66/68/43/13槽/6宠/金币保持，旧拒绝仅history；normaloffline204。root审源码、10图SHA/三图目视及原包，evidence/t609-root-verification.json。
- T610937279b→bca1554，实际SQL冻结8a9aa6d：一次console/8固定SELECT正常退出，29源Git字节与querySHA根审。任务1[1,2,1796684025,1796690807,1]保持；任务2[2,1,1796694080,0,0]；switch8/1001各count1/time0、9/10无行；身份前后一致、13槽全部字段与GP282476匹配。evidence/t610-root-verification.json。非即时hidden delta/多表原子/崩溃耐久证明。
领取UUID002c7d11-e128-4e3a-89fc-e9de1143e80b，拒绝UUIDd6c80c28-bd2e-4f83-a10a-e2562a673f7d，禁止重放；旧task1/拾取UUID见历史。

## 回归与运行边界
51617e0默认4969Python/165.272s通过，随后任务UI在本机Node24.15.0/darwin/arm64原生segfault退出139；孤立复现，原记录保留。准确runtime的单项--no-sparkplug下19组全过，所有未执行的默认后续Node/图标源像素/八图轨迹已补跑通过，零skip。scripts/test.sh只对这一准确环境加局部workaround，无游戏/断言变化；evidence/t609-t610-regression.json说明分段验证，不将原整命令冒称exit0。更早完整732e685默认4908通过为历史。

## 协作与清理
T606已先清；本领取里程碑又清T599/T605/T609/T610四树/临时分支/附件。完整binary patch等价、clean、必要32个T599文件逐字节归档、全历史bundle验证及失败后继关系均记录evidence/t609-t610-worktree-cleanup.json；原失败源码/报告保留在主库。T600成功357提交仍待、T604两新图实际仍待，保留；main和root不动，不推送。
活跃 **T612**（9bac2ae→e123405已集成、root9专项2.637s通过；首次实服认证拒绝后的207起点补丁待验）：树/Users/jun/.codex/worktrees/t612/lrmm-web、codex/t612-quest2-leaf-route，base51617e0，仅新tests/browser/test_quest2_leaf_route_live.py、tests/unit/test_quest2_leaf_route_live_driver.py、docs/tasks/T612-quest2-leaf-route-live.md。只离线编写，root唯一实际操作。另活跃 **T613**：树/Users/jun/.codex/worktrees/t613/lrmm-web、codex/t613-natural-leaf/base92210dc，仅新tests/browser/test_natural_leaf_live.py、tests/unit/test_natural_leaf_live_driver.py、docs/tasks/T613-natural-leaf-live.md。准备实际T612到达023后的有限主人普通197战斗/自然357拾取/恢复，未有未来实际输入不得执行；root独占实服。其它agent均停工。

## 下一步
T612从最新017出发，真实017→059→023、实际B0或已实现B1认证、current collision/移动75及新66/68/43恢复/正常下线；不能再把新gate全预设同服或等待远处全图实体。当前197若可见记录完整实际属性，不以静态spawnbox过滤；本步无战斗消费。随后197自然恢复之叶357（必要战斗/宠物原流程）、拾取、返回017交任务及必要保存；T611有限原配置/召唤限制已主核，勿重复全系统研究。任务2完成后NPC251 open会写隐藏10，下一阶段单独实现，不当只读自动重开。完整1707各系统/资源/多人与长时稳定性未完，任何子里程碑不代表总目标完成。
