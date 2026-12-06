# T113 · 普通3704真实拆分/合并验收脚本准备

2026-12-07。仅编写与离线纯函数检查，**未运行 main、浏览器或联网验收**；未访问18800、SQL、控制台、配置凭据或 system.dat，未改公共源/缓存，未提交。

交付文件：

- `tests/browser/test_inventory_transfer_live.py`：单入口、显式 opt-in 的真实网页验收脚本。
- `tests/unit/test_inventory_transfer_live_plan.py`：独立纯请求计划和输出过滤检查。
- 本任务单。

已读 README、CURRENT、CONTRACTS、`docs/research/inventory-split-merge.md`、T099购买实服脚本、T111离线Chrome脚本、transfer session/pure模块及前端真实DOM、连接/事件/下线接口。购买脚本仅作审查参考，新脚本不导入或调用购买路径。

## 固定前置：已归档购买后的31物品基线

初始分派的T063历史为30物品=19口袋+11装备、8宠、金币4172224935。root随后完成获批单件806/100GP购买与固定只读SQLafter，明确要求适配31物品。现在固定前置为 arlen1707、111/(176,116)、31物品=20口袋+11装备、普通806槽17×1、普通3704槽18×986、8宠、金币4172224835。槽79必须空，18普通3704全部属性/时效为零；位置必须静止、存活且完整快照/无未决操作。缺任一前置明确失败，绝不整理资产或自动选择替代槽位。

固定只读输入为`docs/evidence/t063-selfheal-live.json`、`docs/evidence/t099-shop-purchase-live.json`、`docs/evidence/t098-shop-purchase-after.json`，均纳入source digest。新纯函数`validate_baseline`验证：T099 passed/真实服务/non-synthetic/唯一购买/源稳定/最终正常offline与正常重登；最后完整资产等于T063原30物品+槽17普通806、8宠不变、金币减100；原30物品稳定字段与购买前相同，新增806全部字段严格匹配。SQLafter必须passed、mode=after、read_only、console_logged_out，前后均offline，完整源码hash起止一致，且`source_sha256_start/end['var/t099-shop-purchase-live-approved/report.json']`等于归档T099文件的实际SHA256，不读取或信任该路径指向的其它文件。SQL的31条物品逐字段投影与live最后记录一致（仅旧duration可自然变化）；8宠投影/原30物品与8宠serial保护结果/金币/新806完整身份也核对。

实时首次完整快照仍需与这些已接受档案的全部可见稳定字段匹配，不能把历史当当前事实。之后每阶段保护全部31物品及8宠；新806每次额外逐字段精确检查（包括duration=0），绝不使用、消耗、移动或忽略。该SQL报告只是购买后基线，不冒称本次拆分合并已获SQL验证。先前30物品交付已被本版本替代，必须重新生成并核实实际加载源digest。

## 精确运行计划

1. root先审查、登记独占游戏操作权，核实实际加载源版本与传入digest一致，初始网关必须offline。脚本不能从磁盘hash自行证明进程已加载版本。
2. 真实Chrome打开正常网页，正常登录；记录实时完整安全资产，核验全部前置。
3. 通过真实`#inventory-transfer-source/target/count`选择18→79、数量1，截图、取消，断言零HTTP转移请求/零83；重新选择后仅点击一次确认。
4. 仅当前request_id的UI与网关均confirmed、同epoch真正pending→两槽85精确before/after→confirmed事件链完整时接受985+1。口袋暂增为21槽，装备11、8宠、金币、3704总量及其它资产保持。
5. 仅已确认操作做一次同ID缓存请求、一次完全相同正文epoch-1请求（须409）、只读刷新；83仍为1。
6. 正常下线、正常重登，完整验证985+1，当前新会话83=0。只在前一步均通过时允许79→18、数量1，重复局部取消验证，再仅点击一次合并确认。
7. 合并需真实双85精确确认，恢复18×986/79空；同ID缓存、旧epoch拒绝和刷新仍不增83；正常下线重登验证全部31物品与稳定字段/8宠/金币，再正常下线。
8. 成功证据应恰为3个正常online会话、各会话83=[1,1,0]，总计2；HTTP transfer为2个新意图+2个缓存+2个旧epoch探针。任何恢复/切图/异常会话不算正常验收。

允许的HTTP POST仅`/api/login`、`/api/logout`及精确普通3704 transfer形状，分阶段一次；其它API、外网、WebSocket均拦截。Zone发送白名单仅heartbeat、64、69、83；不发使用、移动、攻击、购买、宠物管理、resync或fault命令。

## 失败与证据

任何失败停止计划，记录当前安全资产/失败阶段/操作事件/完整非认证packet计数，再通过正常`/api/logout`清理，检查最终offline。清理从不发transfer，不自动重登、不补偿合回。即使split已确认而merge失败，也只能保留实际状态并下线，不能盲目重发。正常logout HTTP结果不明时仅允许最终清理再发正常logout，不重试经济动作。

每个步骤保存全量解析物品字段和全部已解码宠物字段，另存UI真实截图；包含旧物品duration实际值及宠物HP/MP实际值，稳定身份比较仅排除可能自然变化的其它物品duration与宠物HP/MP，两个选定3704记录仍逐字段精确比较。无本地乐观资产改写、无合成事件、无原包/record_hex/raw_hash/认证token/任意异常正文持久化。异常仅固定断言文本或异常类型。正常offline的world为空会明确`assets_available=false`；资产依据紧邻下线前的完整观测，不伪造下线后快照。

不主张SQL或serial验证：68/85不携带serial；普通stack serial可0/重复。正常重登仅验证网页可见持久结果，不能冒称SQL落盘核验、Windows表现或故障恢复通过。

## root后续命令模板（本次未运行）

离线digest选项必须单独使用，不创建目录，不导入Playwright，不访问HTTP：

```sh
python3 -B tests/browser/test_inventory_transfer_live.py --print-source-digest
```

仅在root完成基线适配/审查、源稳定、真实加载核对及独占调度之后：

```sh
.venv/bin/python -B tests/browser/test_inventory_transfer_live.py \
  --execute-transfer-roundtrip \
  --loaded-source-digest '<root核实实际加载版本对应的digest>' \
  --output var/t113-transfer-live-NEW
```

输出必须是仓库var下不存在的新目录。参数禁止缩写，未知参数拒绝；没有任一执行必要参数或digest不符均在网络前拒绝。哈希覆盖全部gateway顶层Python、web顶层JS、index、本脚本及上述三份固定资产证据；每个新意图发送前和结束时重算。完整起止hash写入报告。

## 已执行的离线验证

`python3 -B -m unittest discover -s tests/unit -p test_inventory_transfer_live_plan.py -v`：18项通过。仅惰性导入、读取三份既有安全报告及纯函数，无main/HTTP/浏览器。原10项覆盖两种唯一正文形状、bool/额外字段/错槽错量/属性、禁止路由、一次新意图、合回必须有已确认split、unknown不缓存不补偿、缓存正文精确一致、旧epoch精确减1、输出过滤、稳定身份比较。新增8项覆盖真实归档31物品对账通过、购买真实性/正常退出/重登标志拒绝、SQLafter/只读/console/offline标志拒绝、精确报告hash关联与源稳定性拒绝、SQL旧物品完整字段不一致拒绝、新806包括duration在内的保护、旧30身份保护数/宠物/金币/额外资产拒绝。

另做AST语法解析通过；未运行实服脚本的任何main分支（包括digest/help），未启动浏览器。实际可运行性仍待root源审与之后独占实服调度；没有新增真实截图或资产证据。

root审查：新版31item的18纯测试自行复跑PASS；已通读精确两意图授权、初始/每步完整资产、双85事件与正常退出流程。全部gateway源仍与实际加载fd1e304的T099 bundle一致；后续shop文案由静态HTTP实时读取，不需重启backend。下一步提交脚本后root重新核自有PID/离线，并获取当下digest，唯一游戏租约仅普通3704拆1/合1不消耗。最终SQL复用固定保存工具，当前31item/旧30+806配置，与新真实transfer报告关联，不将旧SQL当新拆合证据。

root实际执行PASS：source digest0055f68b150da9df6515ba30c02562f766183ca87eba5659012a9b65cb920db2，脚本提交5577962，HTTP2490 backend全部源与fd1e304相同；实时网页shop文案来自e77a08d。epoch10拆1/epoch12合1/epoch14只读，83计数[1,1,0]，各双85真事件/取消/同ID/旧epoch/刷新及正常重登通过。最终offline15，18×986/79空，原31item及8pet/gold4172224835保持；新SQLfinal PASS，console退出，与购买后SQL对全部serial/稳定字段相等（duration自然变化不强求）。root查看split-confirmed/merge-relogin实际截图。新证据t113-inventory-transfer-live目录及t113-inventory-transfer-save.json；不将复用工具名称解释为又买一件。T117独立复核待收。

T117独立复核最终PASS：17完整资产快照、两对双85与唯一83、三次正常入图、31item/8pet serial及源码报告hash复算一致。HTTP409具体响应未逐条落盘，依据不可变脚本执行至passed的强制断言，限制已记录；不推广partial或全部物品。
