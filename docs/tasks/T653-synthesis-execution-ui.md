# T653：普通宠物合成执行确认与结果界面

2026-12-08；独立基线 b442787，工作树 `/Users/jun/.codex/worktrees/t653/lrmm-web`，分支 `codex/t653-synthesis-execution-ui`。本任务仅离线 UI 与专项测试；root 保留公共接线、会话与唯一实服验收权。当前没有真实有效组合，以下合成候选和操作测试全部是离线夹具，不是实服成功、失败或保存证据。

## 已实现的玩家入口

沿用正常合成查询窗口；兼容 `read_only:true` 查询能力，仅 `execute:true/read_only:false` 且当前有效 `flow.candidate` 才启用“预览合成”。费用、金币、配方身份及可支付性来自候选，不在客户端计算金额或配方，不从 C2 推导本次随机结果。候选必须绑定完整有效查询、双槽/代次及完整当前来源。费用文字为“按等级和当前税计算”，不误称 C2 金币报价。

玩家先预览，再单独“确认合成并支付”；预览列出主副宠、费用及金币，明确成功替换两宠、随机失败仍扣费且可能降级、死亡或消失。取消预览零 POST。请求严格按 CONTRACTS，`expected_query` 为完整 `flow.result`、`expected_profile` 为候选 `profile_id` 字符串，双源和服务完整复制；唯一 UUID、无重发/撤销。发送后本标签旧查询失效，不能用同一候选再次提交。

新增 DOM（均 `pet-synthesis-` 前缀）：`execute`（预览）、`confirm`、`cancel-execution`、`cost`、`execution-preview`、`execution-status`。原 query/result/主副选择保持。收据位于服务窗口外，关闭窗口仍显示未决结果。

## 权威结果与恢复

snapshot 读取 `pet_synthesis_operation/operations`，SSE 读取 `pet_synthesis_operation.operation`。验证 kind、request_id、epoch、槽、费用、金币与支持状态，发送中的本地请求必须同身份；终态锁存，晚 HTTP 或矛盾 SSE 不能覆盖。HTTP 只表示传输；没有权威收据时最多一次只读 refresh，不制造成功/失败。

`confirmed/outcome=success` 与 `confirmed/outcome=failure` 分别显示完整成功和真实随机失败（仍扣费）；`rejected` 明确区别于随机失败，`conflict/unconfirmed` 保持保护并提示同步资产。当前 pending 优先于旧终态和 prior_session 历史，包括本标签 missed terminal 与另一标签 pending 同快照。prior_session 只从快照恢复为只读历史，不补 ACK、不锁新代、不自动请求。

同代刷新先找本地准确 request 的收据，未找到不能以不相关历史释放锁。源完整记录、查询、服务、候选、金币、epoch/stream 变化撤销未发预览。生产 LiveConnection 在 ready=false 时 hydrate，随后无 epoch ready 的真实顺序已直接测试：恢复收据/当前候选但不恢复确认选择、不自动发 POST。断线 clear 释放悬挂 HTTP 所有权，允许正常 logout/login；同代重新同步仍保留未决请求约束，新 epoch 清旧操作并仅接受服务器提供的历史。

## 离线验证

- `node tests/js/test_pet_synthesis_ui.js`：35 组通过，含原21组查询回归和14组执行/恢复覆盖；精确请求、费用非本地推算、取消零发送、双源与候选失效、五类状态、随机失败、终态锁存、当前 pending 优先、旧 epoch/晚 HTTP、同代刷新、网络未知单次读取、实际 ready hydrate 顺序及关闭待定操作。
- `node tests/js/test_pet_revive_ui.js`：10 组通过。
- `node tests/js/test_pet_revive_payment_ui.js`：21 组通过。
- `node tests/js/test_play_shell.js`：通过。
- `node --check web/pet-synthesis-ui.js`、`node --check tests/js/test_pet_synthesis_ui.js`、`git diff --check`：通过。

只改 UI、index 合成窗口局部、原合成专项和本文。没有实服、API、SQL、Chrome、进程、配置、凭据或共享缓存操作；没有运行整默认测试。root 尚需接事件 allowlist/共锁/API，并验证真实正常合成、随机结果、断线恢复与保存。本任务不把现有查询闭环或离线夹具当成完整合成验收。

## 交付与里程碑清理

提交后停止修改，待 root 验收。全部必要材料均跟踪，无独有 var 证据；临时编辑脚本不是验收产物。root 在最近适用里程碑核成果实际集成、无活跃使用和独有未保存结果，必要证据归档后按持久规则清理本任务树与临时分支；不改 main、不推送、不重写历史。
