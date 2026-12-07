# T526 正常宠物仓库离线 Chrome runner 准备

2026-12-08。分支 `codex/t526-storage-pet-browser`，独立树 `/Users/jun/.codex/worktrees/t526/lrmm-web`；基线 `294d591ea275daa71997cafcb1c62ef6abf3ff8b`。仅新增本文及 `tests/browser/test_storage_pet_offline.py`。已读 CONTRACTS 末尾、T519/T524、正常 index、既有 storage runner 与 pet JS 专项。不改公共代码、UI、生成资源或缓存，不访问真实网关、账号、SSH、API 或 SQL。主任务另行接入宠物 SSE 与多标签新 generation 修复。

## 工具交付与运行边界

本次只准备 runner；**未启动 Chrome、HTTP server 或任何 socket，没有真实浏览器成功证据**。`--help`、`--check-fixtures` 在 Playwright import 和 HTTP server 创建前结束；`--check-fixtures` 只验证内存中的独立合成记录。生产模式只服务当前 checkout 的 `web/`，不填充缺失缓存。主任务在成果集成且生成资源已就绪后唯一执行：

```sh
python3 -B tests/browser/test_storage_pet_offline.py --output var/t526-storage-pet-browser-<fresh-run-id>
```

必须使用从未存在的 `var/t526-storage-pet-browser-*`；失败同样归档，不能覆盖旧目录。启动独立 `127.0.0.1:0` 随机端口的静态 HTTP server，禁止占用网关 18800；Chrome 使用临时新 context、禁 service worker。context route 仅放行本端口静态 GET；四个已声明 storage POST 全部 route.fulfill 合成 pending，其他 API/外域/请求方式及 WebSocket 拒绝。静态 server 自身也拒绝 API/POST。XHR/EventSource/beacon 增设禁用保护。未替换 `live.post`、资产 shared gate 或 UI 动作函数；所有 API 请求都经过浏览器 route 审计。

所有玩家动作使用正常工具栏、管理员 select、打开/关闭、宠物 tab、`data-action`/`data-slot` 按钮以及既有确认/取消 DOM 点击。evaluate 仅安装明确标识的合成 snapshot/SSE authority、读取断言与归档。合成完整 world 经生产 `LiveConnection.sync`、owner 事件与生产分发器进入 UI；pets/skills/quests complete，skills 是数组、SP 为整数，capability 含 `pet_transfer/pet_ids`。没有直接调用预览/确认方法或篡改 `storageUI.world` 冒充服务器结果。

## 有限完整场景

- 正常面板打开、选择管理员、读取目录、切宠物 tab；variant1/等级1无需复活，预览一只与取消不发 POST，没有数量输入。
- 口袋 0..5 六只合成宠物；槽5存到空库0，F80701示例外层0、内嵌原文仍1:5。pending及仅目的证据均锁住；伪终态但缺源证据也不解锁。合成 owner91投影加双证收据后才终态，不凭F80701捏造真正storage2详情。
- 必须实际点击新08、查看详情03；严格审计 expected 完整摘要及所有当前 metadata，保留raw53/raw54。独立合成F80708记录为storage2/0；取回到首空口袋5，完整expected_source仅取当前详情原文/hash，单证继续锁、双证终态解锁。
- 单独一次原拒绝6展示其宽范围原因；当前记录与原文不变。后续合成快照中本标签A终态拒绝与另一标签B pending同时出现（无资产移动，因此两者来源一致），验证B保持共享锁、迟A及旧epoch不改B、B终态释放；更精细竞争沿已存在JS专项，不搬全量矩阵。
- 发送后本地折叠零POST且不丢pending；显式关闭仅close请求，内容隐藏但锁保留；unconfirmed仍锁；phase清除旧交互上下文且不重发。

本 runner 中 F807/91/67 是**明确标注的合成公共投影/记录示例**，不是网关 parser或真实网络收包证据；真实服务器双域、移动、重登/单证恢复及SQL保存仍由主任务独占验收。没有假称全宠物类型、Windows原版视觉或真实经济成功。

## 归档与检查

报告明确 `actual_browser`（只有实际启动成功后才true）、`actual_game_server=false`、`synthetic_authority=true`。每次记录起止GitHEAD、工作树状态、关键文件起止SHA、全部实际静态HTTP响应body与磁盘SHA对应、合成fixture/source副本、snapshot/SSE输入、POST正文与唯一request_id审计、逐场景截图及SHA、页面/console/传输错误、最终合成状态。失败截图及失败trace同样写入fresh目录；finally关闭浏览器、Playwright和静态server，记录socket关闭及线程结束，清理不完整不得pass。报告不记录headers、token或真实凭据。没有启动真实游戏服务，明确标记该项false。

已实际完成（无socket/Chrome）：

- Python `compile` / AST语法检查及25段静态JS（GUARD、SETUP、evaluate和断言）的 `node --check`。
- `python3 -B tests/browser/test_storage_pet_offline.py --help`。
- `python3 -B tests/browser/test_storage_pet_offline.py --check-fixtures`：120B、外/内地址、variant1、92..99不丢失、summary字段独立、口袋0..5结构；另以Python audit hook禁止socket创建/bind/connect与子进程启动，检查通过。
- `git diff --check`。

未运行浏览器、全套测试或重启旧研究；以上只证明准备脚本语法/fixture结构，不宣称页面流程通过。子任务commit后停止，由主任务实际验收。

## 里程碑清理

遵循每个验收里程碑统一整理分支/worktree的协作要求。此树没有Chrome、服务、var证据或缓存产物。主任务核查停止使用、成果实际集成（cherry-pick须核补丁等价/集成记录）、无独有未保存成果后可清理本临时树/分支；实际运行的fresh var证据及可复现材料必须先归档。保留活跃/未验收任务、用户分支、main与当前主集成，不改历史、不推送。子任务不自行删除。
