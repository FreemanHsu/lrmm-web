# T065 · 自疗 HP 已应用后的有限恢复探针

2026-12-07，基线 `c100530`。有限实现交付，待主审；未提交、未执行实服。只拥有 `tests/browser/test_selfheal_recovery.py`、`tests/unit/test_selfheal_recovery_probe.py` 和本任务单，未改生产代码、公共文档或缓存。

主提供前置事实：T063 正常实服自疗 PASS，满 HP39543、MP915→845；一次98，HP→MP→99；正常重登八宠/30物品一致，最后离线。T065 不重复正常成功结论，拟验证“HP 已实际应用，尚未观察 MP/成功99”这一明确边界。

## 已实现

独立 `Probe(StandaloneBridge)`，不启动 HTTP、不建隧道。模块 import 不实例化、不写文件、不读取账号、不联网；CLI `main` 才执行 preflight/登录。输出只能为仓库 `var/` 下未使用的新子目录，`exist_ok=False`，原有失败证据不覆盖。报告原子替换、关键阶段增量保存，记录 HEAD/源码 SHA256、阶段时限、结构化观测和失败类型。

登录前只 GET `127.0.0.1:18800/api/state`，要求 `phase=offline` 且 `connected=false`；这不是账号租约，主仍必须单独持有唯一实服操作权。初始完整 ready、宠物/技能屏障、八宠、30物品、满 HP、MP≥140、已学6/lv5全部满足后，仅调用一次当前 epoch 固定 `/api/skill/self-heal` 意图。

armed 绑定 client/world/epoch/request。在当前 SelfHeal pending 时，第一个严格5字节 BD03/index10 必须先经真实 `StandaloneBridge.on_packet` 应用，然后从活动 `SelfHeal.public()` 读取最新证据（world 的 pending 投影不逐包更新）。要求 HP observed、MP未observed、success未observed、status pending、生命周期98计数恰为1；同步保存 `cut.json` 和增量报告后 abort 自有 socket，并 raise `ConnectionResetError` 退出本次接收循环，阻断已缓冲的后续 MP/99。

MP或99先到、BC已观察HP+MP等不满足该边界时，首个合资格HP明确产生 `boundary_failure`，停止自动恢复、abort自有连接并失败；不能用这种样本标记成功cut。preexisting HP、其他请求、旧 client/world/epoch 不触发cut。无合格HP或确认已终结则有界等待失败，不假冒边界。

合法cut允许原有 run_session 自动恢复新epoch完整状态；验证八宠槽/资源/variant、全部物品字段（正常递减duration除外）及技能一致；`last_skill_operation` 和新world操作必须保持同request的 `unconfirmed`、原HP-only证据，新world必须标 `prior_session=true`，无活动旧intent。旧epoch请求必须明确以epoch变化拒绝；后续正常 logout/login 再验相同资产及无重发。98计数不随epoch重置。最后 finally 尝试有界正常关闭自有会话、取消自有计时任务，报告真实 offline/connected 状态；正常关闭异常时额外 abort 自有连接并报告失败。

仅记录白名单结构化99（不含target_id）、自身BD/BC属性、phase；不调用通用 snapshot/entry 日志，不保存原始98、原始99、身份/认证或任意异常链。请求公共结果与cut证据不含身份。HP/MP始终取实际最新状态，允许自然恢复，不强制MP减70，也不因缺99判断施放成功。wire槽位/资源一致不冒称SQL serial验证。

## 离线验证

已执行：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_selfheal_recovery_probe.py -v
```

15项通过。实际 Probe→StandaloneBridge super 绑定 synthetic world，fake client/transport，socket禁止联网、临时目录隔离：HP应用后cut及丢弃后续缓冲MP/99；preexisting/非HP/宠物HP不切；MP先到/99先到/BC双属性先到失败；旧epoch/client/world/其他请求不切；真实invalidate/reset保存旧unconfirmed及prior_session、不重发；严格BD长度；日志去身份；checkpoint失败仍abort；import无网络/目录副作用；跨epoch发送计数；等待超时及边界失败；checkpoint异常及全局Path.open写盘异常（含offline事件写入失败）仍经真实StandaloneBridge.logout取消并关闭fake自有runner、client清空和offline。

本轮未运行探针 main（也未以 mock 执行）、HTTP请求、登录、SQL、重启；未创建任何实服输出目录。

主审修正：将清理抽为 `cleanup_owned`；前置/最终证据写入异常分别记录而不阻断正常logout。两项注入测试执行真实logout，未mock logout或运行main。

## 仅供主审后单独运行

主核对租约、当前HTTP离线、HEAD/工作树，审阅并提交后再执行；以下命令本轮未执行：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tests/browser/test_selfheal_recovery.py --output var/selfheal-recovery --timeout 45
```

每次初始/自动恢复/正常重登等待上限45秒（参数只允许1..60）；正常logout上限10秒。失败保留输出且不得盲目重发；若默认输出已存在，应先审旧报告，再为新的明确授权尝试指定新目录。任务只覆盖此一次HP-only接收边界，其他断点、真实拒绝、Windows表现、动画/声音、完整技能系统均未验证。

主agent验收：通读独立会话/cut/cleanup全链与测试，发现并要求修复前置证据失败可能跳过logout，最终helper与两项写盘故障注入已复核；15离线项主复跑通过，默认349Python与全部JS通过，无地图跳过。未执行实服，下一独立实服任务T067。
