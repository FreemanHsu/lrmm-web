# T660 · 现有地图真实21核心采集

仅交付 root driver 与离线边界验证，未执行实服，不标合成或采集功能完成。来源基线643aadc，资产复用T649正常offline270、角色slot2/1707120702、Lv14、GP1717867、slot0资源208/Lv17/HP68和另外五宠；真实初次入图必须完整44十技巧数组，不能由历史缺失值填零。

正常浏览器canvas路径057101→003101→017101→059101→023，复用T639/T641导航、T605正向前两门和T612后两门；每段保留实际75及新66/67/68/43/44。原023层1矩形143..167/198..215、79..106/194..215仅供规划，使用当前collision、metadata和原导航挑可达点，不能当实时spawn。

新66刚进入023、实际cell==target时正常UI召唤口袋1到出战0，再向层1正常联合canvas移动；使用当前16级208/HP131满血，保留口袋0的17级208作为后续合成主宠。仅pet0攻击当前resource21；每次目标绑定epoch/key/entry_generation，复用T618两秒结算批（允许末伤害晚于死亡），必须自有正伤害和死亡，拒绝竞争或批内换代。最多30次攻击、300次移动（含停止）、总900秒；未得随机核心为partial。只拾取同次自有击杀新出现的21核心，普通掉落不拾取。取得后立即停止，不以sex0重新刷；异性配对单独报告。

核心仅发一次正常UI请求；实际完整新67、本人87、confirmed receipt共同确认。未知结果不重发，新入图不补旧ACK。一次生产resync校验全资产和新44，再正常关闭仅自己连接；自然留在023，不执行A0或NPC251。部分/失败报告保留原状态。

主人XP/baseXP/nextXP不在原66；恢复报告明确列出这些不可由入图核验的字段，不填造值或称主人经验保存已验。原口袋全120B与实际宠物成长投影持续核对；active67预算保留T616/T618已证转换差异。

入口 `python3 tests/browser/test_synthesis_core_live.py --help`、`--print-source-digest` 完全离线；`--preflight-only` 验证源码、离线输入和rootlease，不打开浏览器。真实执行额外要求 `--execute-synthesis-core-live --exclusive-root-lease --source-commit <HEAD> --loaded-gateway-commit <HEAD> --source-digest <digest> --gateway-pid <PID> --before-epoch <fresh epoch> --offline-state <file> --offline-state-sha256 <sha> --root-lease <file> --root-lease-sha256 <sha> --output var/t660-<fresh>`。可缩小 `--max-kills` / `--max-seconds`，不可扩大。lease字段沿T641，purpose含T660，baseline_report_sha256为T649 report SHA；必须独立现场fresh epoch/retry0/last_closeNone，不把历史offline直接当新网关。

root归档：report.json、全部截图、真实非认证transition-packets原包（各entry的66/67/68/43/44、战斗/B6/B8/BE/70、核心67/87；75/76另保留实际wire_update SSE，当前raw捕获名单不含这两项，不伪称原字节已归档）、网关日志与源/静态hash、独立offline/lease、必要选定SQL保存校验。driver不读配置、凭据、SQL、进程或共享cache，不产生原包。源和实际SSE/请求/全快照完整保存；raw重放和SQL验证保持false，等待root独立核对。

里程碑后root先验收集成、保留必要证据，再按CONTRACTS核对无活跃使用、无独有成果后清理任务树/分支；当前交付树在实服验收前保留。

离线验证：`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_synthesis_core_live_driver.py -v`，14项通过（1.082秒）。覆盖四门真实metadata路径、错epoch/目标换代、完整44、核心67/本人87/收据缺证、同sex核心保留、晚到伤害结算/竞争者/旧掉落拒绝、预算、不重发、关闭归属、完整资产与原66不暴露主人XP，以及help/digest不启动浏览器。未运行任何真实网络、SQL或Chrome。没有子树var产物需迁移。

root a628608→3d72649，14专项1.119s通过。主库T661合成未决兄弟面板锁已修，默认全部JS和离线Chrome5场景通过；本driver调用的正常导航/召唤/战斗/核心接口未变。实服依然待执行。

## Root actual01（失败，保留）
冻结b7ef724，271真实入图44=10×0，22新原包、365源与完整资产根核。driver要求generic protocol44事件而生产仅选择部分opcode发generic事件，入图后首移动前失败；未移动、战斗或改资产。正常offline272/closed271/retry0，三连接complete，gateway32096停、lease01 released。改用实际zone:receive:68计数+同epoch完整数组SSE，仍独核原包；fresh epoch改为当前快照/lease精确绑定。actual02另建输出，actual01不改判。

## Root actual02（部分路线成立，运行仍失败）
40fe82d冻结，057→003/11次真实75，完整资产未变，365源/281原包根核。下一画布点击被移动怪物选择截获后无POST而Timeout；截图选中泡泡龙与pickAt语义支持该原因。正常offline275/closed273/retry0，gateway32749停、lease02 released。续接绑定已根审的actual02报告及003最后75路径，不重复057路线。仅明确未派发的误选可有限再次点击，同epoch/latest/world/generation/armed和当前怪物检查；实际POST或未知结果绝不重发。增加非认证指针与源码帧诊断。T662只读复核结束，无实服操作或文件修改。

## Root actual03（跨地图/召唤通过，采集未开始）
冻结9e8a37e，46实际75，003→017→059→023新66/44；023/[222,65]slot1→active0真实召唤confirmed（8F/BC），其他资产未变。巡逻条件误把region_metadata原刷怪label1当实时collision metadata，而当前静态label0仅投影出口标记，故无点并failed。367源/685原包根核，normaloffline280/closed276/retry0/两zone complete，gateway33249停/lease03 released。使用原XMP已固定ordered_regions label1矩形、当前flags/非出口metadata和原生分段路径；新entry核对完整active67后续接，不重复召唤。

## Root actual04（出战重登成立，旧单actor位置helper失败）
75c4cfa冻结，281真实023/[222,65]，新active67与全部资产跨entry核验通过，budget原转换3→fresh0属于既证active入图投影。旧paid.saved_path断言latest仅1项导致首移动前失败；现在提取唯一主人motion给位置helper，保持原完整state及宠物核验。正常offline282/closed281/retry0，gateway33752停/lease04 released；失败报告及原包/根审归档。

## Root actual05（16组联合移动通过，有限选段卡弯道）
冻结ef5f7c5，实际16主人75/16宠物76匹配当前request/generation/target；所有资产未变，无战斗或拾取。主人实际75 [105,172]→[99,175]，宠物[106,172]→[99,174]。t.NAV A*前12候选从旧75起点native stalled，相邻候选又禁止暂离最终目标，误排除[98,176]。T662离线确认主人两路径2/9节点、正常跟随宠物目标[99,175]两路径2/9节点，均无门区。局部driver变体仅移除此几何距离限制，保持原生双路径和长度/门区/预算。正常offline284/closed283/retry0，gateway33907停/lease05 released，原failed证据保留。

## Root actual06（真实龙猫击杀与随机核心已取得样本，尚未拾取）
3554b2e冻结，285真实023，pet0击杀9级21/41HP，完整自有伤害/死亡/成长批并新70 kind1/resource21/variant1，id13/[105,184]；角色15级/HP59/GP2121483/XP19200，active16级208经验25469/HP131。root重放战斗资产账本、确认其他资产不变。接近核心的adjacent_goal虽目标邻格，navigation中间段却落在核心格，正常UI选择掉落物而不发move，driver停止（无81）。修正拒绝中间段落核心格/旧目标；保留双原生路径。正常offline286/closed285/retry0，gateway34780停/lease06 released。旧地面核心不跨epoch归属，不称拾取/存档通过；后续自然新样本继续。21专项2.216s通过。

## Root actual07（第二自然核心与被动BD，拾取仍待）
2871e23冻结，287真实023第二次21击杀/新核心id15，[102,188]；未81。15级角色GP2457830/XP21100，active208Lv16经验27369，HP128→130的真实BD在战斗结算后到达。旧peaceful保护未处理被动BD而failed；root按连续owner_pets revision/sequence和完整原字段转换重放，全资产一致。新增passive_assets只接受当前epoch、基线后连续实际BC/BD；不接受无事件修改、成长/源变更或金币漂移。正常offline288/closed287/retry0，gateway35011停/lease07 released；全部失败证据保留。

## Root actual08（有限闭环验收）
冻结03d9e70，289真实击杀21/新核心17/[92,187]，正常UI唯一81，新完整67口袋1(resource21/Lv9/sex1/variant1/HP39)及本人87共同confirmed。3组75/76接近成功；生产resync290完整资产保留、无旧拾取/召唤重放，两entry44均十0，正常offline291/closed290/retry1。主角色15级/HP59/GP2827812/free49/SP10，active208Lv16/HP131/XP29269，新66保存023/[92,188]。373源/310原包/3图根核见root-verification-08及tools/review_synthesis_core_acquisition.py；主人XP不在66、SQL未验证。root已查看真实拾取截图。T660树已停工/无独有成果、完整补丁等价及bundle验证后清理，证据synthesis-natural-core-cleanup.json。

新21为variant1，虽HP39仍不满足原版活宠合成。T663只读核对现有8115可复活该物种/等级；需真实A4+85后通过换图/重登取新67，再与口袋0/208组成C1。无实际A0、合成随机结果或完整合成验收。

收尾默认回归：测试输入234fabe，5411Python/201.151s及全部默认JS/缓存地图检查exit0，无资源跳过，evidence/t660-regression-01.json。实际08另根核107份网页静态文件与冻结Git/manifest一致。历史T613/T625工具全部等价集成，T665接受有限交付并退役原执行方案后归档清理，不改判其failed/partial；活跃T664保留。
