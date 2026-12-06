# T158：真实选角验收工具准备

状态：工具与离线守卫测试已准备，等待 root 审查、冻结提交、核实加载源码和登记独占操作权。**没有运行真实 Chrome，没有 HTTP/config、游戏或 SQL 操作；不构成选角实服通过。** 本任务从 0c491d3 与 T156/T157/root 接线工作树读取接口，仅修改本任务三个文件，不提交。

## 文件与离线验证

- `tests/browser/test_character_selection_live.py`：导入不启动浏览器、不请求网络、不读取配置；执行必须完整 opt-in。
- `tests/unit/test_character_selection_live_harness.py`：15 项独立离线测试，含模拟已有会话的第一请求拒绝与零清理/零浏览器证明。
- 复用 `tests/browser/test_owner_pet_live.py` 的严格公共资产投影、稳定字段、原始 pet origin 内存校验、重定向拒绝、异常脱敏和输出路径守卫；未改动该 helper。

已执行：`python3 -m unittest discover -s tests/unit -p '*live_harness.py' -v`，28 项通过（T158 15 项 + 既有 T142 13 项）。覆盖请求阶段/精确 body、布尔冒充整数拒绝、固定 origin、远程/WebSocket/查询/未知路由拒绝、等待阶段/目标/认证0/重试拒绝、Manager/Zone opcode、完整关闭、名字与秘密脱敏、源码/提交漂移、输出不覆盖与符号链接逃逸、T154稳定资产保护。没有进行真实验收或默认大范围重跑。

## 运行门禁

固定 origin 为 `http://127.0.0.1:18800`，无可替换主机参数。必须同时提供 `--exclusive-root-lease`、`--allow-selection-login`、`--loaded-source-digest` 与不存在的仓库 `var` 子目录 `--output`。离线 `--print-source-digest` 不接受任何执行参数，不触发 Git 子进程或 HTTP。

摘要覆盖 `gateway/*.py`、`web/*.js`、`web/index.html`、本工具、实际导入的 owner-pet helper、历史 T154 资产报告。启动及结束保留 commit 和逐文件 SHA256，必须一致；每次浏览器 POST 前再次检查。磁盘摘要不能证明正在运行的网关已加载该版本，root 必须在未来执行前核实并明确提供 digest。当前工作树仍由 root 集成，不在本文写入会立即过期的冻结摘要。

输出只创建全新目录，不覆盖历史证据。第一条网络请求为无代理/无重定向的 GET state；必须 standalone/offline/ready=false/connected=false，否则不启动 Chrome、不 POST、不清理已有连接。每轮登录派发前再次核前置 epoch 和原始 retry。任何新增 retry 都失败，不能把 auth0 当作允许结果或通过重复跑到成功掩盖拒绝。

## 未来受审真实流程

1. 实际 Chrome 的 `#character-login` 登录，严格 body `{select_character:true}`。等待同一 Manager 的 `state.character_selection.status=waiting`。必须恰一角色：原槽0、arlen1707、type0、level200；任何列表差异停止，不选其他角色。
2. 原生普通 `page.reload()` 后点击 `#live-refresh`，只 GET config/state/events 恢复完全相同 epoch/selection_id；不得隐式 login。等待时 public world 必须 null、latest 为空、ready=false、无 Zone 连接或通信。
3. 点击实际 `window.characterSelectionUI.cancelButton`。按 root 最新上下文保护接口，POST `/api/characters/cancel` 严格 `{epoch,selection_id}`；要求 offline、零06/Zone、完整关闭摘要包含 login/manager。
4. 第二次明确点击选角登录，获得新 epoch/id。分别发送旧选择与旧取消，各必须409；当前 waiting身份不变、仍零06/Zone。两次拒绝仅保留状态码，不保存响应体或敏感 headers。
5. 在实际面板用原生 radio 选择唯一目标槽0，再点击实际 `ui.confirmButton`。提交严格 `{epoch,selection_id,slot,name}`，同一当前 Manager 只能一次06；不得默认选择或重发。
6. 等待实际正常入图/完整 pets 与 skills 屏障，并核每轮 Manager00/02的发送与接收各一次、无03/04/05；只有正常选角轮06发送与接收各一次，Zone游戏 TX 仅64/69各一次。复用 helper 允许无游戏 opcode 的 None 传输心跳，不把心跳当作游戏操作。
7. 公开稳定资产与静态 `docs/evidence/t154-normal-login-live-02/report.json` 的 first_live 对账，固定摘要 `58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4`。保持8宠、31物品、gold与稳定属性；HP/MP、status、duration、generation及原始记录变化按既有 helper 定义不作资产消费判断。历史 SQL/serial 并未重新查询。
8. 只打开实际本地宠物详情，截局部 pet 面板；正常 `#live-disconnect` POST logout `{}`。最终必须 offline、retry仍为初态，并有本轮 `state.transport.last_close={epoch,complete:true,roles:[login,manager,zone]}`，再核源码/commit不变。

正常 POST 顺序严格为 login → cancel → login → stale select → stale cancel → select → logout。GET 仅实际本机静态资源与 config/state/events；其余 API、其他 HTTP method、URL query/fragment/凭据、远程目标和所有 WebSocket 均拦截。页面没有合成状态/游戏事件，按钮走实际 DOM 点击。没有角色创建、删除、模板03、移动、战斗、宠物管理、资产交易或故障注入。

## 证据与失败边界

报告仅白名单摘要：角色只保留slot/type/level，名称仅目标arlen1707；不记录其他角色名称、原始02、未初始化尾、认证包、ticket、token、配置、完整URL、HTTP body或浏览器trace。异常默认只存类型，只有工具自有固定错误可保存消息。选角截图前再次严格核唯一目标；只截选角面板与真实宠物详情，绝不截配置/全页/认证状态。

按 T142 方式，在本工具已转发 login 的条件下，失败清理可独立于 Chrome 使用固定 loopback config/token（仅内存）与普通logout。额外在清理前/派发前核自有 epoch/retry，**身份已换代或retry漂移时不抢占、不盲目退出可能由用户替换的会话**，报告 cleanup withheld 并交 root 处置。此时不会报告通过或已完整关闭。不会为了清理恢复成功而再次登录。`last_close.complete=false` 也必须失败，不能用 public offline 冒充完整关闭。

root审查并冻结后，先单独运行离线 `--print-source-digest`，核所加载网关源码与摘要一致，再在独占操作权下提供全部执行参数与全新输出目录；这属于后续明确实服执行，本次未做。

## root执行与验收（2026-12-07）
代码冻结6bfbd65ab72dfdcb01676218d51d2bd232ab2c4a，T161独审无阻断；核旧自有网关offline7及来源后重启，20959/父20953/session38865加载本版，源摘要206130063028bb8485413c7679843d83908b28ed5352fb78e23740bb96f50daf。root独占自有角色按上述工具执行一次，无注入/模拟。Chrome159.0.8154.58，实际报告与3张截图归档docs/evidence/t158-character-selection-live-01。
结果PASS：offline0→selecting1→reload/GET attach同身份→cancel/offline2→selecting3→旧select409/旧cancel409→选中online3→正常logout/offline4，全程retry0。等待轮06/Zone均0，确认轮06收发各1，Zone TX仅64/69；8宠/31items/gold与T154稳定摘要一致。两次last_close分别epoch1/3、complete=true、roles正确。起止HEAD与64源文件hash稳定，root重新计算全部匹配并目视3截图（两个1246×196完整选角面板、1280×629宠物面板）。无错误、无创建/购买/消费/SQL。唯一操作权已释放，自有HTTP保留offline4供使用。
这次通过只覆盖上述流程。多角色、长时等待、实服选角期间断网/自动恢复、Windows原选角视觉、创建与SQL持久化均未因本报告变为通过；T154结果0根因也不因本次零retry而关闭。
