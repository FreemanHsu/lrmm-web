# 当前任务与运行状态

完整1707复现仍未完成。主库/Users/jun/Repos/lrmm-web，分支codex/1707-complete-client，HEAD以Git为准；main143063a保留，无remote。范围见FEATURES，接口见CONTRACTS；历史见任务记录/T608-current-history及Git，原失败报告不重写。

## 授权与运行
root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。用户已授权全部测试服虚拟资产使用，无须逐笔审批；无现实付费、删/重置存档、改DB/服务器规则/GM、影响无关玩家、公开服务授权。
当前 **offline220/retry2，无网关或SQL，五端口待下次再次核对**。T613actual02冻结bc48f09：217管理认证拒绝后按完整实际关闭链续接218，02320866起步；3实际75到targets19667/18472/17584，绕山壁后原197离开视野，零attack/pickup，结果partial。唯一resync完整close218→新21902317584，正常close219→offline220；PID68366已停、wrapper12245退出143。root按原认证snapshot+SSE逐条重放认证门禁，两次66/68/43/12宠67、3真实75及所有资产保持通过，evidence/t613-root-verification-02.json，不证战斗/随机叶。
历史T613actual01仍failed：新213见197满HP57、1move后恢复214被拒→215成功，root关闭至216；原证据保留。
历史T612actual02冻结7baba27：20801711387→23实际75→20905975228→21002322066，两个B0/零B1、attempt208单Zone；resync新211和正常offline212已根审185原包及059/023/恢复截图。
T612actual01冻结e123405原failed保留：manager205拒绝→自动206选角，零select/Zone/移动/资产；root精确取消至207。随后11a297c→7baba27只增加此已核207起点，运行时自动重连仍拒绝。历史T609任务领取/拒绝及T610选定SQL证据继续有效，不冒称本次重新SQL。

## 当前角色与资产
专用slot2 1707120702/type0/serial7716523971272904706；最新新219实际023/(175,84)。Lv10/HP44/max44/MP15/free24/SP5，力量17/敏捷5/准确15/幸运5，skill1lv1 allocated4，GP282476。任务1=2，任务2=1进行中，无357。无装备/出战宠。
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
T612两提交已集成/验收，任务停止，已清树/临时分支/附件，完整binary patch等价及全历史bundle验证见evidence/t612-worktree-cleanup.json；T600成功357提交未验、T604的197实际采集及实体表现仍待，保留。T613已交dbc8c1c（base92210dc），树/Users/jun/.codex/worktrees/t613/lrmm-web/codex/t613-natural-leaf，三个新文件：有限023主人普通197战斗/自然357拾取/一次恢复。root审查/集成及20离线专项已过，bc8cb9d→bc48f09修正31专项2.714s过，actual02认证/恢复已根审但目标离开视野；T613仅继续攻击前有限搜寻/重选（最多3候选/24段、发出后不换目标），增加最新正常partial三文件proof输入。另T614活跃：独立/Users/jun/.codex/worktrees/t614/lrmm-web/codex/t614-map023-actors/base2953b6f，5ce8ed6→30e084e已集成原198/215/247/256；root重建23actor并核122缓存条目，7旧+4新专项分段通过；主缓存已更新、必要60文件归档，actual02四新atlas真实加载、截图确认198与原197，其他三个在视野内绘制/全时序仍待，树保留；T615活跃：/Users/jun/.codex/worktrees/t615/lrmm-web/codex/t615-quest2-return-submit/basebc48f09，仅新driver/unit/task，准备未来真实357根审后023→059→017原神树32唯一提交/恢复，暂无输入不可执行；其它agent停工。

## 下一步
使用真实T612报告/终态/root proof绑定T613，当前023入口未见197，有限走向原layer4真实格寻找当前实体；不推断全图没有刷怪。自然357拾取后返回017交任务与必要保存。023附近小鬼/小可爱/绿幽灵仍临时标记、对象动画及全视觉还原保留缺陷，后续按真实资源接入；不要为了全量盘点阻断本玩法闭环。T611已有原配置与召唤限制复用。完整1707未完成。
