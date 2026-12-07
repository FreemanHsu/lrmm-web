# T293 · 宠物口袋移动 UI 独立有限审查

2026-12-07。root 指定集成基线 `3e25802`，主树 `/Users/jun/Repos/lrmm-web`。本 agent 只新增 `tests/js/test_pet_pocket_move_review.js` 与本报告；生产修复由 root 完成。本 agent 未执行 Git、未建 worktree、未提交，不修改其他任务文件或共享缓存。

已读 README、CONTRACTS 末尾 T287/T289、T290 与 T285 任务单、完整 PetUI、PetPocketMove/PetPocketMoveSession、继承的 PetRecallSession/PetSummonSession、LiveConnection、正常页面控件与实际 world-player dispatcher、既有 JS harness 和合成公开行。仓库范围未找到适用 AGENTS。审查生产起始字节与 T290 记录一致，具体 SHA256 见文末。

## F1：HTTP 先完成时，旧 SSE 可覆盖下一请求并解除待确认门禁（P2）

这是不同请求间的先后归属漏洞，既有 T290 的 SSE 先于旧 HTTP 用例全部通过，仍未覆盖该窗口。

可复现顺序：

1. A 为口袋槽 0→1 移动。先按正常 SSE 顺序交付 A pending、源移除 owner 更新及目标完整 owner 更新。
2. A HTTP 返回 confirmed，但其最后 confirmed SSE 尚在独立事件传输中等待。
3. 用户提交不同宠物的 B：测试分别选择口袋槽 19→18、槽 19 召唤、出战槽 1 收回。
4. 迟到的 A confirmed SSE 使用当前 epoch、当前 stream、递增事件 ID，落在 B HTTP pending 前或后。
5. 原 `apply` 只检查同 ID 的 kind/metadata；不同 ID 的 A 覆盖 B。若 B HTTP 后到，`submit` 见 world 中 ID 已非 B，不处理自己的 pending；finally 清除 B flight。若 B HTTP 先到，本就已经清 flight，A SSE 直接覆盖 B pending。

六组均实际观测到：

```text
request_id=review-0, status=confirmed, busy=false,
transferLocked=false, posts=2
```

规范期望为 B `review-1/pending`，busy 与 InventoryTransfer 共锁均为 true。缺陷会显示旧成功并提前开放操作。此测试没有发送第三请求；没有证明后端共锁绕过、重复游戏包或资产损坏。后端的 `pet_summon_pending` 和 request_lock 仍为最终门禁。

本 agent 先报告 root，保持生产只读。新增测试首跑为 **4/10 通过、6 失败、exit 1**，失败全部为上述三种 B × 两种到达顺序。每个失败用例均已结算 HTTP promise 后断言；没有遗留异步请求掩盖结果。前四组成功包含 3040 选择组合、118 字节比较探针、完整嵌套预像变化及 move/recall 旧 HTTP 隔离。

## root 修复后的独立复核

root 修改 PetUI，按 epoch 记录已被后续操作替代的 request ID；本地提交或接受合法新收据时退役前一个 ID，apply 拒绝迟到旧 ID。规则不依赖 flight 是否仍存在。同 epoch 有收据的 sync 保留现有收据作为比较基准并经 apply 接收快照；新 epoch 与 clear 重置集合。未见过的合法外部新请求仍可接收。原同 ID kind/槽位/generation 严格检查与终态锁存保留。空收据边界经下述二次修正恢复原语义。

原六个失败断言未降低；补三组修复边界后，新测试为 **13/13、exit 0**：

- A 迟到 SSE × 新 move/summon/recall × B HTTP 前后，全部保持 B pending 和共享门禁。
- B HTTP 已结束后的同 epoch 旧快照不能覆盖 B；这是 UI 收据隔离探针，不声称真实快照必会产生此到达顺序，也不声称冻结或验证完整 world 资产。
- 合法、此前未见过的 external 新 ID 能接收，并拒绝前一个 ID 的迟到 SSE；external 自身 confirmed 能解锁。
- 新 epoch 与 clear 可重用旧测试 ID；旧 epoch 事件仍被 LiveConnection 拒绝。
- 源与目标遍历 20 槽，variant 0/1 × count 0..3，合法不同槽合计 3040；同槽全部禁用，取消均零请求。
- 全部 118 非地址字节逐个变异：20 个自身/装备时间字节不能独自区分交换，其余 98 字节可区分。此为合成比较探针，不将单字节变化冒充后端新解析记录。
- 选择后、无 owner 事件或 paint 的情况下，任一侧 stats、equipment_items、origin.raw_hash 或新增公开字段变化均阻止旧完整预像提交。
- move↔recall、旧 HTTP resolve/reject 四种组合保留新 flight，不启动覆盖新操作的 refresh。

执行命令及结果：

```sh
node tests/js/test_pet_pocket_move_review.js  # 最终17/17
node tests/js/test_pet_pocket_move_ui.js      # 15/15
node tests/js/test_pet_recall_review.js       # 7/7
node tests/js/test_pet_recall_ui.js           # 16/16
node tests/js/test_pet_ui_review.js           # 15/15
```

首修五份共 **66 组通过**。T290 另在修复前独立执行过 15/15；不将历史 T290 Chrome 或 T285 Python 结果当作本任务执行。本次只运行离线 Node，未重复默认全套或 Python。

### 空快照语义回归与最终复核

root 后续实际 Chrome 发现首修把同 epoch 的无收据快照也强制保留旧结果：HTTP 已结束时，旧 conflict 仍锁住页面，破坏原有空快照重置语义。该 Chrome 发现及 root02 失败报告由 root 保留；本 agent 未运行或独立检查浏览器报告，不以此声称浏览器通过。

root 将 sync 条件收窄为 `this.world&&(keep||(sameEpoch&&this.world.pet_operation))`。有收据仍按旧 ID 隔离；无未决 HTTP 的 null 收据按原语义重置；HTTP 未决的 null 收据仍保持 flight 和 pending 门禁。

本 agent 新增两组测试：HTTP 已结束后，pending/confirmed/conflict/unconfirmed 分别遇到同 epoch null 快照均可重置；HTTP 尚未结束时相同 null 快照仍保持 pending、sending 和 InventoryTransfer 共锁。前者的 pending 情况是保留既有 API/UI 重置语义的检查，不称 null 为某次操作的成功确认。

为确认回归能捕获首修错误，只在 Node 进程内将最终源的该条件替换回首修条件，并验证重建源 SHA256 精确等于首修 `112780…61b3`，未改写任何生产文件。该首修源运行最终测试为 **14/15、exit 1**，失败于 `empty snapshot must reset old pending`；HTTP 未决保持门禁用例仍通过。

空快照修正后的实际生产源运行新增测试 **15/15、exit 0**；四份相邻 JS 也重新执行，15/15、7/7、16/16、15/15，当时五份共 **68 组通过**。root 的 Chrome 验证不计入本 agent 结果。

### F2：仅 HTTP 返回终态时，控件没有立即重绘（P2）

root 后续 Chrome root03 超时，root04 诊断显示 `gate=''` 但源选择控件仍 disabled。原因是 HTTP confirmed 经 apply/finishFlight 清除 flight；finally 的 `this.flight===s` 条件不再成立，跳过 paint。状态虽解除门禁，真实控件仍需等额外事件重绘。root 在成功处理 HTTP 收据后显式 paint，不依赖重复 SSE；本 agent 未修改生产。

新增一组覆盖 move/summon/recall 的 HTTP-only confirmed 和 summon/recall 的 HTTP-only rejected：无 SSE、额外 paint 或再次选择，所有宠物源控件立即可用、已完成确认选择清空、状态文案立即显示终态。另增一组明确 move rejected 仍是非法收据：进入 unconfirmed/一次只读恢复，不能借重绘错误开放操作。

只在 Node 进程内移除该显式 paint 及两行注释，重建源 SHA256 精确等于空快照修正版 `7e684…a034`；运行最终测试为 **16/17、exit 1**，唯一失败 `pet_pocket_move/confirmed/move: true !== false`，证明新断言捕获控件残留禁用。全部生产文件保持只读。

最终生产 `24e183…373d` 执行新增测试 **17/17、exit 0**，既有六个跨请求 pending 隔离回归继续通过；四份相邻 JS 再次通过15/15、7/7、16/16、15/15，最终五份共 **70 组通过**。root05 Chrome 的运行与结论由 root 单独记录，不在本报告声称通过。

## 其余有限审查结论

|范围|结论与依据|
|---|---|
|六字段协议|UI 向 `/api/pets/move` 发送 epoch/request_id/source_slot/target_slot/expected_source/expected_target，空目标为 null，无数量；session 精确字段集、严格 JSON 相等与整数校验吻合。T290 实测两种目标的精确字段与完整双方行。|
|完整源与目标|选择时深拷贝全部公开行；确认前重新比较双方，owner 变化失效，不做乐观搬移。源列出当前实际口袋行、目标列全 0–19，满袋可交换；同槽与占用目标不完整均禁用。|
|合法 packet 支持域|UI 要求 storage1、variant0/1、整数开放槽0..3、packet/revision0/stats_current、原始完整120B hex和origin一致；HP0可管理。后端另核真实 lifecycle、全 rows、retired 和写前完整 snapshot，UI没有据有限公开行宣称可推断隐藏退休记录。|
|不可区分交换|UI十六进制片段与纯模块 `[2:92]+[100:104]+[108:110]+[114:116]` 一致；generation/hash及自身、三组装备duration不作身份区分。实际确认仍比较全部118非地址字节，包括时间。|
|共享操作|PetPocketMoveSession 继承 PetRecallSession/PetSummonSession，复用同一 requests/last/pending、256 ID空间、sender、恢复和 request_lock；Standalone 正常路由与共同 gate 已接入。前端复用 selection/flight/sending/pet_operation，不开并行移动通道。|
|取消、终态与旧响应|未发送取消零请求，发送后取消不撤销；严格匹配 confirmed SSE/快照先于 HTTP 可释放 flight；conflict/unconfirmed 仍锁等待核对；旧 HTTP resolve/reject/finally、新旧 epoch/stream 与畸形 metadata 由既有和新增用例覆盖。F1补上不同请求的迟到SSE隔离。|
|成功证据|UI 只投影权威 owner 行，源消失或单个目标行不确认；纯模块空槽需91→67，交换需67→67及完整原像，session连续生命周期观察，无显式rejected推断。此处后端是静态阅读，没有新运行后端测试。|

## 指纹与验证边界

|文件|SHA256|
|---|---|
|web/pet-ui.js，修复前|dba655033790b158e50137535be63f6965593847cfbc5efdbf44c7cfeb6abdf5|
|web/pet-ui.js，root首修|112780c3e5d83cf4326ce8b90a51a57a3050ae6cf7663acf0b805ddab41a61b3|
|web/pet-ui.js，root空快照修正|7e684750de7ffba446799a89b7354f8a2c14304729521c1fee6e3ac464b3a034|
|web/pet-ui.js，root最终含HTTP重绘|24e18380c9eb260378322ab4e35211503f43b5f09a3a4706484f32e0d8d0373d|
|gateway/pet_pocket_move.py|4dde183b73a2a14992cf6c1a9532c8a8d6be477c3274c109793c43f489241348|
|gateway/pet_pocket_move_session.py|3609e87723700f824d63785650db78f48136d6c2f87854b5248bea1c03c0f9ea|
|tests/js/test_pet_pocket_move_review.js，最终|24812faa03045c54726552d122dd637413003055edbf6c60372f27e68a70cf51|

Node 执行真实 PetUI、LiveConnection、world-player liveEvent 及相邻共享门禁；DOM、宠物与 transport 为内存合成。基础两行来自已跟踪的 T290 合成 JSON，矩阵行是显式本地字节/公开字段变异，非真实账号记录；不将它们当完整后端生命周期证明。DOM double 不模拟浏览器 select 的全部默认行为、焦点、键盘或可视布局。

没有联网、浏览器、18800、真实网关/游戏服、SQL、console、进程操作、凭据读取、缓存或 runtime 写入。没有真实83、真实91/67、服务器拒绝/断线实证、保存重登、永久身份或Windows表现验收。通信 confirmed 不等于存档持久化。

结论：F1、首修引入的空快照语义回归及 F2 在上述离线范围内修复通过；有限审查未发现其他需修缺陷，不声称穷尽。仅两个归属文件已交 root；完成最终补充后停写。
