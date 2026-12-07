# T368 — 宠物操作终态提示归属

2026-12-07；开发基线 `1cf7568`，主库 `/Users/jun/Repos/lrmm-web`、分支 `codex/1707-complete-client`。仅修改 `web/pet-ui.js`，新增本记录与 `tests/js/test_pet_terminal_feedback.js`；无提交、工作树或临时分支，交 root 验收和默认脚本登记。

## 已实现

复用 T359 已完成的正常召唤/收回实服证据，目视 `docs/evidence/t359-pet-management-live-01/05-recalled.png` 中“服务器已确认收回。 已选择出战宠物，请确认收回。”的矛盾。原因是 `finishFlight` 清 selection 而保留 message；另有 HTTP pending 已结束 flight 后才收到 SSE 终态的路径，不能只在 flight 尚存时修补。

提示现在通过 `setMessage` 显式持有可选 request ID。提交时把原选择提示绑定该请求，发送后的关闭选择或被阻止的重复提交提示仍归该请求；已接纳的 confirmed/rejected 仅清除同 ID 提示。新选择、普通同步说明、网关明确未提交原因和未知结果同步指引不继承旧 ID。权威收据校验、superseded、epoch/stream/world 隔离、请求体、资产状态、锁和恢复流程保持原行为；移动仍不接受 rejected 协议状态。

## 验证结果

新增专项 `node tests/js/test_pet_terminal_feedback.js`：7/7 组通过，参数化覆盖召唤、收回、空槽移动及双方交换：

- 直接 HTTP 终态，以及 SSE 先于 HTTP pending/confirmed/error；终态立即消除旧选择提示。
- HTTP pending 先结束 flight，owner 更新清选择、取消或阻止重复提交后，再到 SSE 终态；旧提交文案仍按 ID 清理。
- 终态后重新选择，即使提示文字完全相同，重复旧 SSE/迟到旧 HTTP 也不抹新选择；新请求 pending 返回后仍隔离旧请求。
- conflict/unconfirmed 保留恢复锁和权威同步说明；网络不明及同步失败保留明确指引，迟到 confirmed 不改未知终态。
- 网关明确未提交保留原因、一次只读 refresh；旧 epoch/stream 结果不清新选择；资产行没有被本修复改写。

同一测试仅在内存中将读取的 PetUI 源替换为 `git show 1cf7568:web/pet-ui.js`：4 组针对残留提示的断言失败，3 组保护边界通过，验证专项确实捕获旧缺陷；未改回工作区源码。首次编写测试时误选既有移动 fixture 的死亡槽0作为召唤源，7组均在前置门禁未发请求；修正为既有可召唤槽19后得到上述结果，没有放宽生产门禁。

既有相关 JS 均通过：`test_pet_ui.js`、`test_pet_ui_review.js`（15/15）、`test_pet_recall_ui.js`（16/16）、`test_pet_recall_review.js`（7/7）、`test_pet_pocket_move_ui.js`（15/15）、`test_pet_pocket_move_review.js`（17/17）。`git diff --check -- web/pet-ui.js` 通过。

## 交付字节与边界

| 文件 | SHA256 |
|---|---|
| web/pet-ui.js | 798a997f887df1df17e2f37d8cce57d5e53e615ff4858394799a65c2aef6f0c8 |
| tests/js/test_pet_terminal_feedback.js | afdc9a421e8f505ba7778083e1e51ef3f3137e860ef9fb86546dfad138181e05 |

本次为真实前端类、LiveConnection 和生产 dispatcher 的离线 DOM/transport 顺序回归，不是 Chrome 或新实服结果；合成收回 rejected 只检现有 UI 接纳状态，不证明服务端有该拒绝协议。未连接网络/18800/SQL，未读取凭据、改进程或共享缓存、操作真实资产或原客户端。没有重做区域研究、复活消费、召唤/收回或保存验证，也未将离线结果包装为实服证据。root 继续负责最终验收、公共记录和里程碑清理；本任务无独有工作树/分支可清理。

root已逐行核request ID提示归属与旧HTTP/SSE门禁，并复跑7组专项、16组收回、15组口袋操作全部通过；scripts/test.sh已登记。低风险文案归属修复不重复实服召唤/收回，T359截图仍是旧版实际观察，未替换成新版本截图。网关loaded529347e无需因静态网页修复重启。
