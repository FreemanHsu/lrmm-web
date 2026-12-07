# T285 · 有限宠物收回 UI 与 API 独立审查

2026-12-07。root 分派主库基线 `9d406b7`；本任务不执行 Git，实际审查文件指纹见下文。只读生产代码，唯一新增文件为本报告与 `tests/js/test_pet_recall_review.js`。完成有限审查后停写，生产修复与集成由 root 负责。

已读 CURRENT、CONTRACTS 末尾 T270/T278、T270/T278/T282 任务单，完整 PetUI、PetRecallSession、PetSummonSession、PetRecall 及既有召回 UI 测试；进一步核对 LiveConnection、正常 world-player dispatcher、Standalone owner hook/共锁，以及 ShopUI、InventoryTransferUI、PetReviveUI 与相邻合成夹具。

## 发现 F1：权威终态仍被未结束的 HTTP 锁住（P2，可用性）

**结果：confirmed/rejected SSE 已被正确接受，界面仍等待 HTTP 才解锁；同 epoch 的 confirmed 快照也如此。** 浏览器收到终态后若原 HTTP 连接长时间未完成，召唤、收回与共享资产操作入口持续禁用。HTTP 没有本地有界超时；重新读取已 confirmed 的快照仍继承同一 flight。没有发现因此重复发包、修改宠物资产或倒填成功，影响是操作门禁不必要地持续锁定。

原因在 `web/pet-ui.js`：`busy` 优先包含 `sending`；`apply` 严格校验并投影终态后不释放 flight/sending；`sync` 按同 epoch 保留 flight，并无视快照已提供匹配 confirmed。只有旧 submit 的 finally 才清锁。既有 T282 终态用例在断言 busy 前均已 resolve/reject 并 await HTTP，因此没有覆盖该窗口。

可复现步骤（纯离线、合成 DOM/传输，执行生产 PetUI、LiveConnection、world-player dispatcher）：

1. 准备 active 1 / generation 9 及口袋空位，点击收回，保留 POST promise 未完成。
2. confirmed 分支先用 owner_pets 投影 active 移除与 pocket 新 generation，再发送同请求、正确元数据的 confirmed pet_operation；rejected 分支直接发送同请求 rejected。
3. world.pet_operation 已是终态，但 PetUI.busy/sending 仍 true；两入口源控件 disabled，实际 InventoryTransferUI.locked() 仍 true。
4. 旧 HTTP resolve 为 pending 后，终态保持，但 busy 才变 false。将第 2 步改为同 epoch、已含正确 confirmed 的权威快照，也继续被 sending 锁住。

首次定向打印：`status=confirmed, busy=true, sending=true, recallDisabled=true, summonDisabled=true, transferLocked=true, requests=1`；随后 HTTP 完成：`afterHttpBusy=false, status=confirmed`。

root 已接受 F1 为需修复的可用性缺陷。本任务仅提供规范期望的失败回归，不降低断言或镜像现实现：严格匹配当前 flight 元数据的 confirmed/rejected 应立即解除门禁；后续可提交独立召唤，旧 HTTP resolve/reject 均不能覆盖新 operation、清除新 flight 或触发覆盖新操作的 refresh。conflict/unconfirmed 继续保持待核对门禁。快照释放须核 kind/active/source_generation/已锁目的，不能仅看 request_id。

## 有限审查的其他结论

|范围|代码检查及离线结果|
|---|---|
|共享锁与 ID|后端实际 request_lock、pet_summon_pending/requests/last 为召唤与收回复用，Standalone 门禁反向覆盖资产、服务、奖励等。前端同 selection/flight；PetRevive/StarterReward 虽未直接列在 PetUI.gate，但通过实际 ShopUI.locked 与 InventoryTransferUI.locked 间接阻塞，不报告为绕锁。|
|源 generation / 首空变化|API 完整源结构严格比对、actor generation、整个 lifecycle snapshot 写前核验；首空前缀/隐藏占用周期均由已读既有定向用例覆盖。UI 保留不可变源，首空变化只更新预览，首个权威收据可修正目的，后续不可改变。未发现额外缺陷。|
|同 ID 错 kind / metadata|API 跨召唤/收回同 ID 不同 schema 拒绝；UI apply 严格拒绝同 ID 错 kind/active/source generation/已锁目的。新增回归防止修复 F1 时仅凭 ID 错误解锁。|
|迟到 HTTP / SSE|既有终态在 HTTP 完成后不被降级，旧 epoch/stream 被隔离；本次 F1 补充终态早于 HTTP 结束的未覆盖窗口。没有将同 epoch、顺序正确的新权威事件误称旧 SSE。|
|snapshot|既有缺少收据的同 epoch 刷新保持未决锁并保守恢复；F1 的 confirmed 快照不应继续继承 HTTP-only 等待。畸形元数据在修复时不能释放 flight。|
|retired / 20 满|后端任意 retired、无源、20 满均拒绝且零 writer.write；UI 满 20 槽禁止，variant 0/1、开放槽 0..3、宠物自身 HP 0 均在有限支持域内。|
|确认链与权威状态|实际 owner apply 后 hook 转交原 body / before / after，纯模块要求 53→8E→完整新 67，90 不判收回拒绝；不从源移除、8E 或后续重登推断成功，不回滚资产。|

## 本次验证

已有定向回归：

```sh
node tests/js/test_pet_recall_ui.js
PYTHONPATH=tests/unit .venv/bin/python -B -m unittest test_pet_recall_session test_pet_recall -q
```

结果：T282 **16/16 组通过**；后端 session + pure **57 项通过，1.513 秒，无 skip**。asyncio 的两条慢任务提示不是失败。未重复 root 正在执行的默认全套。

新增失败回归：

```sh
node tests/js/test_pet_recall_review.js
```

原始被审代码结果为 **2/7 通过，5 失败，exit 1**：

- confirmed/rejected × 迟到 HTTP resolve/reject 四组均失败于 `terminal receipt must release the shared pet gate before HTTP settles`，实际 true、期望 false。
- 同 epoch confirmed 快照一组失败于 `confirmed snapshot must not inherit an unresolved HTTP-only gate`，实际 true、期望 false。
- conflict/unconfirmed 继续锁定核对通过。
- SSE/snapshot 同 ID 但 kind/active/source generation/已锁 pocket 各自变异，均不能释放未决 flight 通过。

后续操作及旧 HTTP 隔离断言已写入前四组，原代码因首个解锁断言失败尚未到达；修复后实际执行结果另见下一节。新增测试结束时清理合成未决 promise，不创建重试或真实请求。报告保留原始失败证据。

## root 修复后的独立复核

root 在本任务交付失败回归后修改 `web/pet-ui.js`，本审查 agent 未修改生产。审阅实际修复：apply 先验证收据 schema、当前 flight 的 kind/active/source_generation、原收据及已锁目的，之后才调用 finishFlight；confirmed/rejected 可解锁，conflict/unconfirmed 虽结束 HTTP flight，仍由 world 终态门禁阻塞。sync 同 epoch 保留旧收据作为校验基准，将 incoming 交给同一 apply；不是仅凭 ID 接受终态。旧 HTTP 的 finally 需对象仍为当前 flight，不再清理后续独立请求。未知 HTTP 刷新失败的提示增加即时 paint，避免终态清理后漏掉 finally 的绘制。

本 agent 对修改后的实际共享文件独立运行，全部通过：

- `node tests/js/test_pet_recall_review.js`：**7/7**。此前五失败转为通过；前四组实际进入下一独立召唤、旧 HTTP resolve/reject 及新 flight 保持断言。SSE/snapshot 同 ID 错 kind/active/source_generation/已锁 pocket 均未解锁，conflict/unconfirmed 继续锁定。
- `node tests/js/test_pet_recall_ui.js`：**16/16**。
- `node tests/js/test_pet_ui_review.js`：**15/15**。
- `node tests/js/test_pet_ui.js`：通过。

修复后的 `web/pet-ui.js` SHA256 为 `4190700deef5491dc55d6778987f915a511f2fe254111817c56ec17e0d0a9904`。新增回归文件 SHA 未变，未修改失败断言来适配实现。结论：**F1 在上述离线范围内修复通过；未发现此有限审查范围内的其他需修缺陷。** 后端未改，不重复已通过的 57 项；默认全套与正式集成由 root 负责。本次复核完成，停止写入。

## 审查指纹与未验证边界

修复前 SHA256：

|文件|SHA256|
|---|---|
|web/pet-ui.js|ae2e10b215b3c1c6b8898604a6a10491afd14343fd329b4ba8ce1cc82ee43ac3|
|gateway/pet_recall_session.py|db56c0dd11c4de60a9c5ee36e51f1380a7dfecb20234dc5ed9a717101553ab0b|
|gateway/pet_summon_session.py|b551c77e0da16f17dcc2f42eeed6736846f702d4dccf355c61122287951ce4a7|
|gateway/pet_recall.py|473cbfdf4878b506f271c4868328b198f83005548df7397cd3f16d888792d6ec|
|tests/js/test_pet_recall_ui.js|1547f3d870322ea87f83dcedf3860587b36b2e4b9d3878600a109163f2d114a9|
|tests/js/test_pet_recall_review.js|ce4b27bf1b2cec5671f5d449d8380792eaf7f79aa162eb763b153d6337e63d1e|

全部为离线审查：Node 用合成 DOM/transport，Python 复用既有合成宠物/控制字节、历史 entry 屏障 fixture、真实 Standalone/Connection 写锁及 mock writer/drain/runtime。不是 Chrome、实际 HTTP、实际 8C 或真实 53/8E/67 验证。没有访问 18800、实服、SQL、游戏 console、进程管理、凭据或共享缓存；未使用 Git、未改生产代码。永久身份、静默拒绝/恢复、实际保存重登和 Windows 表现仍未验证。有限审查不声称无其他缺陷。

root终验：保留var/t285-root-before-fix.log的2/7失败；修后四份JS独立通过。实际离线Chrome重新跑T282七场景、53静态SHA通过，evidence/t285-recall-browser-regression.json及t285-root-review.json；终态早于HTTP的新用例是Node回归，不混称实服或Chrome新场景。默认2271 Python（40.830秒）+全部配置JS通过，无资源跳过，var/t283-285-integrated-default-01.log。
