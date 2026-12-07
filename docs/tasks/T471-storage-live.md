# T471 正常仓库实服验收驱动

离线实现，基线728016e；本任务未连接游戏、API或SQL，未启动网关或改动资源缓存。仅维护驱动、对应单测和本文档。root集成并冻结实际源码后独占执行。

驱动使用真实Chrome正常index、登录与slot2选择、普通地图canvas点击、仓库面板和确认按钮。复用T451的first/base/helper/selection、T429点击命中检查和原导航计划，只有地图门禁改为057。移动最多16次，每次实际72发送和75权威反馈；近距使用生产reported_near证明整段位于16格范围。原75为移动起点反馈，不伪造arrival或要求不存在的抵达包；另等正常页面路径播放结束。

登录后逐字段核1707120702/slot2/lv6、057/(92,112)、GP9000、12背包、6口袋宠、无装备/出战；完整当前public写报告，历史记录仅作前置对照，MP自然增长允许。NPC84的kind5索引从当前实体动态取得，配置坐标(72,82)与能力必须吻合。

完整目录unowned才查询唯一state0/1000报价，正常预览取消零POST，再唯一购买；F803和BE精确扣1000双证confirmed后显式重新打开获取新20容量。已owned完全跳过购买/扩容。已有仓库物品逐槽只读详情，累计最多60槽，全部完整前像后只允许bag3普通5904×1、目的不存在同ID。存入和取回分别预览取消零POST，唯一F7，85/F8双证确认；取回源使用实际存入target_slot，背包终槽同样取实际服务器结果，不假设回槽3。全量其他仓库资产、GP及选中角色非目标资产保持；自然MP和移动不作资产差异。

成功存取后本地close零游戏包、显式open只读核目录、再close、真正页面reload零POST并核原收据、正常logout。任意未知、拒绝、资格/等级差异、状态恢复或预算耗尽终止后续业务；不自动换角、重试购买/存取或加发查询。失败仅用既有所有权校核helper正常关闭自己连接，不能确认所属连接则报告root_action_required，不停止进程。

总预算：login/select/logout各1，move<=16，open<=3，quote<=1，detail<=60且每槽一次，purchase/deposit/withdraw各<=1，本地storage close<=2；全局420秒、5000次观察/请求检查，结果等待沿用25秒。每一步脱敏public、仓库全像、原SSE收据、操作意图、原始槽位和包计数写新var目录，拒绝覆盖、symlink及路径逃逸。源码Git SHA、全部源hash、tracked树、loaded gateway树与HTTP实际响应hash冻结；PID/cwd/lease是root明确声明，不冒充进程探测证明。凭据、票据、token、认证原文均不写报告。

## root执行方式

先提交/集成本任务和最终生产代码，在root当前实际checkout正常启动独占网关。以下参数必须由root按该进程真实状态填写，不可照抄旧offline100；`--print-source-digest`只读离线。

```sh
python3 -B tools/check_storage_live.py --print-source-digest
python3 -B tools/check_storage_live.py --execute --exclusive-root-lease \
  --source-commit FULL_CURRENT_SHA --source-digest PRINTED_DIGEST \
  --loaded-gateway-commit FULL_LOADED_SHA \
  --gateway-owner-pid ACTUAL_PID --gateway-owner-cwd /Users/jun/Repos/lrmm-web \
  --expected-offline-epoch ACTUAL_OFFLINE_EPOCH \
  --expected-close-epoch ACTUAL_PREVIOUS_CLOSE --expected-zone-connections ACTUAL_CLOSED_ZONE_COUNT \
  --output var/t471-storage-01
```

新进程使用`--fresh-start --expected-zone-connections 0`并省略`--expected-close-epoch`；offline epoch仍必须填写实际值。不接受重复/缩写选项。失败目录保留，不重新运行来掩盖未知经济结果。

## 验证与边界

离线检查：`python3 -B -m unittest discover -s tests/unit -p 'test_storage_live_driver.py' -v`。覆盖预算、未知停止/仅关闭、同ID与非普通源拒绝、未开通唯一1000报价、真实返回槽、完整其他资产、双域/原session/唯一F7约束、动态NPC及路径保护、request allowlist、输出路径和CLI离线性。首轮13项中12通过，路径测试fixture使用macOS的`/var`符号链接导致生产防护正确拒绝；fixture改为resolve真实临时根后，追加购买双证与确认后资产保持共15项通过。最后追加execute未知结果只正常清理一次的检查，共16项通过。未更改生产路径防护。

未验：实际服务器资格/最低等级、购买、移动、存取、浏览器呈现；没有本任务实服结果。本轮驱动优先单次正常可玩闭环，不含独立再次选同角、SQL保存、断线恢复或崩溃验证，页面刷新不能替代这些结果。root可基于报告的真实返回槽和GP另作只读重登/SQL核验，不能重复存取充当保存验证。

## 里程碑清理

交付后停止写入。root于仓库可玩里程碑验收后核agent已停、补丁等价/实际集成记录、无未提交或独有未保存成果，先归档必要var证据再清理worktree与临时任务分支。本文任务离线测试不产生独有var实服材料；保留主集成分支、main、用户及活跃/未集成任务，不改历史或推送。


## root真实01（部分通过，完整run失败）

sourceeceff69577b2dccfc9da42f680ee83bb715df01e、loaded79dc9c8/PID44012；2026-12-07T15:33:01.789960–15:33:25.351378Z。选专用1707120702/epoch101，四次正常地图移动，四条真实75；最后已确认路径cell[76,94]→target[75,92]，非虚构arrival，整段near16。world.player.cell仍为入图原值[92,112]，不能拿它当最终位置；下次重登核持久位置。

实际NPC84仓库原已开通，物品/宠物容量各40，空物品/宠物目录，stored_gold4200000000。未查询开仓报价/未购买/未扣GP。普通5904背包3×1→仓库0×1，request92821260-e804-49b4-81e8-6d1cdb7ffedc；再仓库0×1→背包3×1，request937fd091-952a-417a-b24e-bdbc88305393。各一次F7、独立F8/85双证、唯一原SSE confirmed；取消均零POST，完整双域记录守恒，非目标所选资产/GP9000不变。两笔均已执行且禁止重发。

关闭→明确重开目录仍为空40格、stored_gold不变，再次本地关闭均零游戏包。最终总F7×4/F8×4/85×2，分别两open+两item。页面硬reload后等待ready超时，整体报告保持failed/failed_stage=refresh。源码显示当前页面仅BFCache返回或手动同步会attach，普通硬reload没有启动attach；旧T451仅测试同步按钮，不能冒充硬刷新通过。接下来实现仅GET/SSE恢复，不重新发登录或经济操作，并独立重登验证，不重跑本轮存取。

失败清理正常关闭epoch101的login/manager/zone，独立fresh GET确认offline102；lease released，自有网关仍运行。root逐字核238源、98loaded gateway、176tracked Git、76HTTP，并重建存/取两次完整前后记录。原report SHA14cdc98b439c76a7de4145050e544a585012318374a1682b593b06bf7b5d8e88及五图归档evidence/t471-storage-01；主核evidence/t471-root-verification.json。正常闭环有限证据有效，但未硬刷新/重登/SQL/未决恢复验收。第一次root核验误取顶层last_connection_close字段，未进行游戏操作或改变证据；改按实际transport.last_close完成核验。
