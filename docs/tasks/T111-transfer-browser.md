# T111 · 实际 Chrome 离线拆分／合并整合验收

状态：2026-12-07 完成，**OFFLINE / SYNTHETIC**，不是实服拆合验收。基线 HEAD `5b312f5d0c0681d4537520460ca00424abdfbe71` 加 root/T105/T106 当前未提交实现。仅写本任务单、`tests/browser/test_inventory_transfer_browser.py` 与 `var/t111-inventory-transfer-browser/`，无应用改动或 git 提交。

读取 CURRENT、CONTRACTS、T105/T106/T108，复用 `test_skills_browser.snapshot()` 的历史非认证 66/68/4A/46 解析种子；背包、HP/MP、金币、技能、掉落和连接世代显式合成。真实 Chrome 加载当前 index、world-player、gameplay-ui、inventory-transfer-ui。所有事件经实际 `LiveConnection.event` → 根事件分发 → GameplayUI/InventoryTransferUI；快照经实际 `LiveConnection.sync`。未直接用组件事件代替根接线。

## 可复跑命令与隔离

```sh
.venv/bin/python -B tests/browser/test_inventory_transfer_browser.py \
  --output var/t111-inventory-transfer-browser/new-run
```

脚本 import 惰性，必须显式指定新的 `var/` 子目录；既有目录拒绝覆盖。自建 `127.0.0.1:0` 静态服务器，断言不是18800，只服务web资源。Chrome route仅放行该新origin的非API GET；全部API、外部地址和WebSocket阻止，service worker禁用。实际 `live.post` 与 `live.refresh` 替换为页面内合成记录器，从不访问HTTP。脚本正常或失败均清理自有Chrome/静态server并保存report；不连接真实网关、账号、游戏、console、SQL，不发真实83或购买。

最终通过证据：`var/t111-inventory-transfer-browser/attempt-04/report.json`（root修复稳定后最终复跑）。Chrome `159.0.8154.58`，随机静态origin `http://127.0.0.1:60812`，44个静态GET，11组步骤，8次**mock transfer**记录，2次**mock refresh**，9张带 OFFLINE/SYNTHETIC 标记截图。pageerrors、blocked_requests、api_network_attempts、websocket_attempts均0。开始／结束HEAD相同，20个源码及fixture SHA-256稳定（完整表在report）。

## 通过范围

- 实际下拉框、输入框、确认／取消按钮：初始数量空；0、01、1e1、1.5、-1、拆整堆10无效。预览明确源18×10 → 7、目标20×0 → 3、总数10不变；取消0 mock命令、0真实83。
- 拆3仅一次精确`/api/inventory/transfer` body，UUID、epoch、source/target/count、完整expected_source及null expected_target；无乐观库存、HP/MP、金币或宠物改动。
- **首个服务器operation前**，原已启用的使用药水、整堆移动、取消库存选择、拾取、停止攻击、选择自疗、施放自疗7个按钮立即禁用；`worldPreview.command`返回pending/空path，角色模拟状态和pending集合不变，未新增move命令。
- 单个parsed85形状inventory_delta仅投影源7，操作仍pending；第二个投影目标3后仍pending；inventory_operation confirmed才显示确认。迟到HTTP unknown不降级、不refresh，双槽总数10。
- 反向合并源20×3全部进入18×7，body包含完整现有记录；源缺席、目标10、HP不变，仅transfer路径。满80槽仍允许18×10合并19×4，权威事件后79槽／目标14。
- serverRejected中的`<img ...>`保持字面文字，真实DOM未创建img；解锁、资产不变。
- 同epoch快照缺少inventory_operation时保留HTTP归属；迟到明确拒绝解锁且0 refresh，迟到unknown仅1 mock refresh并保留锁，不重发。另测立即unknown同样仅1 refresh。
- 老epoch、老generation、valid=false流回调、老generation sync均不改资产或界面。phase清空世界／选择，未就绪delta不投影；新epoch snapshot不重放。已发送请求被新epoch替换后，旧HTTP unknown不能刷新或恢复旧操作。

## 过程与限制

attempt-01在沙箱内绑定自有随机loopback端口被系统拒绝，未启动Chrome；随后使用获准的提升权限离线运行。attempt-02各核心步骤通过，最后额外旧epoch HTTP用例因测试表达式返回reject函数而被Playwright自动调用，导致断言失败；修复为不返回函数的箭头块。无应用缺陷据此报告，失败证据保留。attempt-03全通过。`--help`及`git diff --check`通过；目视检查选择、确认、字面拒绝、unknown截图，标记清晰且数量／状态可读。

未覆盖真实EventSource传输、网关/服务端拆合因果、原Windows视觉、真实双85、serial/存档一致性、多浏览器或移动端；截图与mock数量不能充当实服证据。未对实际攻击按钮准备可攻击怪物基线，已验证上述7个共享动作门禁及移动阻止。静态观察背包slot按钮本身仍可选择，执行动作按钮在transfer本地flight期间保持禁用；此次没有扩大接线范围。

最终attempt-04 UTC：`2026-12-06T18:19:35.015518+00:00` 至 `2026-12-06T18:19:38.026192+00:00`，全11组通过、源码开始/结束稳定，0 page/API/WS/external错误；已验证新输出目录保护且所有自有进程退出。最终记录含root稳定后的standalone；不覆盖attempt-03历史证据。

| 最终源文件 | SHA-256 |
|---|---|
| `tests/browser/test_inventory_transfer_browser.py` | `d69138f41dd760386b4e73f0ce01135b735c3174794e53b9430525e57d6e5aa4` |
| `gateway/standalone.py` | `cd1e1c130b75b6350b83f8ad51592fd2eb12042998523643552c512d5fb55497` |
| `web/index.html` | `42f75b72f74125b8dd804858066282fa2c0b3d12c1a5340b9c17b83f9703aa1d` |
| `web/world-player.js` | `bd92143cc21b8ca6f726093936c94f1d393c93932ea5afcf51adfd8778bf0750` |
| `web/gameplay-ui.js` | `8503e65d718bc7b5381d0e0a677801e7dae202908ba2e5179576376c93713b22` |
| `web/inventory-transfer-ui.js` | `7e59ab80f6405456c8765f5b076c001aa5bd0d4c1513c498969cc0f05f61e0d6` |
