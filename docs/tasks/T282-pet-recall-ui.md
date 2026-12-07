# T282 · 正常宠物面板收回入口

2026-12-07。共同基线 `82572cd`（含 T278 API、T276 ACK 通知）；独立 checkout `/Users/jun/.codex/worktrees/t282-pet-recall-ui/lrmm-web`，分支 `codex/t282-pet-recall-ui`。有限 UI 实现交付 root 验收，完成后停写；没有实服操作。

已读 CONTRACTS 末尾 T270/T278、T270/T275/T276/T278、T210 离线浏览器说明、PetUI、正常 index、PetRecallSession 及相邻测试。仅改正常宠物 panel 和现有 PetUI；新增收回 JS/离线 Chrome 回归，原 review 测试只导出共享合成夹具并保留直接运行入口。未改 gateway、公共 docs、scripts/test.sh、配置、缓存、主工作树或其他 agent 文件。新 `tests/js/test_pet_recall_ui.js` 由 root 集成时加入默认脚本。

## 行为和边界

- 原召唤入口保留。收回增加出战宠物选择、确认、未发送取消、进度/拒绝/未明文案及同步提示；支持 variant 0/1、严格整数 0..3 开放装备槽，不按宠物自身 HP 禁止收回。角色存活、完整入图和全部已有共锁仍必需。
- 两入口共用同一 `selection/flight/sending/busy/world.pet_operation`，没有第二把可并发业务锁。选择保留完整 source 深拷贝与 world/epoch/stream；owner 源字段、来源代或地址改变使选择失效，飞行期间保持锁；未发送取消零 POST，发送后取消不会撤销或重发。
- `POST /api/pets/recall` 只发 `epoch/request_id/active_slot/expected_source`。没有 `pocket_slot/expected_target`。当前首空口袋显示为明确预览，20 槽满时禁止提交；服务端自行决定目的槽。第一条权威收据可修正预览，此后同 ID 的 kind/source generation/active/pocket 不得变化。该元数据复用 flight，不引入新的操作状态机。
- `apply` 同时接受严格 `pet_summon/pet_recall` 收据，校验 kind/status/epoch/request_id/槽域/安全整数 source_generation，并按 kind 显示文案；同请求终态锁存。原 source_generation、current world/epoch/stream、请求 ID 和 HTTP 归属保护保持；召唤晚 HTTP 不能覆盖更新的收回收据。
- owner 源移除和口袋投影都只更新权威状态，不推断成功；只有 `pet_operation` 终态结束等待。没有自行改宠物、slot、HP、hash 或生成原始记录。未明/畸形 HTTP 结果只 refresh，不 login、不 POST 重试；refresh 失败保留核对提示。网关明确拒绝恢复此前操作，恢复等待期间仍可见“网关未提交收回”。

## 离线验证

Node 合成 DOM/transport 执行生产 PetUI、LiveConnection 与正常 world-player dispatcher；共享夹具来自既有 review 测试。最终：

- 新 `test_pet_recall_ui.js` **16/16 组通过**：含 variant×count×HP×active 的 96 组合、20 个首空位置、满口袋、非法类型/来源地址、完整 source 变化、同代投影变化、共享选择/锁、取消、53/8E 不确认、全部终态、不同 kind、畸形 SSE/HTTP、第一条服务器目的槽与后续一致性、晚 HTTP、旧 epoch/stream、同 epoch 快照、失败 refresh 和既有操作门禁。
- 原 `test_pet_ui.js`、`test_pet_ui_review.js`（15/15）通过；邻接 `test_owner_pet_review_regressions.js`、`test_owner_pet_presentation.js`、`test_pet_actor_slots.js`、`test_pet_revive_ui.js`（10/10）、`test_move_ui_notification.js` 均通过。共执行 8 份 JS 脚本，没有把参数化组合另加成独立测试总数。
- `git diff --check` 与新增 Python 的内存 compile 通过。未运行默认全套；后端无改动，未重复运行 Python API 套件。

真实 Chrome 命令（输出须不存在，重复运行更换编号）：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tests/browser/test_pet_recall_offline.py --output /private/tmp/t282-pet-recall-browser-03 --resource-root /Users/jun/Repos/lrmm-web
```

最终 **Chrome 159.0.8154.58，7 场景通过，6 截图，4 内存 POST + 1 内存 GET**。报告 `/private/tmp/t282-pet-recall-browser-03/report.json`；01/02 为此前源码检查，保留未覆盖，最终证据以03为准。检查包含正常 index/真实控件、variant1 HP0 count0、取消、双击防重发、共享锁、生产 owner reducer、拒绝终态优先、未知结果只读 refresh、旧 epoch/stream 隔离。01 的选择和未明截图已人工查看，03 延续相同布局并核最终源指纹。

全部页面请求 `route.fulfill` 本地静态文件，无监听 HTTP 服务；fetch/XHR/WebSocket/EventSource/sendBeacon 原始入口被禁止，业务 transport 仅内存替代。53 份加载静态文件中，19 份来自独立 checkout，34 份缺失的生成资源只读 `/Users/jun/Repos/lrmm-web/web`；报告逐文件记录实际路径/来源及 SHA。没有复制、生成或写共享缓存。零被拦请求、零 pageerror、零禁止 transport 调用；本次浏览器已关闭，加载文件前后 SHA 稳定。此页面级隔离不是全操作系统网络审计。

最终源 SHA256：

- `web/pet-ui.js`: `ae2e10b215b3c1c6b8898604a6a10491afd14343fd329b4ba8ce1cc82ee43ac3`
- `web/index.html`: `4b3ff5c4880ee09d16cc74feff35ff1922d832504a2a98a7f90cba1101079f86`
- `tests/browser/test_pet_recall_offline.py`: `2a6ec23053c9c872514ba2e38e58b1cbe0e0f24a402581ec1e745706208c2065`

## 未验证边界

正常页面的 UI 与实际 reducer/锁路径已做离线 Chrome 检查，但宠物、快照、HTTP 收据和事件全部明确合成；截图将实际两个 panel 放入 OFFLINE/SYNTHETIC 包装区，不是整个页面布局验收，也不证明 8C、真实 53→8E→完整67、真实静默拒绝/断线恢复、Windows 显示或数据库保存。未访问18800、实际网关、游戏、账号、SQL、console、进程管理、秘密或运行 journal；未重启网关，未执行任何真实召唤/收回/复活/消费。永久宠物身份、保存重登与实服操作仍由 root 后续单独授权验收。

root集成9d406b7后重新运行实际离线Chrome：7场景、4内存POST/1GET、53本地静态文件SHA核对全部通过；查看选择和未确认两图。报告evidence/t282-pet-recall-browser-root01/report.json SHA c00dd278c52a1bee8d9fdfb93e4d8a7b723a105dbf0f78b925ef55ca2a5e1d15，6截图原字节归档。默认2239 Python（39.396秒）及全部配置JS通过，无资源跳过；var/t281-282-integrated-default-01.log。仅离线UI子范围，T285独审中，实际8C及持久化未验。
