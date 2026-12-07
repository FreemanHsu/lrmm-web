# T508 普通8115合堆取回单证恢复

有限离线交付，**尚未执行实服**。仅新增本任务四文件，不改共享helper、production或历史证据。复用T482的85目的端切点/生命周期/自有连接清理，T503的当前数量资产与历史持久投影；以唯一可玩取回闭环交付，不重做区域研究或已通过的大回归。

## root调度前置条件

root唯一实际操作者。本次真实取回必须等待T507所选SQL观察结束，再由root安排；不能与SQL并发，子agent不得执行。SQL观察不改变gameepoch；此条件为调度约束，不猜测尚未完成的T507报告接口。现已由root停止其自有网关PID68705；wrapper和driver仅接收明确attestation，不查杀任何进程。root运行前核五端口空闲、无网关、独占lease及持久registry126/ready；若状态变化则停止复核，不能盲沿用本输入。

输入严格固定完整offline126/normalclose125/retry1；通用offline校验保留实际非负retry，当前preflight另核retry1，不错误清零。fresh登录要求retry0、恢复后仅+1。源码/Git/pins/offline SHA及1..60秒timeout冻结；实际入口才读取registry。import/help/digest/preflight不初始化Bridge、不读账号/cache/registry、不联网。wrapper仅创建自有四条loopback SSH forward，ExitOnForwardFailure拒绝冲突；只退出自己的ControlPath。

## 唯一动作及完整资产闭环

固定真实T503 source `085ebb1106efa647b8be34a8eaf2f0f660ad535f`、report SHA `44fbe72643578081d680f345c8f2c22fb876fb95d7cc75c0321b950e99da8a85`、rootproof SHA `e0aee5e07e65acd828077156def5f5c27e72565881dbb7b602525e7f3b9f6691`，复用已独审证据；同时冻结T499/T494真实依据。T503旧id `586a5d3b-a478-467c-8a91-4ef4c0908103`仍unconfirmed，不能重发/补偿/伪造继承receipt。

新完整66/六67/68核专用slot2/1707120702、057/[75,91]、GP9000、12背包/无装备/六口袋宠无active、bag2普通8115×8。首次明确08及store0详情核库0普通8115×2、60/60容量、空库宠、stored_gold4200000000及完整其他资产。NPC84使用当前cap[5904,8115]与8115 stack limit999及near16证据，不调用旧strict5904 cap。

仅一次全新UUID取回store0 quantity2；首await前占用attempt。production85已真实合入既有bag2×10且F8源clear尚未归约时，必须同时核完整目标inventory（原bag2×8，现×10）、库0原×2及全部非目标字段不变，再保存cut并abort自有zone+raise，阻止同buffer后续F8 dispatch。不能用总量相等代替准确槽位/record检查，也不能切在新空槽。

只允许一次production同角色自动fresh66/六67/68，第二次明确08必须空库/空详情；bag2×10、12背包、其他字段完整一致。跨entry使用已验historical持久投影；同entry冻结真实完整public/raw67，不伪造宠物记录。type1口袋8326 duration10800严格不减，无主角时效宽限；仅本人自然MP容许已验范围。

旧withdraw receipt完整保留unconfirmed/prior_session/sourcefalse/desttrue及原epoch/session/generation/target，不用新快照补ACK。3.2秒晚timer后再核无重发；正常close/offline必须完整。预算open2/detail1（首次store0）/withdraw1、69×2；零move/quote/purchase/deposit/其它消费。缺切点、源先来、拒绝、未知、身份丢失或再次恢复均停止，无重试，不自动deposit/compensate。最终两件取回并合堆到bag2×10。

## 离线验证与root执行入口

35项专项通过：实际production归约+Connection发送guard、85合堆切点阻断buffered F8、完整12槽68当前重读、源先来/wrongdelta/旧epoch/拒绝、once/取消drain/缺切点、严格其他资产与raw67冻结、旧receipt/晚timer不补ACK不重发、完整恢复/close前像、source/HEAD/offline冻结、完整preflight惰性和wrapper未授权不启动SSH。未运行庞大回归，不代表实服成功。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_storage_stack_withdraw_recovery_driver.py
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_storage_stack_withdraw_recovery.sh --help
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_storage_stack_withdraw_recovery.sh --print-source-digest
```

root集成后取得当前HEAD/source digest及真实完整offline文件SHA；以下占位符必须替换。T507观察结束且完成上述独占核查后，先用`--preflight-only`离线核验，再移除此旗标运行唯一真实动作：

```sh
LRMM_PYTHON=.venv/bin/python sh scripts/check_storage_stack_withdraw_recovery.sh \
  --exclusive-root-lease --allow-one-real-withdraw --gateway-stopped \
  --stopped-gateway-pid 68705 --source-commit FULL_COMMIT --source-digest SOURCE_DIGEST \
  --offline-state var/t508-offline-before.json --offline-state-sha256 OFFLINE_SHA \
  --expected-offline-epoch 126 --expected-close-epoch 125 \
  --output var/t508-stack-withdraw-01 --timeout 45
```

输出必须为不存在的var/t508-*；保留report.json/cut.json/events.ndjson及失败stage/异常类别和正常清理结果。只证明真实目的单证后恢复与当前资产，不声称旧ACK确认、SQL耐久、服务端原子性、崩溃恢复、浏览器或Windows对照。

## 里程碑清理

离线可复现成果全部在四个跟踪文件，无仅留本子worktree var的必要产物。提交后停止写入留树。root验收实际结果、集成并核补丁等价/实际集成记录、确认子任务停止且无未提交或独有未保存成果后，先归档必要证据/可复现材料，再在本里程碑清理满足条件的任务worktree和临时本地分支；不等项目结束。保留活跃、待验收/未集成果、用户分支、当前主集成及main。里程碑报告简述清理结果/保留原因，不重写历史、不改变main推进或外推方式；子agent不执行删除。
