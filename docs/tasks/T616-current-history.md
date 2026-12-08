# 当前任务与运行状态

完整1707复现仍未完成。主库/Users/jun/Repos/lrmm-web，分支codex/1707-complete-client，HEAD以Git为准；main143063a保留，无remote。范围见FEATURES，接口见CONTRACTS；历史见任务记录/T608-current-history及Git，原失败报告不重写。

## 授权与运行
root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。用户已授权全部测试服虚拟资产使用，无须逐笔审批；无现实付费、删/重置存档、改DB/服务器规则/GM、影响无关玩家、公开服务授权。
当前 **fresh offline222/retry0，root独占网关PID75912/cwd主库/冻结94e9248；wrapper13104运行，无SQL**。T616待预检及默认回归后唯一执行，lease=var/t616-root-lease.json；其它agent均无实服操作权。T613actual03冻结47fa52d：221入023/[175,84]，5实际移动后对当前197/4:176/Lv11/HP52发1次普攻，角色伤害2/0/6、怪物未死。原BD绝对HP44→27→8→10（不能用伤害字段自行替代），阈值后1次stop并正常close221→offline222；零拾取、恢复因低血跳过，结果partial。PID70152已停、wrapper43445退出143。战后latest position_valid=false/position_requires_resync=true，不能把cell/target当当前存档坐标；下一次66必须核实际位置。root源码/原包/全资产及HP链已核，evidence/t613-root-verification-03.json。
历史actual02冻结bc48f09认证217拒绝→218成功、3move/完整恢复219与normaloffline220已验；目标离开视野零战斗，原partial保留。
历史T613actual01仍failed：新213见197满HP57、1move后恢复214被拒→215成功，root关闭至216；原证据保留。
历史T612actual02冻结7baba27：20801711387→23实际75→20905975228→21002322066，两个B0/零B1、attempt208单Zone；resync新211和正常offline212已根审185原包及059/023/恢复截图。
T612actual01冻结e123405原failed保留：manager205拒绝→自动206选角，零select/Zone/移动/资产；root精确取消至207。随后11a297c→7baba27只增加此已核207起点，运行时自动重连仍拒绝。历史T609任务领取/拒绝及T610选定SQL证据继续有效，不冒称本次重新SQL。

## 当前角色与资产
专用slot2 1707120702/type0/serial7716523971272904706；最新已确认地图023；221入图17584，战后位置待新66。Lv10/HP10/max44/MP15/free24/SP5，力量17/敏捷5/准确15/幸运5，skill1lv1 allocated4，GP282476。任务1=2，任务2=1进行中，无357。无装备/出战宠。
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
T612两提交已集成/验收，任务停止，已清树/临时分支/附件，完整binary patch等价及全历史bundle验证见evidence/t612-worktree-cleanup.json；T600成功357提交未验、T604的197实际采集及实体表现仍待，保留。T613已交dbc8c1c（base92210dc），树/Users/jun/.codex/worktrees/t613/lrmm-web/codex/t613-natural-leaf，三个新文件：有限023主人普通197战斗/自然357拾取/一次恢复。root审查/集成及20离线专项已过，bc8cb9d→bc48f09修正31专项2.714s过，actual02认证/恢复已根审但目标离开视野；7068054→47fa52d已集成，36专项4.377s过；actual03真实战斗证明裸装角色不足，T613停工，下一步复用已验补血/8115复活/16级宠物召唤准备战斗，全部虚拟资产使用已获用户授权。另T614已停工待范围验收：独立/Users/jun/.codex/worktrees/t614/lrmm-web/codex/t614-map023-actors/base2953b6f，5ce8ed6→30e084e已集成原198/215/247/256；root重建23actor并核122缓存条目，7旧+4新专项分段通过；主缓存已更新、必要60文件归档，actual02四新atlas真实加载、截图确认198与原197，其他三个在视野内绘制/全时序仍待，树保留；T615已停工待集成：/Users/jun/.codex/worktrees/t615/lrmm-web/codex/t615-quest2-return-submit/basebc48f09，已交24576f0→19a4da1（root已集成，真实执行待357），仅新driver/unit/task，22离线专项；未来真实357根审后023→059→017原神树32唯一提交/恢复，暂无输入不可执行；其它agent停工。

## 下一步
先恢复战斗准备：角色HP10，普通3704槽12×1、8115槽2×10，六宠variant1中slot0/resource208/Lv16可按已验原复活与召唤路径处理；由当前真实66及经济收据核验，不盲重发。原同类T354/T359证据复用。准备完成后用原宠物战斗控制采集自然357，再返回017交任务/保存；未得357不可启动T615。额外伤害字段样本(13,4)/(12,7)与BD27/8保留，含义/完整表现不臆断。023实体资源接入和视觉边界见T614；完整1707仍未完成。

## 当前分派（8ce3899起）
T616 在独立 t616/codex/t616-pet-combat-preparation 基于8ce3899，只新增正常UI回血/8115复活/召唤的driver、unit、任务单；T617 在独立 t617/codex/t617-attack-members 同基线，只改正常战斗成员选择UI与专项/任务单。均无实服/API/浏览器/配置/共享缓存权限，root独占且当前无网关。T617保持既有API，目标入场代次与宠物代次在各次发送前重验。root同步审查T615返程提交驱动，真实357尚未取得，不执行。

T618 在独立 t618/codex/t618-pet-leaf-collection 基于8ce3899，只新增宠物普通战斗/自然357拾取/召回的driver、unit、任务单，消费未来根审T616输入；无实服权。T615 root已修复原驱动把NPC实体代次与地图代次混同的测试假设（历史实际14/4），真实返程仍待采集。

## 本批集成（实服准备前）
T617原09d178a→25e76a3，正常主人/出战宠选择已接、40UI场景过；仅宠物实际仍待。T619596dc22接B6/B8宠经验/升级与成长后召回；T620独立原源/109字节变异审查完成。首次默认5046项失败25/338（旧schema比较遗漏），e94cf81修原snapshot/旧比较器，168针对性+7成长专项过；正在冻结94e9248跑完整默认。T616原2ab7f3a→538ee8d、3ddab20→94e9248已审查集成，18专项通过，driver待root真实执行；树已停工。T618原5d063f5/e0a0ecb已交付但尚未集成，23离线专项，未来根审T616输入才可执行；树停工。旧失败证据不改，游戏资产仍是offline222历史最后确认值。

T621只读复核T618固定e0a0ecb；只独占docs/tasks/T621-pet-leaf-review.md，无实服/API/浏览器/配置/进程权。root唯一T616 lease保持active，网关尚offline222。

T621已发现T618旧terminal与fresh网关混同的离线门禁矛盾，已交T618在原树只修三文件并补真实形状测试；保留旧关闭证据，独立fresh状态同epoch/retry0/lastcloseNone，lease绑定fresh。未执行T618，无游戏副作用。
