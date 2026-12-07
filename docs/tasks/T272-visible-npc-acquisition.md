# T272 — T266 可见目标获取与脱敏诊断（仅离线）

2026-12-07。分派基线 `f887bf6`（root 声明，本任务没有运行 Git）。仅修改 `tests/browser/test_pet_revive_read_live.py`、`tests/unit/test_pet_revive_read_live_harness.py` 和本报告；没有修改 gateway/web、旧报告、运行 journal 或缓存。没有联网、GET、Chrome、console、SQL、秘密读取或现有进程操作。已读 CURRENT、CONTRACTS 移动/复活约定、T266/T269、T220/T227、生产 kind5 接收和正常指针/服务路径。

## 实际 01 的失败定位

本任务只读 `var/t266-pet-revive-read-01/report.json`，确认 status=failed、failed_stage=select、error.type=HarnessFailure、current_target=null。报告只有 login、select、cleanup logout 三次 POST，没有 move 或服务 open/close。完整 before_public 已保存：epoch7、057、(93,111)、gold0、12 物品、6 宠；original_receipt_before 已保存。正常关闭记录 epoch7/complete=true/roles login+manager+zone，ended_offline=true，原 reward operation 前后 SHA 相等。

旧代码顺序说明失败位于 `target()` 内，但该函数有多个门禁：online、唯一实体、身份/位置、capability。旧报告未保存当次 kind5 列表及明确失败码，**不能确定是无实体，也不能把可见性当已证根因**。root 另告知 02:31:22 的离线 GET 为 world=null、capability28 正确、累计6A=12；本任务未执行该 GET，离线能力和累计包数均不证明失败时 NPC28 可见。

生产 `gateway/standalone.py` 在6A/6B/6C收到后更新 `world.entities`，ready 的入图屏障不代表所有未来6A都已收到。T220-03 的 DB 出生配置也不是当前实体位置。因此本补丁增加可见性获取和定位能力，不改生产策略、不伪造当次实体，也不宣称修复了已证实的实服根因。

## 获取、导航与停止边界

- 首次 ready 和自身完整资产/原 receipt 基线保存后，最多16次观察，间隔200ms（最多15次间隔，约3秒，加有界读取开销）。每次仍核同 epoch/retry/角色/地图、资产、receipt 和包预算。看到唯一合法资源28即绑定；时间过去不构成“6A收齐”的证据。
- 仅当资源28缺失且其它门禁通过，才读取固定 `docs/evidence/t220-pet-revive-deployment-03.json`。实际 SHA 为 `a217df6263b40a8c23be6ae09395ab77054d2a7128cd77627c0bcf4fe603eb29`；严格核 configuration_observed/read_only/console退出、行数以及唯一 idx28/type4/map57/(119,108)。该文件新增到 `hashes()`，字节改变或未知数据均拒绝；未修改证据。
- hint 记录明确为 `kind=navigation_hint,current_entity=false`，带来源、SHA和历史cell，不含 npc_key/id。只有真正当前 kind5/resource28、规范网络索引0..63、字典key与实体key一致、实际cell及capability均通过，才建立 current_target。16/17不能替代，hint不能用于服务目标、范围或请求身份。
- hint 与 actual 模式共享最多12次正常 `#world` 指针 click。每段复用 PLAN/生产 Navigation 的叠加 flags、native≤8步、可见画布、仅角色0、targets或actors/generation检查。每段报告 mode；每段结束最多6次重新观察、间隔200ms。只读页面输入，不调用私有 command/live.move/live.post，不合成事件或状态。
- 接近 hint 的停止标准是当前权威运动 target 与历史cell的切比雪夫距离≤8；此标准仅停止探索，**不作服务范围证明**。此时再最多16次观察，仍无实体即 `HINT_REACHED_WITHOUT_ENTITY` 并走原正常清理。未到附近但12段耗尽为 `MOVE_LIMIT`，不改走其它服务。路径未知/超长/不可见立即停止。
- 一旦绑定实际实体，后续消失、位置变动、同resource重复或身份变化都停止，不能回退到hint或重新选实体。若规划hint后、HTTP转发前真实实体才出现，也拒绝该过时hint段；下一次动作不会被自动补发。
- PLAN在hint/actual两种模式都避开当前全部NPC、怪物及drop的交互区域。`world-player.js` 正常pointerup先走 `npcUI.pickAt`、再走 `gameplay.pickAt`，只有未命中才移动；原避让区分别保守覆盖这两个生产函数。计划到点击间的异步变化仍可能令点击无move；工具不重试，有限等待失败后清理。意外NPC/其它API仍被HTTP白名单拒绝。
- 服务继续要求精确当前实体和生产整段运动16格保守范围，实际叠加网格端点可通行、角色alive/idle、唯一mode0 open、一次9B/9C、真实UI/SSE税值一致；关闭仍是原一次正常close。未放宽源冻结、真实HTTP字节、完整自身资产、原receipt/journal、一次logout/cancel或35秒/8请求cleanup预算。

## 有限脱敏诊断

每次初始等待、段后等待、hint附近等待、规划前与移动/服务HTTP门禁前保存 `npc_observations`。总上限512次，每次kind5上限64条，只有key/id/resource/cell、当前epoch、已耗move数、固定reason和累计6A数。非法字段变成null，不复制任意字符串；不保存其他玩家、怪物、原包、headers或世界截图。超过列表上限即停止，不截断后继续授权。

目标相关固定错误码包括 `NPC_ABSENT`、`NPC_DUPLICATE`、`NPC_IDENTITY_INVALID`、`NPC_CAPABILITY_MISMATCH`、`NPC_CHANGED`、`HINT_EVIDENCE_INVALID`、`HINT_REACHED_WITHOUT_ENTITY`、`HINT_CONTEXT_CHANGED`、`MOVE_LIMIT`、`PLAN_REJECTED`，另有online/列表/观察数量门禁。已有其它门禁统一为 `HARNESS_GATE_FAILED`。错误只带类型、固定code及仓库源码basename/lineno，无异常正文、堆栈源码或绝对路径；HTTP阻断也保留此诊断。有效当次列表在目标门禁前保存，避免再次只剩 null target 而无定位依据。

## 离线 Mock 验证

最终执行：

```text
python3 -B -m unittest discover -s tests/unit -p test_pet_revive_read_live_harness.py -v
Ran 48 tests in 0.139s — OK
python3 -B tests/browser/test_pet_revive_read_live.py --print-source-digest
6ba661f836c0ebf2a688053ce40f843b2798132438be7731d2ebefaab28be0bf
```

原36项继续通过，新增12项覆盖 ready后延迟6A、hint两段后实体出现且使用实际不同cell、hint/actual共享预算、hint不能授权open/received、到附近仍无实体及12段无实体都正常清理、重复/未知cell/字典key不符/能力缺失不走hint、旧epoch/绑定后移位、转发前实体出现或generation改变拒绝、等待期间全宠记录/receipt变动、kind5有限脱敏及源码定位、证据字节和实际row验证。unit阻断真实socket/subprocess/urllib和read_regular；唯一新增直接文件读取是固定公开T220-03测试fixture，未读运行配置或journal。

另通过 Node REPL 的内存VM，读取实际 PLAN 与纯 `web/navigation.js`，不创建浏览器或网络。分别以唯一候选路径和内存页面模型验证NPC/monster/drop命中都拒绝；旧epoch、额外slot、阻挡端点、native>8及hint模式已出现资源28都拒绝。使用真实Navigation及256×256零flags内存网格，hint与actual均能给6步段；非1:1 CSS指针坐标反算回同目标，输入world不改写；actual重复resource与目标移位拒绝。actual示例目标为(96,93)，native_steps=6。该检查仅在工具输出记录，不冒充真实地图/Chrome或实服可达性。

最终文件SHA256：

|文件|SHA256|
|---|---|
|tests/browser/test_pet_revive_read_live.py|`a099660cddfe7dffea93b94b4245235d7a97a905810939725664cea3cfa866c8`|
|tests/unit/test_pet_revive_read_live_harness.py|`371541cc82c27cdda37e5ce088b3c3b33af4fde6d89706ce02329d2a47e50922`|

本报告不加入自指source digest；公共源变化后root须重新冻结/核摘要。未执行02，未观察当前NPC28、实际探索路线或税值，没有9F、消费、复活、召唤或保存结论。交付后停写，由root审查并另行决定实际02。
