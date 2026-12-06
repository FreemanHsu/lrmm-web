# 当前持续任务
完整复现1707原客户端在现有测试服上的功能，交付可长期使用的猎人MM网页新客户端。整体未完成，不报百分比。PROGRESS/FEATURES/CONTRACTS统一入口，历史证据原路径/哈希保留。

## 当前代码与验收
- 仓库/分支：/Users/jun/Repos/lrmm-web，codex/1707-complete-client；无remote/适用AGENTS。旧Documents仅研究，配置与缓存可用、不入Git。
- HEAD bc762f7：T142真实证据/T143静态调查已归档；ade9a2c：冻结T142工具；551e7ee：T135–141主人宠物状态/动作集成与离线证据；54ca64e：OwnerPetSession适配已主审提交；fcf3a9e为CorePickup生命周期基线。ff50fc4：稀疏pet实际槽渲染修复+未接线OwnerMovePlan；712Python+全部JS通过，t131-t132-offline.json。abd24c5：真实恢复只读页面工具；4039a98：自动恢复transfer历史前后端；34a07f9：pet BD纯模型；3324f24：旧T118/T120/T121实证；78c1e40：纯pet lifecycle。当前backend已协调重启加载551e7ee。
- 最近默认685Python+全部JS，地图未跳过；t124-final-offline.json。随后T128新增8纯helper测试、原8partial探针测试root通过。T124 UI36groups、T126离线真实Chrome13截图/17坏历史/API0通过。
- T099用户唯一明确授权806×1/100GP购买已真实执行并SQL保存，T115复核；T113正常split/merge+SQL、T117复核；T118 source85-only恢复/T120 split保存/T121独立merge/T120 merged、T123复核通过。T118旧实验后续重登曾characters重试一次，原因未知。
- 新T128 abd24c5实服再次单83 source85-only拆1；自动恢复world.inventory_previous旧unconfirmed，Chrome实际GET初始/刷新/重载显示旧未确认+985/1，0POST/WS/error，清理完整。Probe发经济操作，浏览器只读，非SSE增量验收；本次无额外认证重试。新split32 SQL→独立T121新merge单83双85/cache/409/refresh/正常重登→merged31 SQL全部通过。证据t128-history-live、t128-merge-live、t128-split/merged-save；T130独立复核通过。
- T119/T122/T125纯pet视图/容器/BD：root79pet tests、四源SHA/13BD锚通过。T129研究root四SHA/13动作移动锚/服务器72跳表通过：空active槽编码压缩但队形按真实槽，现UI index映射和同epoch旧动作有缺陷，必须接线时修。尚未开放召唤/收回。

## 运行、角色与资产
- 当前无活动游戏/SQL会话；T142 root操作权已完成并释放，最后正常logout与实际offline确认。账号由现有本机配置使用不输出，目标arlen1707，目的为新代码被动宠物快照/刷新/正常重登；实际以最后正常logout及offline epoch4确认释放。T128序列已结束释放。自有HTTP PID13557、parent13550 scripts/start.sh、工具7333（仅线索），127.0.0.1:18800；cwd已核，加载551e7ee。旧8446在复核offline后由root停止，父启动脚本清理其自有隧道。
- 新HTTP经T142两正常会话后offline epoch4、readyfalse/connectedfalse；lsof确认13557监听loopback18800/cwd本仓库、父13550。旧epoch4为前进程最后状态。Probe自己的epoch5是另一计数器。任何操作前重新核实际进程/state，不能照抄历史工具号/epoch。
- T142新代码再次实际核验角色arlen1707，111/(176,116)，gold4172224835，8宠（原6+自然419口袋1:3/1:4）。31物品=20袋+11装备；3704槽18×986，79空；806槽17×1/serial7716259040861298689，未使用/出售。6162槽5×1、107槽6×3、170槽10×1，原重要宠物/装备未操作。
- 最新t128-merged-save SQL全部31原item稳定字段/serial、8pet查询字段/serial/位置与T113基线一致；仅原duration允许自然变化，选定3704/806 duration0。console已退出。不是全数据库列或完整120字节pet不变的声明。

## 活跃任务与归属
- root负责所有公共接口/主接线/矩阵/集成/归档/真实操作。已完成agent不再写源，不能擅自实服。
- T130–T134已完成主审和提交；T137 dispatcher与T138旧fixture适配已交付，root审阅后纳入当前离线回归。全部仅离线宠物控制，未实服。
- root T135接线已实现：owner dispatcher、core生命周期基线、版本化延迟运动、共同72移动/停止、写锁pet代际、动态前端动作清理与攻击await守卫。T136传输已主审修正本地pending取消并纳入；root补明确actors API。T139独审发现3缺陷均已修复并复验；T140真实Chrome离线10场景通过，生产已提交551e7ee。
- 修复后默认检查794 Python+全部JS通过，地图与轨迹未跳过，raw var/t135-reviewed-default-tests.log；源指纹docs/evidence/t135-owner-pet-offline.json。首次接线756 tests有47error/1failure，主要旧fake client缺zone/直接填pets缺生命周期及旧91不支持假设；已按真实入口和新已确认语义修fixture，保留失败var/t135-integration-tests.log。第一次模块调用缺PYTHONPATH亦已纠正，非产品测试通过。
- T139/T140/T141已交付主审：三缺陷/状态投影修复、离线Chrome及回归归档完成。T140最终04的8截图/报告与3次先前报告保留docs/evidence/t140-owner-pet-browser。当前T143角色创建静态调查已完成并root35源窗复验通过；03模板/05创建及27/28字节差异、潜在空槽关联资产清理均已记录，未创建角色；T142脚本13helper通过、ade9a2c实服PASS并归档；T144已限定PASS；T145召唤纯意图、T146模板parser、T147原类型/外观研究均已交付，待root复验提交；无任何管理/创建实服。root T148改client.py抽共享私有Manager认证+creation_templates，只允许03只读、不05/06/zone，7新+19旧client测试通过，详任务单。

## 授权与边界
- 用户本次唯一806/100游戏GP授权已用完，不能再买第二件；T101第二笔partial未执行。普通3704拆合无消耗，可按持续授权调度；未知结果仅同步，不重发/自动补偿。
- 受保护旧稀有宠物、重要装备、未知价值物品不得消费/转移等；管理验证优先自然新419但具体行为仍须证明可逆，不擅自删除/合成/改DB。
- T102曾误读旧system.dat暴露账号/密码于子任务工具输出，已披露，未入成果；严禁重读/复述。原版静态研究仅固定EXE/ASM/SCT白名单，凭据只由受审工具使用、不输出。
- 历史提示仅同一自动恢复链内最近未确认transfer；手动退出/新登录清除，非永久账本。其它move/use/core/购买各自历史UI仍按矩阵保留。

## 下一步
1. T142实际Chrome被动回归通过：epoch1刷新复用/正常logout2/正常relogin3/logout4，8宠/31items/gold及实际槽对应一致，仅TX64/69。source指纹+3裁剪截图归档docs/evidence/t142-owner-pet-live；T144独审已通过，提交证据。没有实际动态53/8E/8F/6E/稀疏移动或SQL验收。整体goal保持active。
2. 在当前被动生命周期/动作接线验证后，实现明确召唤收回意图和正常UI；按T103条件使用已证明可逆的自然取得普通测试宠，单操作权安排真实验证及serial/存档核对。不得操作旧重要宠物。
3. 原客户端全功能入口/全地图/成长/其它技能/装备经济/任务活动/多账号社交/Windows关键对照/长时多浏览器仍未完成；逐依赖推进，不把小里程碑当整体完成。

## 下一批实现边界
T145仅召唤单意图纯模块，要求8F真实迁移与同代完整BC双证，90相关拒绝、partial只同步不重发；尚未接API/UI。现有出战1318/2035/2034为旧重要宠，不能召回腾位置；普通新419仍保护原状。当前账号公开列表仅slot0，slot1/2的关联资产/实际创建模板尚未核实。创建代码需先只读取模板和准备可审单次流程/存档核对，不能根据05结果0直接判成功或自动重发。


## 当前集成批 T145–T151
T145纯召唤意图/T146创建解析器/T147本地类型外观已root审查；T148共享Manager认证与只读模板查询已修复T149发现的关闭阻塞，77相关离线测试通过，独立复核一致。全部尚未提交；运行backend仍551e7ee，未读取实际03。T150只写tools/probe_character_templates.py、tests/unit/test_character_template_probe.py及自己的任务单，准备固定endpoint/指纹/关闭校验的只读工具；无实服权。T151新短期agent只写character-name-validation研究、research_character_names工具及自己的任务单，白名单静态名称校验调查；无实服权。root独占client.py与公共记录；同账号无活动操作权，下一次只读03需root核进程与offline后独占执行。用户806/100GP许可已在T099消费，明确不重复购买。

Root默认回归sh scripts/test.sh：885 Python+全部配置JS通过，资源/地图/轨迹无跳过；var/t148-t150-default-tests.log及docs/evidence/t145-t150-offline.json源指纹已记录。T150已交付20离线helper通过，T152仅审查工具+任务单，无实服权；root等待独审后单次执行03。


## T150本次只读操作权（root持有）
代码冻结d253c91，digest0459d23d90a02a8f80d0787252ca97121b2d979ebd1795d8b365e36da6f6754a。T152独审PASS，root单次执行只读Manager03：账号仅现有本地配置、不打印；角色不选择、不创建、不入Zone。自有HTTP13557/父13550/cwd本仓库/loopback18800已复核（HTTP生产仍551e7ee，探针直接导入d253c91）。探针先实际GET验证offline/readyfalse/connectedfalse，随后只认证+02+03，结束标准全部自有连接close返回且gateway前后offline同epoch、source稳定。无SQL或资产写操作；其它agent仅离线，无游戏权。


T150只读操作权已释放：实际运行01 FAIL，Manager认证1/02成功，单03后收到09/5B被严格拒绝。未取得03模板；无05/06/Zone。两自有连接close返回、_close_wait_incomplete=false，HTTP前后offline epoch4完全一致；源d253c91稳定。失败报告完整归档docs/evidence/t150-character-templates-live-01，T152独立核对。T153（原T150短期agent新有限任务）仅固定Manager镜像成员静态调查09，写manager-notices研究/工具/任务单，无实服权；root等待证据修复有界异步通知接收，不盲目忽略未知消息。

T153 root补严格Manager09摘要接收、保留03独立结果与64通知/30秒边界；890 Python+全部默认JS通过、资源地图无跳过，docs/evidence/t153-offline.json。root固定Manager源20窗口复验通过；等待T152最终复审后冻结再做单次只读查询，不自动重试。
