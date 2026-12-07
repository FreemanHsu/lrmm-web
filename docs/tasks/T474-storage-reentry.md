# T474 仓库只读重登与硬刷新驱动

仅新增驱动、离线测试和本文档。未连接 API、游戏或 SQL，未访问凭据、进程或缓存；root 为唯一实服执行者。原 T471 的 5904 存入/取回各一次已 confirmed，绝对不重做。

固定原报告 SHA `14cdc98b439c76a7de4145050e544a585012318374a1682b593b06bf7b5d8e88` 和主核验报告摘要。桥接只接受 `failed/refresh`、真实服务/非合成、源稳定、正常 close101/offline102、最终背包3普通5904×1/GP9000和空40/40仓库/存金4200000000；不把原整体失败变成通过。

普通 Chrome 登录与 slot2 1707120702 选择一次，完整当前66/68、六宠67、技能等与 T471 最终 durable projection 一致。允许自然MP、新epoch/entity及实际持久位置，完整实际公共记录和新位置留报告；不固定旧92,112，不伪造arrival。保护 slot0/1完整角色列表；原NPC84动态kind5索引和实际完整路径near16必须成立，否则退出，零移动补救。

正常仓库UI显式open一次，只接受原空40/40和stored_gold4200000000；手动close零游戏包。真正 `page.reload()` 后只等待生产启动GET/SSE自动附回同epoch/同一个Zone连接，零POST/零新游戏业务，角色、背包、仓库及收据与API一致。驱动不调用attach/refresh/resume，不写sessionStorage，不造SSE/状态。关闭目录刷新后继续保持关闭；再一次明确open显示空目录、close并正常logout。不存在收据是允许的真实重登状态；若保留历史，只允许与T471一致且prior_session=true，不倒填为新确认。刷新前后收据逐字段不变；历史收据UI必须显示“上次操作记录：”前缀。启动等待最终selfEvasionUI实例，防止部分UI初始化即登录。

POST白名单严格为login/select/open≤2/local close≤2/logout。禁止purchase/item/quote/detail/move/fault/技能及其他资产；取消选角也不发送。全部请求有阶段、当前意图与唯一ID检查；原游戏F7总量只可对应两次open，完整入图仅一套66/68与六宠。任何拒绝、未知、源差异、资产差异立即停止后续业务，独立35秒/8观察预算仅正常logout自己连接，无法证明所有权则报root_action_required，不重试登录/读取/经济、不结束进程。

## root执行

root先集成T473启动恢复、T474及最终接线，提交并冻结源码。沿T471现有自有PID44012/loaded79dc9c8；当前离线102/close101/原Zone1。以下FULL值必须按root实际进程/checkout填，不能作为另起进程授权。此驱动固定此次离线边界，失败目录保留，不以自动改epoch再次运行掩盖失败。

```sh
python3 -B tools/check_storage_reentry.py --print-source-digest
python3 -B tools/check_storage_reentry.py --execute --exclusive-root-lease \
  --source-commit FULL_CURRENT_SHA --source-digest PRINTED_DIGEST \
  --loaded-gateway-commit 79dc9c84aaf1a7da4b9ae85c2bffd6b1d8dd97b6 \
  --gateway-owner-pid 44012 --gateway-owner-cwd /Users/jun/Repos/lrmm-web \
  --expected-offline-epoch 102 --expected-close-epoch 101 --expected-zone-connections 1 \
  --output var/t474-storage-reentry-01
```

源码Git+全部源hash+实际HTTP体逐字冻结；PID/cwd是root显式声明，不冒充进程探测。只允许新var/t474目录，拒绝覆盖、符号链接和逃逸。报告保留实际公共资产、收据、角色列表、请求/包计数、同连接刷新、截图及正常关闭证据；秘密仅既有helper的内存token流程，不进入输出。

## 验证与边界

定向离线命令：`python3 -B -m unittest discover -s tests/unit -p 'test_storage_reentry_driver.py' -v`。首轮12项全部通过；追加正常UI/API差异及cleanup替换epoch拒绝两项后共14项全部通过。覆盖固定失败报告桥接、完整资产/自然MP差异、历史收据隔离、原near16与新66/68六宠、禁止经济预算、真实route guard、输出与源冻结、成功报告缺项及失败有界清理。

此任务只交付驱动，没有实服结果。即使root正常重登/硬刷新通过，也不代表SQL持久化、服务器崩溃或经济未决断线恢复完成。已有可靠T471证据复用，后续以完整玩家可操作入口、服务器权威结果和异常闭环交付，不重启已完成核验。

## 里程碑清理

交付commit后停止写入；root在仓库可玩里程碑验收时统一核停用、实际集成/补丁等价、无未提交或独有成果，先归档必要var与可复现材料，再清理符合条件的任务worktree和临时本地分支。保留活跃/待验收/未集成、用户分支、主集成分支和main；不改历史或推送。本任务离线开发无独有实服var产物。


## T47401 后续有限修正

root 实际01 source a55bb5a 在 select 后因 NPC84 尚未出现在当前实体表而失败；新66位置[75,92]、GP9000及完整所选资产已一致，观察到3个6A。零F7/移动/经济，正常close103/offline104，root独立确认lease released。原报告固定 SHA `8c682ec882b5ade83b520a8f5151babcd3def081e0e4810e8842e0847356e3a4`，归档 `docs/evidence/t474-reentry-01/report.json`；主核 `docs/evidence/t474-root-verification-01.json` SHA `c0e67b922ef1c1a70f34ad15f74beb7c80c1be77aa01bff6abe6afa10109c06e`。不把该次失败冒充仓库或刷新通过。

新增 NPC 等待仅沿既有25秒结果等待、全局180秒/3000次观察上限。每次观察保存epoch/event_id、实体/kind5数、NPC84候选与包计数；零候选可以等待，多个候选或错误id/key/cell/status/near16立即拒绝，完整资产与连接检查每次照常执行。等待不触发move/open，也不靠忽略矛盾等待下一帧。

只有显式 `--after-t474-01` 才允许offline104/close103/zone1；同时逐字校验上述两份固定归档、原报告的零业务包/仅login-select-logout/完整关闭、原资产与root确认。依赖加入源码hash及Git冻结核验，未提供该选项仍只允许原102/101；不会泛化到106或自动再次登录。新的root调用：

```sh
python3 -B tools/check_storage_reentry.py --print-source-digest --after-t474-01
python3 -B tools/check_storage_reentry.py --execute --exclusive-root-lease --after-t474-01 \
  --source-commit FULL_CURRENT_SHA --source-digest PRINTED_DIGEST \
  --loaded-gateway-commit 79dc9c84aaf1a7da4b9ae85c2bffd6b1d8dd97b6 \
  --gateway-owner-pid 44012 --gateway-owner-cwd /Users/jun/Repos/lrmm-web \
  --expected-offline-epoch 104 --expected-close-epoch 103 --expected-zone-connections 1 \
  --output var/t474-reentry-02
```

本补丁仅离线实现；新增延迟NPC、重复/错误候选立即失败、缺席超时、固定失败依赖与限定后续边界测试，新增5项后共19项全部通过（0.180秒）；另只读主库实际归档执行pinned_attempt，两个固定SHA及完整依赖校验通过。不访问API或重复任何经济操作，提交后停写。

## root 实际02与驱动面板修正

1d86a83→5a84e0e；02在真实epoch105明确看到实体0→4及NPC84，首次过早ready前置已解释。硬reload正常启动GET/SSE接回，同epoch/transport零POST，目录/资产/UI一致，4图归档。最后无条件点击仓库面板toggle将原已展开的面板收起，第二次localclose按钮不可见，整报告failed/close保留；cleanup完整close105/offline106。root改为仅hidden时展开，19项离线通过，未为此重复重登和读取。有限硬刷新/资产重登验收依实际已完成步骤及独立T478审查，不将failed报告改写observed；SQL和经济中断恢复仍未验收。
