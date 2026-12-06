# T175 · 同 Manager 创建准备真实 Chrome 验收工具

2026-12-07，基线 `5266a31b134f5f16d059a8f136de9ad6eaeadecc`。本任务交付的是**待 root 审查与冻结的工具**；没有执行 live main，没有访问 HTTP/config、Chrome、游戏、SQL、原资料或控制现有服务。没有角色创建、模板实服验收通过或原 Windows 流程一致性结论。仅新增本任务单及两个测试文件，没有提交。

- `tests/browser/test_character_creation_prepare_live.py`：显式 opt-in 的真实正常 DOM 流程、严格请求门禁及脱敏报告。
- `tests/unit/test_creation_prepare_live_harness.py`：完全 mock 的请求/状态/异常/关闭守卫测试。

## 固定执行边界

工具固定 `http://127.0.0.1:18800`，没有地址、账号或角色替换参数。只接受原角色 `arlen1707 / slot0 / type0 / level200`；完整原02公开列表在内存保存并在03前后、缓存刷新、各准备步骤及最终选择前精确比较。slot1 必须来自同一列表的空槽；不把历史 SQL 预检当作新建授权。

必须同时提供 `--exclusive-root-lease`、`--allow-template-preparation`、`--loaded-source-digest` 和仓库 `var` 下不存在的新输出目录。缺任意参数或摘要不符，在建立 HTTP opener 前拒绝。root 必须自行核实运行网关确实加载冻结源码；磁盘 SHA 和该参数不能自行证明内存加载版本，也不是跨操作者互斥锁。

离线摘要模式可由 root 审查后单独调用：

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tests/browser/test_character_creation_prepare_live.py --print-source-digest
```

root 独占并验证加载版本后才可运行以下形式；这里只给调用模板，未执行：

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tests/browser/test_character_creation_prepare_live.py \
  --exclusive-root-lease --allow-template-preparation \
  --loaded-source-digest '<root核实的冻结摘要>' \
  --output var/t175-creation-prepare-live-NN
```

目录拒绝覆盖、根目录和符号链接逃逸。源摘要包含所有 `gateway/*.py`、顶层 `web/*.js/css`、`web/index.html`、本工具、实际导入的 T158/T142 helper、T154 固定报告以及已生成创建预览/名称 policy 目录。起止逐文件 hash 和 HEAD 必须一致；每次正常浏览器 POST 前再次检查。源漂移保留 failed，清理仍仅按自有上下文进行。

## 正常流程与硬断言

1. 第一次网络访问仅固定 loopback GET `/api/state`，要求 standalone/offline、connected=false、ready=false、整数 epoch/retry。已有会话立即失败，不启动 Chrome、不登录、不清理他人连接。
2. 实际正常 index 初始化后点击 `#character-login`，POST 精确 `{select_character:true}`。同 Manager00/02 收发分别一次、明确认证结果1/2、没有 world/latest、06与所有 Zone 活动为零；原完整角色列表只有目标。实际选择面板无默认角色，创建面板无默认空槽，slot0禁止准备。
3. 实际 radio 选择空slot1，再点“准备创建角色”。仅一次 POST `/api/characters/templates`，body 严格 `{epoch,selection_id}`；同 Manager03收发各一次。实际响应投影必须四行按type0..3顺序，各 `str/dex/aim/luck=4`、`points=5`，字段集合精确，拒绝额外/未赋值尾或布尔整数，不取 fallback 模板。
4. 记录03前后09数量，不要求09一定到达或固定跨线程顺序。允许的 Manager receive 只00/02/03/06、严格09及空传输包；09总数最多64、不得回退。`gateway/client.py` 唯一 reader、转移既有 read 到06等待以及 `gateway/manager_notifications.py` 的严格解析均纳入源指纹。报告只保留数量和 parser 文件名，不输出原通知、原03或未赋值尾；这些计数本身不证明完整公会序列。
5. 页面 reload 后仅用实际“同步当前连接”执行 GET config/state/events，恢复同 epoch/id、同完整列表及 ready模板；无隐式 login。重新明确选slot1并准备，必须直接用页面缓存，不发第二次模板 API/03。两次阶段均要求实际 SSE GET 和200。
6. 通过原生 select 实际选四类型和12外观。逐项检查草稿重置为真实4/5模板、名称清空，PNG来自已生成 manifest，输出 hash一致、自然尺寸/显示尺寸相同、完整在父容器内、pixelated且无资源错误。没有假状态、hook、替换 onTemplates/post 或组件方法调用。
7. 实际加减按钮先验证基线减号禁用、一次加减还原；再分配五点得到 `str6/dex5/aim5/luck5`，剩余0、所有加号禁用。仅填写固定本地候选 `1707120701`，格式合法，但未查询重名、未保留名称、未提交。生产 `onCreate` 必须 undefined，submit始终disabled，operation/createFlight为空；没有尝试调用创建函数或05。
8. 实际“返回角色选择”仅清本地草稿和空槽选择；同列表和Manager02计数不变。**不声称复刻原02取消刷新。** 然后明确选原slot0并点击实际“进入游戏”。POST select精确绑定当前epoch/id/slot0/name；同 Manager06收发各一次；全程 Manager00/02/03/06各收发一次，无04/05。
9. 入图仅唯一 Zone，游戏TX仅64/69各一次，允许无opcode的传输心跳；完整8宠和skills屏障。公开稳定资产严格对账 T154 `first_live`，固定摘要 `58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4`；保护8宠、31item、gold及helper稳定字段。自然HP/MP/status/duration/generation等按已有helper排除，不是当前SQL或serial再证明。
10. 只点本地宠物详情，无游戏管理意图。退出前再次核完整保护资产与计数，再正常 `#live-disconnect` POST `{}`。要求offline、epoch恰好+1、retry不变，`last_close.epoch`对应本轮、`complete=true`、roles精确login/manager/zone。最终源稳定、无错误才可passed。

## 请求、输出与失败清理

浏览器POST顺序只能 `login → characters/templates → characters/select → logout`，每个path仅一次。其他POST（包括create/delete/cancel/move/fault/purchase）全部拒绝。GET仅已有本地静态白名单及 config/state/events；未知API、远程、凭据URL、query/fragment、非http地址及所有WebSocket均拒绝；service worker禁用，urllib禁代理/跳转。禁止主动retry、故障注入、移动、战斗、交易、消费。

截图仅固定目标选角面板、真实创建准备面板（空名或唯一固定未提交候选）及pet局部；不截整页、配置或认证。报告保存白名单状态/计数/模板/预览几何、请求path/stage/status与截图hash，不保存请求body、完整URL、config/token、原始02/03/09、opaque尾或其他角色名。外部异常只记类型，工具自有固定异常才保留消息。失败不会覆盖或删除报告。

工具在转发自己的login前标记owned，HTTP结果不明也纳入失败清理。失败清理独立于Chrome：先GET state，只有仍是本轮epoch/retry/mode才在内存获取token，再紧邻POST前重复核上下文，只尝试一次logout。GET检查和普通logout不是原子操作，所以root独占是必要前提；不能对抗其他操作者恰在两者之间换代。上下文已变则不取config、不POST，保留失败和root_action_required。

若失败时已offline，也必须核本轮epoch+1、同retry、对应last_close.complete=true及合法roles；绝不只看offline就报清理成功。complete=false、关闭摘要缺失、替代epoch/retry均保持失败并交root。正常关闭严格三角色；失败可能发生于认证中，允许本次完整关闭摘要含实际已打开的部分连接。清理成功不会把原失败改为passed。源码漂移、资产/列表差异、retry或任何请求错误均失败，不自动重登、不放宽。

## 离线验证

执行：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_creation_prepare_live_harness.py -v
```

17项通过；随后运行同目录 `-p '*live_harness.py'`，连既有T158/T142共45项全部通过。覆盖inert import、授权参数/摘要、fresh输出、fixed-origin/URL/body/stage白名单、精确四模板及未赋值尾拒绝、原完整列表和认证/epoch/retry/zeroZone、全256 Manager/Zone发送opcode白名单、04/05收发拒绝、源码/HEAD漂移、报告脱敏、清理前后上下文核对、offline但关闭不完整。

还通过真实main中的guard闭包，用完全mock的浏览器和HTTP，在login刚派发后抛外部异常，分别验证自有正常清理、替代epoch、retry漂移、替代mode、complete=false五分支；实际socket和subprocess均阻断，报告无SECRET，所有分支保留failed。此测试不证明真实Chrome调度或正常实服流程。

T175尚待root独立审查、冻结加载与有限实服执行；工具准备和上述mock通过不替代这些步骤。

## root首轮实际失败与修正
冻结f0c75fe/source a59682ff454c5717871e14c67d4c37953d3707c648d588c19c5cdda665c663a7，Chrome真实登录后，工具在waiting验证因漏列认证阶段07失败；未发03/04/05/06，无Zone，cleanup完整login/manager并offline2、retry0。T158所有waiting/online计数已有相同receive7=1；因此修正工具为恰好一次07，并增加真实历史计数回归，不修改网关认证或放宽未知opcode。该计数不证明07正文语义。失败报告保留，后续另轮验收。
