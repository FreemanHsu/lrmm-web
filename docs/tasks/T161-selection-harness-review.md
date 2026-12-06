# T161：选角实服验收工具独立离线复核

结论：**在 root 独占操作、冻结并核实实际加载源码的前提下，未发现阻断 T158 工具执行的源码问题。此结论仅是工具离线复核，不是实服验收通过。** 复核日期：2026-12-07。输入为 root 指定的 `0c491d3` 基线加当前 T156–T160/root 未提交工作树；没有建立新提交。

本任务只新增本记录。没有调用真实验收 main、HTTP/config、网络、Chrome、游戏、SQL、服务进程控制或原客户端/服务端源码。额外失败分支检查调用的是完全替换网络、浏览器和提交读取的内存模拟 main；不提供真实执行证据。

## 受审源码身份

T158 `hashes()` 覆盖的 64 个文件集合，经其 `digest()` 算法得到：

`206130063028bb8485413c7679843d83908b28ed5352fb78e23740bb96f50daf`

该集合包括 `gateway/*.py`、`web/*.js`、`web/index.html`、T158 工具、实际导入的 T142 helper、T154 静态报告。以下为本次读取的重要文件原始字节 SHA256；测试及文档额外列出，不声称均属于执行摘要集合。

| 文件 | SHA256 |
| --- | --- |
| `tests/browser/test_character_selection_live.py` | `f6d439e9bce51f093eb69f5265c96ded6986582d67159397f48f9b3877f6709d` |
| `tests/browser/test_owner_pet_live.py` | `d3298c57bcf6e5473ae21527f9539dbca013d930495c6d6ae01ce616653dab0e` |
| `tests/unit/test_character_selection_live_harness.py` | `93d04664c5e1ae27d32b2528502c422196e84eeafbe068ad8e2617aab7aea3b7` |
| `tests/unit/test_owner_pet_live_harness.py` | `d4f12e3d824859c3a0ef58fe0738d0b615c82fb1e18643f765bb51d9766054a9` |
| `gateway/standalone.py` | `2954a9507e0fac343524530244596542adffe255a3a1114b85fb29fd41f3e40c` |
| `gateway/client.py` | `cf7b601860a0403cd3b76ac05a50b3e2523e13dddae3882233413ce41dc7fcc5` |
| `gateway/character_selection_session.py` | `bdec6a2d93b8290a7689613c0d14635571fbc2faa83d98e7bcf58a82bc42698e` |
| `gateway/bridge.py` | `8359a3e1a75256871a5fab7406dfd33042207da38084018c31887a8dad7757ad` |
| `web/character-selection-ui.js` | `f25abb9be93d641a466ae87de2bee6eba368cad9033e4fb786b6ba7ad7ee3e68` |
| `web/live-connection.js` | `515ffa11933ba95adcb68ca94c2038b8148b25be2b5b50433058716355585b47` |
| `web/world-player.js` | `6773b23788a99db7dd21763f409218b92c46c4ced927a3c91ba84474d2448fa3` |
| `web/index.html` | `5a9f2e0f7705b603eff457927113234bf3416b87cdf8166c95adb741acc50b54` |
| `docs/tasks/T158-character-selection-live.md` | `a73ca6e3feb024892db3d4a5d3b737ba908bf60086a1ad518270fc53bf46e60b` |
| `docs/CONTRACTS.md` | `833a864903a64e6d6aec7b080b8e9ec92da991da5e1ebeaef1b21ae82b3c69ea` |
| `docs/evidence/t154-normal-login-live-02/report.json` | `c1798b6b03131275d8b332c0a5230cc34004ebf0c0dd3969aaf8bff9b8bbfd59` |

冻结后的 commit 和执行摘要仍由 root 重新采集、核对。磁盘摘要不能证明运行中的 Python 已加载该版本，也不验证 Chrome 可执行文件身份；不能直接把本表当作加载证明。

## 固定 loopback 与首次 offline 检查

通过。origin 从受指纹保护的 helper 固定为 `http://127.0.0.1:18800`，没有主机替换参数。urllib 禁用代理和重定向；浏览器按精确 scheme/netloc/path/method 白名单过滤，拒绝凭据、query、fragment、远程地址、未知 API 和 WebSocket，阻止 service worker。

首次网络动作是 GET `/api/state`，严格要求 standalone/offline、connected=false、ready=false、整数 epoch。已有连接时只记录白名单投影，未取得 owned，不启动浏览器、不 POST、不清理。每轮 login 派发前重复核实 offline、下一 epoch 和初始 retry。四个 opt-in 缺失或 digest 不匹配，在建 HTTP opener 之前拒绝。

## POST 阶段与 body 白名单检查

通过。正常顺序严格为 login → cancel → login → stale select → stale cancel → select → logout。

- 两次 login 仅各自阶段允许、必须未 owned，body 精确 `{select_character:true}`。
- 首次 cancel 仅当前 `{epoch,selection_id}`；旧 cancel 仅首轮同一精确身份。
- 两次 select 仅各自精确 `{epoch,selection_id,slot:0,name:'arlen1707'}`，拒绝额外字段、布尔整数和任意角色。
- 正常 logout 只在末尾阶段、已 owned 时允许 `{}`；失败清理有独立固定 URL 的单次 `{}` 路径。
- 每个浏览器 POST 派发前检查源码/HEAD、重复阶段请求和当前 owned epoch/retry；选择/取消另外要求 authoritative waiting 状态。请求报告只保存路径/阶段，不保存 body 或 token。

当前 `/api/characters/cancel` 在 `request_lock` 内验证 lobby 身份再正常 logout；旧 select/cancel 的 ValueError 由 HTTP 层映射为 409。工具分别要求两次实际 409，再核当前 waiting 身份、零06和零 Zone，不接受仅 HTTP 失败而会话已变化。

## Manager、Zone 与稳定资产检查

通过。每轮要求 Manager00/02 的 send/receive 各一次；等待/取消轮零06及任何 Zone 活动。正常选择轮06 send/receive 各一次；所有 Manager send 限于00/02/06，03/04/05的 send/receive 均必须零。已知09接收由 client 严格解析、有界消费，选择完成保留原接收任务继续等06。

入图后 Zone 游戏 TX 仅64/69各一次，允许无 opcode 的传输心跳；要求唯一 Zone 连接、认证结果1/2、完整 pets/skills 屏障、选角状态清除。仅点击实际本地宠物详情，不调用游戏意图。稳定字段与历史 T154 的 `first_live` 对账，保护8宠、物品槽/数量/属性和 gold。该稳定摘要是 `58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4`，与上表原始报告文件 hash 含义不同。自然 HP/MP、status、duration、generation、origin 变化按 helper 定义排除；未重新证明 SQL/serial。

## 关闭摘要与失败清理检查

通过。正常 cancel/logout 要求 offline、epoch精确加1、`last_close.epoch` 对应本轮、`complete=true`；角色集合必须分别为 login/manager 和 login/manager/zone。摘要源于本轮 client.close 返回后的 `_close_wait_incomplete` 标志，不只看 public offline。

失败清理仅在本工具已转发 login 后进入；浏览器失效不妨碍独立 urllib 读取自有状态。epoch/retry/mode 丢失时停止，不获取 config、不发 logout、不重新 login。仍属自有上下文时取得内存 token，派发前再次核身份，POST logout 后要求 offline、epoch和 complete 关闭摘要。关闭不完整保持 failed。

剩余边界：清理前 GET 与普通 `/api/logout {}` 不是服务端原子条件操作，因此 **root 的真实独占操作权仍是必要前提**；本工具不能建立跨操作者锁。检测到替代会话时不会主动接管，但不能承诺抵御其他操作者在最后一次状态检查之后并发换代。若失败分支已观察到 offline，工具只记录 `ended_offline=true`，原验收仍 failed；这个字段自身不代表本轮完整关闭，须读 `closed_sessions`/`last_close` 与失败原因。

## 脱敏、输出与源漂移检查

通过。复用白名单资产投影，原始宠物记录仅在内存校验；选角只保留 slot/type/level，名称仅允许目标名字。原始02、认证包、ticket/token、配置、完整URL、请求/响应 body、其他角色名不进报告。外部异常仅保留类型；固定 HarnessFailure 才保留工具自有消息。截图限经目标检查后的选择面板和宠物详情，不截图配置/整页。

输出必须为仓库 var 下不存在的子目录，拒绝覆盖、根目录和符号链接逃逸。起止保存逐文件 SHA256 和 HEAD，每次浏览器 POST 前复验；任何最终变化导致 failed。清理路径故意独立于源码漂移以释放尚可确认的自有连接，不能以清理成功将原验收改为 passed。

## 真实流程可执行性检查

静态接线未发现不匹配：`#character-login` 调用真实 `live.connect({selectCharacter:true})`；普通 reload 后 `#live-refresh` 调用只读 attach，重新 GET config/state/SSE；UI 的 cancelButton/confirmButton 使用 ElementHandle 原生点击，radio 使用原生 check；取消 body 与新 API 一致。面板等待检查实际 visible/valid/epoch/selection_id 和默认禁用 confirm，无合成状态或游戏事件。每个登录/恢复阶段最终要求实际 SSE GET 和 200。

这只是源码层面的可执行性判断。Chrome 启动、路由事件实际时序、SSE、实服角色列表/认证/入图、清理与资产对账仍须 root 按冻结版本实际执行；本任务不运行 main live，也不代替 T160 的离线 Chrome 检查。

## 本次离线验证

执行 `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p '*live_harness.py' -v`：**28/28通过**，其中 T158 15项、T142 13项。未重跑默认大范围测试；root 先前941项 Python 通过属于输入背景，不归本任务再次验证，也不属于实服证据。

额外执行5个一次性内存失败分支检查：自有会话正常清理、替代epoch、retry漂移、替代mode、complete=false。模拟 browser/context/page、HTTP opener、commit/source摘要；真实 socket 和 subprocess.check_output 被拒绝桩拦截。模拟 page 在 guard 转发 login 后抛出含 SECRET 的外部异常；为了直接进入该检查点，仅在模拟中设置闭包 stage，不宣称证明真实 DOM 调度。5/5通过：正常自有上下文仅 GET config + POST logout 一次；三种身份丢失零 config/零 POST；incomplete关闭不报结束成功；所有报告无 SECRET，最终均保留 failed。临时报告仅在自动删除的临时目录中。

root 可将本离线复核纳入冻结前依据。任何受审执行源码变化须核对差异并更新摘要；实际执行后的报告、两次409、两轮关闭、选角06/Zone计数和稳定资产结果，才可用于后续实服验收结论。
