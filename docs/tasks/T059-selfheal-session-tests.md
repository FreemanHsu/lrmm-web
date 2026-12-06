# T059 · 固定自疗会话离线集成测试

2026-12-07，待主 agent 验收，未提交。基线 `0f9a1c67190888d0db7cca85e5e14377f1a53574` 加主 agent/T057/T058 当前工作树。任务只写 `tests/unit/test_selfheal_session.py` 与本任务单；未修改生产代码或其它测试。

已读 `CURRENT.md`、`CONTRACTS.md`、`research/selfheal-confirmation.md`、T056 任务与 SQL 归档，以及 `skill_cast.py`、`skill_intent.py`、`skill_session.py`、`standalone.py` 和现有技能入图测试模式。

## 方法与范围

使用历史 `entry-packets.json` 的 66/67/68/44/CE/4A/46，通过真实 `StandaloneBridge.on_packet` 建立 ready 世界；地图与事件日志写入临时目录。技能 6/lv5 从历史 4A 解析，测试 HP=1000/maxHP=1000、MP=915/maxMP=1000 明确覆写为合成值。FakeClient 仅记录 `send_self_heal(entity)` 调用，支持挂起、异常与取消；不会编码或发送实际 98。

所有 BD/BC/99 都是 synthetic 报文。915→845 是测试数值，不是实服 70MP 扣减证据；99 尾部 `0xbeef` 无业务含义。T056 的只读 SQL 行只用于理解当前门禁，不从本测试推导进程内存或实际消耗。

计时器保留真实 expire coroutine，通过仅替换 `skill_session` 模块的 asyncio 引用来控制其 sleep，验证等待参数为3秒后执行实际到期分支，不修改全局 `asyncio.sleep`。发送超时用真实 `asyncio.wait_for` 缩至10ms，仍实际取消挂起的 fake 发送。结束时关闭未执行计时器并取消未完发送，无后台任务泄漏。

## 覆盖

- 唯一发送、并发同 ID 和终态同 ID 幂等、返回副本隔离；实际执行256个 fake 请求，第257个拒绝且已有 ID 仍可查询。
- 私有 identity/uid/slot/entity/target/payload 等顶层键与 expected 扩展拒绝；非法 request_id、epoch、非字典输入、浮点 expected 拒绝。
- ready、完整技能快照、已学6/lv5、死亡/未知/不一致 HPMP、MP69拒绝/70放行；移动、战斗、库存、拾取、NPC pending/uncertain 的施放门禁；pending 自疗反向阻止10类 API 路由。
- 真实 dispatcher 的 BD03 HP→MP→99(1)，同值 HP 不需9A；99先到与完整 BC03；发送前历史 vitals/错 caster、target、skill 的99不能完成。
- 2/4/6不需BD即可拒绝；0/3/5/9/14/255保持原始结果并恢复、不退款、不重发。已见成功99再拒绝是 conflict；自然 HPMP 更新后拒绝仍是 rejected。
- 六类不完整证据到期、OSError/ProtocolError/TimeoutError、实际发送等待超时与取消：未确认、单次 abort、不重发。
- client/world/epoch 三个维度分别换代，旧发送成功/异常和旧计时器均不得改新世界或 abort；新连接已有 pending 操作时旧计时器不得终止它。
- BD03截断、多余1/2字节尾与非法index，解析失败不得应用合法前缀，也不得计为 HPMP 观察。
- reconnecting/offline/failed/transitioning 使 pending 保留为 `last_skill_operation.unconfirmed`；新66在世界展示 `prior_session:true`，清空旧 ID 窗口，新包不能倒填旧操作 confirmed。47/49同步失效并恢复。
- confirmed/rejected SSE终态胜过仍在等待的发送成功/异常所产生的 HTTP 返回；迟到99、后续权威MP与旧计时器不覆盖终态。共享冷却从发送时刻起算4秒，不读99尾部。

## 结果

```sh
python3 -B -m unittest discover -s tests/unit -p test_selfheal_session.py -v
```

27 tests，0.309s，全部通过、无跳过。`git diff --check` 通过。未发现需要主 agent 修复的阻塞缺陷；主 agent 同时增加的跨会话 `prior_session` 投影与严格输入类型检查已纳入断言。

验收时工作树 SHA256：

| 文件 | SHA256 |
|---|---|
| gateway/skill_session.py | cdb0f3a876d490af8935dfdcb7cede2aa4b9daf068cc7a01fa7ca70bf8fdd33e |
| gateway/standalone.py | 0cb0e617c25798781e5a65b0bbda14b05bac128bef90a0d122ad5caf36165b60 |
| gateway/skill_intent.py | 0a6f443ee6c1d861877e086d4ae22074e7585552fc41c87cf6fd03abe8e3dbab |
| gateway/skill_cast.py | a5cec7ce9ca4b0177fa4c63c2b6d8e4f37e5f31494f002fba338dc97865f2796 |
| gateway/client.py | 5d3c311439cf8eb6c86caa9196016781abe4685237bc6914f776de1be4adcc31 |
| tests/unit/test_selfheal_session.py | 6c855152089b3345a1d231c78ca7afc6ea5c7e12d619f7d290810ee6f76d529c |

本任务未网络访问、SQL、登录、重启、资产操作或实服施放。HTTP在 API dispatcher 边界验证，未启动监听服务；浏览器投影、真实 GameClient 身份/编码/传输、完整重连循环与真实收包/消耗由主 agent 和 T058 的对应验收负责。本结果只证明所列离线会话路径，不能标成实服或完整技能功能验收。
