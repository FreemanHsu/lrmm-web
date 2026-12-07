# T569 — 有限真实任务1领取、缺珠拒绝与恢复驱动

基线1fcdfa0，独占树 `/Users/jun/.codex/worktrees/t569/lrmm-web`，仅新增本记录、`tests/browser/test_quest_action_live.py`、`tests/unit/test_quest_action_live_driver.py`。本交付仅离线编写与纯测试，未连接服务、Chrome、API、SQL、共享捕获/registry/config或进程。实际运行权仍由root独占。

## 一次有界正常玩家流程

固定最新T560实际02报告、root核验与offline165的SHA，直接复用完整公共资产及原T560有限导航/生命周期片段，不导入历史driver链。源护照包含当前网关/网页/任务三个交付文件；root提供当前提交、实际加载同提交网关PID与独占lease，preflight仅读取本地证据与参数，不探测进程。

fresh gateway要求offline165/retry0/无旧close，与历史offline165/retry1/close163严格区分。正常登录并选择slot2 1707120702/type0，新66必须057[177,87]；从当前唯一kind5/resource210取得索引，绝不固定5:20。至少一次、最多12次安全native移动，生产Navigation/Simulation只用于计划和节奏，实际75/SSE才确认移动，最后必须生产reported_near成立。所有路径禁踏metadata>=100的gate、避开可见怪物，保持057。

正常NPC面板打开1→2→3→4→5；当前revision的6先预览取消（零POST），再预览确认一次。只接受同意图42任务1=1与原完整A7双证confirmed。关闭并重新打开1，当前菜单12预览确认一次，缺全部三珠原精确A7、无42、完整资产保持才rejected。所有请求UUID由生产UI生成，重复ID、非预定菜单或额外POST立即阻断。

同会话hardrefresh零POST，完整任务表/收据/entry保持，正常任务面板显示进行中；一次生产 `/api/resync` 只关闭自有连接，新43继续任务1=1，旧拒绝收据逐字段不变且prior_session=true，旧移动/任务不重发，最后正常logout。预期epoch166→167→168；任何其它自动retry或换图失败退出。保留非认证请求、SSE元数据及任务/NPC权威内容、完整资产快照和截图；原非认证包由root单独归档。

## 保护与边界

总正常流程600秒。login/select/resync/logout各≤1，accept1+submit1，open2/read4/local close2，move≤12；恢复之后只允许logout。任何未知结果、部署菜单差异、缺证或完整gold/inventory/pets/skills/role变化都保留failed并仅关闭有证据属于自己的连接，不重发6/12、不补偿。只允许目标quests从空表到1=1，角色cell/entity_id随移动/重入改变，其余完整记录（包括宠物原始记录、时效、HP/MP）无例外。已消费logout绝不再发；清理不能证明ownership时留root_action_required。

这不是完整任务循环验收：没有三珠随机掉落、真实齐珠提交/完成状态2、奖励变动或新SQL保存证明。新43是当前任务状态，不能补旧请求ACK。既有来源和资产证据复用，不重复原包codec研究。

## root命令与lease

`python3 -B tests/browser/test_quest_action_live.py --print-source-digest` 纯离线输出当前护照摘要。随后使用以下同一套参数，先追加 `--preflight-only`，实际执行再换成 `--execute-quest-live --output var/t569-quest-live-01`：

```sh
python3 -B tests/browser/test_quest_action_live.py \
  --source-commit "$T569_COMMIT" --loaded-gateway-commit "$T569_COMMIT" \
  --source-digest "$T569_DIGEST" --gateway-pid "$T569_GATEWAY_PID" \
  --before-epoch 165 --exclusive-root-lease \
  --offline-state docs/evidence/t560-02-offline-final-state.json \
  --offline-state-sha256 9fea30bceca5b7c922274daa0415dd0af3dbe383691b75dab69276ec75ab6e0d \
  --root-lease "$T569_LEASE" --root-lease-sha256 "$T569_LEASE_SHA" \
  --preflight-only
```

lease必需字段：owner=root/status=active/character=1707120702/slot=2/source_commit与loaded_gateway_commit为当前提交/gateway_pid为所给PID/before_offline_epoch=165/offline_state_sha256为上述固定值/account_ref=`configured test account (not emitted)`；purpose含T569，expected_end为非空字符串。输出必须是新建var子目录，拒绝覆盖旧证据。复核发生变化或实际失败后，不直接重跑本驱动；root先保存失败与实际当前状态，再明确更新下一次独立范围。

## 离线验证与里程碑清理

纯测试覆盖具体有风险边界：完整资产漂移、独立42/A7/精确拒绝、当前menu/NPC绑定、单次有序预算、未知结果封锁、恢复旧收据不可回填、gate/怪物安全导航、预检无网络及自有清理。`python3 -B -W error -m unittest discover -s tests/unit -p test_quest_action_live_driver.py -v`：11项通过，0.471s，无skip。当前实际02 collision离线试算177,87→169,89共8步，两条native证明相同、无gate且reported_near成立；不是新实服移动。纯digest和diff检查通过。初次测试仅新fixture把skills列表误作dict，已修正，不涉及生产代码。

无必要独有var产物。提交后停工，root实际范围验收集成后按每里程碑要求核补丁等价/集成记录、无活跃使用或独有未保存成果，归档必要实服材料后清理本任务树及临时分支；保留主集成分支/main与未验收成果，不对外推送或改main推进方式。

## root实际01验收

实际冻结cda70de82f7360f0400f0656ddef38e1eccda800：fresh165→166，正常slot2新66确认057[177,87]，一次实际75移动至[169,89]，当前NPC210为5:20。正常菜单1..5、6预览取消零POST，唯一accept e427ef8e-923c-4375-a720-76f01d98d5aa由42/1/1+原A7确认；重开1→12，唯一submit e2abb611-d2e8-4763-8740-f8736302a99a由缺三珠A7拒绝、无新42。两UUID不可重发。刷新零POST；一次自有resync关闭attempt166，新167的43={1:1}，旧拒绝收据prior_session不补ACK。正常logout关闭attempt167→offline168/retry1。全其它角色/库存/六宠/技能保持，钱包4100，终点057[169,89]。

root复核207源、148跟踪源码与84静态文件、47原非认证包、两完整66与两个43/一个42、8原A7；实际跟踪数以evidence/t569-root-verification.json为准。目视领取/拒绝/恢复三图。driver62639 exit0，idle自有gateway35951在确认offline168后SIGTERM，wrapper65651 exit143，五端口释放。原报告及原包/八张存留PNG已归档evidence/t569-quest-live-01；终态t569-offline-final-state.json，review_quest_acceptance_live.py可离线复核。

证据缺口：原driver两次preview6复用文件名，首次取消前截图被第二次覆盖；原报告不改写，root证明明确保存缺失SHA与原因，不能宣称九图均可验证。取消零POST有独立state/request证据。后续代码已改为preview-6-cancel/confirm分别命名，不重做已领取操作。root审核脚本最初忽略公开player派生hp/max_hp，已按生产stats[10]/[12]完整映射后通过；没有削弱字段核对。

此次仅领取/缺珠拒绝/刷新/恢复子范围验收，随机三珠、齐珠成功提交、SQL保存与完整任务仍待。T564/T565/T568/T569代码与有限交付已验收集成，停工树可按里程碑核对后清理，不因此标完整功能完成。
