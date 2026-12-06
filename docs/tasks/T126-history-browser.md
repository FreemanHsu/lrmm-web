# T126 恢复历史实际离线 Chrome 验证

状态：完成，OFFLINE / SYNTHETIC；不构成实服拆合、真实83/85、SQL保存或原版Windows验收。

## 文件与范围

- 仅修改 `tests/browser/test_inventory_transfer_browser.py` 和本任务单；未提交、未改归档或公共状态文件。
- 在原 T111 随机 loopback 静态服务器与网络拦截基础上新增 T126；`SOURCES` 加入 `gateway/inventory_history.py`。
- 实际运行等待 T124 UI 与 root backend 明确冻结；证据在 `var/t126-history-browser/chrome-01/`。

## 场景与结果

1. 原 epoch120 的 unconfirmed 拆1记录，经自动恢复到 epoch121；新快照18×985、79×1，`inventory_operation=null`。ready、宠物完整、技能完整三个屏障逐项检查；未完整不显示已同步历史，完整后 DOM 明确显示“此前操作未完整确认；当前背包已重新同步，请核对后重新选择”及“不表示操作成功”。历史没有flight/锁/选择，不发请求。
2. 同 epoch 快照刷新保留历史；创建全新真实 `InventoryTransferUI` 控制器绑定现有真实 DOM、仅从快照 hydrate，恢复同一历史。此为模拟新页面控制器 hydrate，未宣称浏览器 reload/navigation。
3. 通过真实DOM选择79→18合1再本地取消，请求数和资产均不变，历史仍在。
4. 新明确选择并确认后仅新增一个 mock transfer，精确请求体使用当前epoch、新UUID、79×1和18×985；pending与新confirmed receipt优先显示，旧 `inventory_previous.operation.status` 持续为unconfirmed，UI和gameplay两处历史均未倒填。
5. offline phase 经真实 LiveConnection/root 分发调用clear，历史清空、选择禁用。
6. 17个坏历史案例（空/数组/缺字段/多字段、bool/string/当前或未来epoch、false prior_session、pending/confirmed/rejected、错operation epoch、HTML request ID、bool槽、全量拆分、错误item）均不显示历史、不解析HTML、不锁操作、不增加请求。
7. 原T111拆合、局部结果、晚到HTTP、旧epoch、共享动作门禁等场景仍通过。

## 验证与证据

- AST解析、纯fixture不变量与history源码覆盖：PASS。
- `node tests/js/test_inventory_transfer_ui.js`：36 groups PASS。
- 实际命令：`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tests/browser/test_inventory_transfer_browser.py --output var/t126-history-browser/chrome-01`。
- Chrome `159.0.8154.58`，静态origin `http://127.0.0.1:52453`，报告status `passed`；15条步骤、13张截图。人工看过新增10–13截图，文案与禁用状态符合断言。
- `api_requests=0`、`blocked_requests=[]`、`api_network_attempts=[]`、`websocket_attempts=[]`、`pageerrors=[]`。post/refresh只记录，绝不接触18800、游戏服务器、SQL或凭据。
- 起止HEAD `3324f24d6680dd979b3efb7a58caedfb0eb0f153` 一致；全部受测源码SHA256起止一致。证据报告保存完整哈希，未以当前工作区变化覆盖历史证据。
- 系统python缺Playwright，改用现有`.venv`；首次sandbox运行在随机loopback bind即EPERM，保留 `var/t126-history-browser/report.json` 失败记录（未启动Chrome、无网络操作）。自动审核批准限界提权后成功运行，成功报告在独立新目录 `chrome-01`。
- `git diff --check -- tests/browser/test_inventory_transfer_browser.py docs/tasks/T126-history-browser.md`：PASS。

## Backend只读审查

读过 `inventory_history.py`、`standalone.py` 起点/终点/恢复接线及现有7个history集成测试，未发现重大归属或清理缺陷：角色name+slot绑定，未知/变化所属清空；手动login起点及logout清空；恢复历史独立于当前operation与request缓存；自动恢复/切图前保留终态，恢复快照深拷贝且不产生重发。此为限定静态审查，未独立运行实服，也未修改backend。

## root验收
逐段审查新增浏览器检查，读取实际report，目视第10张恢复提示截图。13截图/17坏历史/API与WS0/源稳定通过，已归档docs/evidence/t126-history-browser；初次sandbox bind失败单独保留。仅离线synthetic，实服历史提示另由T128负责。
