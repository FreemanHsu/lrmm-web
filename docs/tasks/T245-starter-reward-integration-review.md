# T245 — 首次奖励 Session 与 Standalone 接线独立复核

2026-12-07；状态：**独立检查已完成，待 root 验收**。

root 指定共同冻结基线 `a2f5466`、分支 `codex/1707-complete-client`。本任务不执行 Git；实际读取与运行的生产文件指纹列于下方。只新增本文及 `tests/unit/test_starter_reward_integration_review.py`，没有修改生产或公共文档。

## 结论与审查范围

在本次限定范围的静态检查和七项离线合成组合中，**未发现确定的生产缺陷**。这不是全客户端复审或形式化证明，也不表示真实奖励已领取或完整经济功能已验收。

已读 README、CURRENT、CONTRACTS、T241、T243，并按需核对 T221、T236、T238、T240；检查适用祖先及 gateway/tests/docs 目录的 AGENTS 路径，未发现适用文件。定向检查了 StarterRewardSession、Standalone API/dispatcher、GameClient/Connection、snapshot adapter/journal，以及移动、物品、技能、商店、召唤和复活的共同门禁。

已有27项 Session 与4项 dispatcher 通过为 root 提供的基线事实，本任务没有重跑它们凑数。新增检查使用实际 StandaloneBridge、GameClient.send_guarded 和 Connection.send；只以 MemoryWriter 替代网络 writer，执行真实 guard、zone framing、加密、chain 更新与 drain 控制。测试没有调用 connect/open/login，没有 TCP 或 HTTP socket。API 指实际 `StandaloneBridge.api_post` 分派，不冒称 HTTP 字节解析或浏览器端到端。

## 新增可复现证据

|检查|实际入口与关键断言|
|---|---|
|写前耐久与发布顺序|完整合成源入图及原菜单后，经专属 API 进入真实 Connection；MemoryWriter.write 重解密帧，在写入发生时直接读取临时 journal，确认 may_have_sent、墓碑、write_sequence 已落盘；Standalone dialog 镜像、DialogSession 和 npc_session 事件均已关闭。阻塞 drain 期间同ID查询返回 may_have_sent、零写盘；释放后只有一帧 choice2。|
|HTTP waiter 取消隔离|持有真实 Connection.lock，让专属 API 只完成 prepared；取消 API 调用 task，独立 owner task仍存活；同ID prepared 查询零落盘；释放锁后真实 guard/mark/write 仅执行一次。这里的“HTTP waiter”是 API 调用协程取消，不是浏览器断网模拟。|
|退出拦截排队发送|同样在真实 Connection.lock 排队，调用实际 `/api/logout`；先标 not_sent，再清 world/client、进入 offline。释放锁后旧发送被拒绝，frames 和 Connection.chain 都不变，旧收据仍可按原意图查询。fixture 无 runner，此项不测试真实 GameClient.close 三连接关闭。|
|真实 drain 异常恢复|write 已发生后令内存 drain 抛 OSError；API 收据仍 may_have_sent，源 sealed/send_failed；Standalone 进入 reconnecting 并只 abort 捕获的当前 transport 一次。其后42/57旧源尾包不追加 journal，原ID查询不重发。|
|完整后态与69顺序|真实 dispatcher 处理目的66、六个合成67、完整68/4A/46/43等；最终69进入真实 Connection 后阻塞 drain。ready仍false时，完整 destination_entry 已同步耐久为 visible_targets_match，starter_reward SSE使用当前epoch且收据一致；释放后才ready。没有把69/drain或普通ready当整体奖励ACK。|
|源存储故障不阻断生命周期|真实发送后，对 journal.store.write 注入一次 OSError，再由真实 dispatcher处理42/57；world任务与称号仍更新。B0正常清源并进入transitioning，实际logout正常offline；整个组合store.write仅调用一次，故障锁存、不重建重试。原ID仍返回storage_fault/may_have_sent/零新增源观察。|
|实际动作入口互斥|15个API子向量：move、attack、stop、pickup、core/pickup、inventory/move、inventory/use-hp、npc/open、npc/select、shop/open、pets/revive/open、pets/summon、skill/self-heal、inventory/transfer、shop/buy-one。使用足以到达门禁的精确外形，逐一断言“首次奖励结果待同步”异常，证明不是缺物品/技能/NPC等其他检查导致拒绝；frames与journal bytes均不变。|

最后一项没有伪造这些功能所需资产或把空前态当合法购买/施放；它只验证真实路由是否命中奖励门禁。普通 teleporter 静态追踪最终进入 npc_action 同一门禁，本任务未另构建057传送场景。反向预约与guard五坐标等既有27项覆盖没有逐项重复。

## 当前协议与恢复判断

- 普通 npc/select 仍依政策拒绝383 choice2；唯一奖励发送由专属 action 保留明确意图、prepare后创建独立owner任务，Connection锁内同步guard/mark后才进入framing/write。mark后的任何失败不被降为not_sent。
- 自然B0/B1/新66换代先封存源，再撤销旧snapshot/owner/quest并更新epoch。实际 dispatcher 在成功权威reducer后观察四类源证据；新入图后态比较由独立完整屏障驱动，缺43不能占用首次完整stage。
- source、delivery、destination/reentry、persistence分别保留；首次完整stage与永久profile墓碑不因UI同步或同ID查询被清除。动作锁释放不等于再次领取许可。
- T221早期方案曾提出独立 `/api/npc/starter-reward/reconcile`；当前T241/T243合同明确唯一奖励POST，UI“同步”走GET状态刷新，实际恢复依自然交接、owner超时恢复或正常退出重登。当前实现未提供旧方案中的reconcile路由，不能把GET刷新说成重新入图。此项按当前合同记录为设计演进/边界，没有仅据旧方案判为生产bug。通用 `/api/resync` 仍受共同动作锁，并非奖励恢复专属入口。

## 隔离与执行结果

复用 T243/T240 **模块引用**中的 helper 方法，没有直接 import TestCase，因此 unittest只发现本文件七项。fixture在构造StandaloneBridge之前，先将临时根目录resolve，并同时patch `standalone.RUNTIME`、`bridge.RUNTIME`及合成WEB路径；creation/reward sidecar、journal、日志、地图均在TemporaryDirectory。实际配置manifest只来自既有固定归档loader；没有读取本地账号配置或运行缓存。

实际执行：

```sh
python3 -B -m unittest discover -s tests/unit -p test_starter_reward_integration_review.py -v
```

最终 **7项通过，0.200秒**，15个路由子向量计在其中一项内。初轮六项0.181秒通过；增加实际路由门禁后按上面命令重跑七项。没有失败后改生产或放宽断言；没有执行默认全量、JS、浏览器、资源构建或缓存写入。`-B` 禁止新增字节码缓存。

## 本次指纹

|文件|SHA256|
|---|---|
|gateway/standalone.py|`429388f447bcaa6e7cce0a23755311ddd3348c7b143dc0ba1c6bb5a79e56e7df`|
|gateway/starter_reward_session.py|`303521be240643a7ebff5ee7c67f2912f60dde177baf281fbb8f7b92932b9750`|
|gateway/starter_reward_snapshot_adapter.py|`c326108bc24ce7c25a3098b2a0094c066b78f69585170c3c3d19c3eae9e9aafd`|
|gateway/starter_reward_journal.py|`2df05aee9f9ff8c759877c06e69d6a12b0bd08de05f6b03866378176032ccffd`|
|gateway/client.py|`ec1b5de726998a6a5c6e818b07b3f526f1354f851e99eeab3f585069c919e3d6`|
|tests/unit/test_starter_reward_integration_review.py|`d73013573542921ab4eb0480c936ebe79eff8f31ac9b37922c1ecf9034680a85`|

## 未验证边界

全部奖励、物品、宠物、地图切换和故障均为离线合成。没有真实choice2、随机六宠样本、时效、复活点、SQL/存档、配置运行内存、真实断电或进程崩溃试验；没有真实HTTP断开、SSE客户端交付或Chrome检查。本报告不代替独立浏览器验收，也不重述既有1864项默认回归为本任务执行。

未触碰旧网关 `c4aaff5`、现有var/缓存、网络、登录、进程、实服、SQL、Git或历史证据；没有新增生产修复。本任务交付后停止写入，待root独立验收。真实首次奖励仍未领取，运行版本仍需由root后续另行核实与安排。
