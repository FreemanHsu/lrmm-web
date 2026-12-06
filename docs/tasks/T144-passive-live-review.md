# T144 被动宠物实服证据独立复核

2026-12-07；结论：**PASS，限定 T142 两轮被动登录、同 epoch 页面刷新、公开宠物呈现与正常退出范围。** 本结论来自源码流程、原始报告字段、独立重算和三张截图的交叉检查，不以 `report.status=passed` 单独作结论。没有发现阻断上述限定验收的问题；证据缺口和不可扩张的结论见下文。

本次仅新增本文件。未修改生产代码、其他文档或测试，未 commit；未访问网络、18800、登录、启动浏览器、操作网关、执行 SQL 或读取配置/凭据。实际游戏操作由 root 在本次复核前执行，复核者仅读取既有产物。工作树已有 `docs/CURRENT.md` 修改和 `tools/research_character_creation.py` 未跟踪文件，未触碰。

## 源码与提交核验

- 报告开始/结束 commit 均为 `ade9a2c3bc1d3c5b1a62323f3d6a7b52b8df0267`，与复核 HEAD 相同。
- `source_sha256_start` 与 `source_sha256_end` 的 57 项逐项一致，且全部与复核时磁盘内容一致。独立按排序 JSON 重算 source digest 为 `46e8e24a9d151608dcad80d2b0ac71991ed4641a2bf236243c96a1f8bbb344aa`，与报告相同。
- 其中 50 项可从 HEAD 取出并逐项匹配。7 项生成文件被 `.gitignore` 排除：`web/animations.js`、`web/avatar-assets.js`、`web/effect-assets.js`、`web/game-catalog.js`、`web/gameplay-assets.js`、`web/runtime-calibration.js`、`web/world-data.js`。它们有本轮磁盘前后摘要，**不能写成已由 Git commit 固定的文件**。
- 与后台所述生产基线 `551e7eedddffac9046d3830d147de58ffe7e4b1a` 比较，49 项受跟踪生产文件全部匹配，`git diff 551e7ee HEAD -- gateway web` 为空；T142 脚本在该旧提交尚不存在。当前脚本 SHA-256 为 `d3298c57bcf6e5473ae21527f9539dbca013d930495c6d6ae01ce616653dab0e`。
- 上述核验不能独立证明运行中 Python 进程的已加载模块；后台加载 `551e7ee` 的事实仍依赖 root 的外部核实。摘要范围为脚本定义的 gateway 顶层 Python、web 顶层 JS、index.html 和脚本本身，并非所有静态图片/CSS/依赖的完整供应链摘要。

## 两轮会话与最终离线核验

原始执行时间为 `2026-12-06T19:50:32.951141+00:00` 至 `19:50:37.373421+00:00`，即北京时间 2026-12-07 03:50。浏览器记录为实际 Chrome executable，版本 `159.0.8154.58`。

|检查点|epoch|phase|connected / ready|roster revision|retry|
|---|---:|---|---|---:|---:|
|offline_before|0|offline|false / false|无 world|0|
|first_live|1|online|true / true|12|0|
|reload_refresh_same_epoch|1|online|true / true|12|0|
|before_logout_first|1|online|true / true|12|0|
|logout_first|2|offline|false / false|无 world|0|
|second_live|3|online|true / true|8|0|
|before_logout_final|3|online|true / true|12|0|
|logout_final|4|offline|false / false|无 world|0|

POST 原始序列恰为 login、logout、login、logout，分别处于预期阶段，四次响应均为 200；没有 cleanup 额外退出、重试增长或报告错误。源码先读取固定 loopback `/api/state`，在每次放行登录前再次验证 offline、下一 epoch 和源码；本轮初始记录确为 offline。页面刷新只调用真实 `LiveConnection.refresh()`，未发送 login；第二次登录在第一次正常退出确认后执行。`normal_logout()` 等待真实按钮 async handler，再单独 GET state 记录离线。

最终离线证据不是单独的 `ended_offline=true`：最后 `logout_final` 行明确 epoch 4、standalone/offline、connected=false、ready=false，保留该轮计数。`StandaloneBridge.logout()` 会取消并等待 runner、清 client/world/latest，再设 offline，与实际记录吻合。此证明限于记录时刻；复核未再次联网查询现在的网关状态。

## 实际请求与包计数核验

三阶段 `login_first`、`reload_refresh`、`login_second` 均各有 `/api/events` GET 和真实响应 200，并各有 `/api/state` GET/200。源码使用浏览器原生 EventSource，onopen 后真实 state hydrate；没有 route.fulfill、合成 SSE 或游戏状态注入。页面观察取真实 LiveConnection、sim 和 gameplay 对象。

两轮最终 `session_audits` 分别对应在线 epoch 1、3；各轮非零 zone send 只有十进制 100（0x64）和 105（0x69），均各一次，未见 None heartbeat。每轮 logout 保留此前计数，登录新 session 时才清零；与 bridge 实现一致。原始计数中没有 0x72 移动、攻击、0x8C/0x8D、物品、拾取、NPC 或经济 opcode 的发送。浏览器 gate 只放行空对象 login/logout POST，本轮也没有 blocked_request / pageerror / http_status。

这是当前客户端 trace 计数与浏览器请求记录支持的“被动操作”结论，不是独立抓包。`Connection.send` 在 write/drain 后计数；不把它扩称为覆盖任意异常底层写入的审计系统。本轮无相应失败记录，且未启动任何故障注入。

每轮最终 receive 记录有 8 个 0x67、36 个 0xBC、4 个 0xBD；不存在 0x53、0x8E、0x8F 接收记录。自然收到 BC/BD 不等于主动诱发并验证全部动态管理流程。报告未保存 SSE 消息体或 owner event 消费序列，因此 **GET/200 与 hydrate 可验，特定动态 owner 事件从 SSE 到 DOM 的完整因果链不能由本报告独立重建**。

## 公共快照与页面呈现核验

五个在线检查点均有完整 pets/skills snapshot 标志、8 宠、31 条物品记录（口袋20、装备11）、金币 `4172224835`、地图 `111`、坐标 `[176,116]`。31 是占用记录数，不是物品 count 求和。

|宠物地址|resource|generation（本轮记录）|
|---|---:|---:|
|0:0|1318|1|
|0:1|2035|2|
|0:2|2034|3|
|1:0|543|4|
|1:1|543|5|
|1:2|543|6|
|1:3|419|7|
|1:4|419|8|

地址、正且互异 generation、projection revision/provenance/stats_current 均符合代码约束。三个 presentation 中，网关 latest、LiveConnection.motion、sim 的集合都恰为 `(slot,generation)={(0,0),(1,1),(2,2),(3,3)}`，宠物资源/代际字典也逐项相同。reload 仍 epoch1，所有宠物 generation 保持；epoch3 中数值重新从1分配，不表示跨会话身份相同。latest 中三个宠物位置来源是 `owner_stationary_report`，不能推导为运动实测。

五个口袋槽在三阶段共15条详情记录，逐条核得选中地址、resource、hp、max_hp 与对应公共快照一致，DOM text 含相应 HP。槽0–4的 HP/max_hp 分别为 `10785/65535`、`8848/65535`、`6208/65535`、`5006/5006`、`5382/5382`。

原脚本的详情断言只直接验证 page 对象 HP → DOM，并未将 HP/max_hp 与该次网关 row 比较；**本复核已补做本次15条实际记录的交叉比较，均一致**。这个补核不代表 harness 已获得更强的未来断言。截图仅展示最终选中的槽4，不能冒称15个选择各自都有独立截图。

## 稳定字段比较与局限

独立重算五个在线 checkpoint 的比较对象及 SHA，均相等，SHA-256 均为 `58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4`。

比较覆盖宠物地址/占位/resource/name/budget/sex/variant/record91、除 stats[10:12] 外的 stats、max_hp、synergy、装备槽数与装备 item；物品地址/slot/item/count/option/option_level/synergy/synergy_level；以及金币。物品 duration、宠物装备 duration、HP/MP、status、origin、generation、projection revision/provenance/stats_current 被明确排除在跨检查点资产摘要之外，仍分别保留于报告。

实测首轮与 reload 全部宠物字段一致。第二轮初始 active0 的 HP 从首轮41301变为41289，roster revision为8、active provenance为packet；退出前收到4个BD，revision增至12，active0恢复41301，三个active改为stat_delta，宠物字段恢复与首轮一致。这些是实际观察到的自然状态更新，不是稳定资产校验遗漏导致的静默资产变化，也不证明召唤/收回、死亡/复活或保存链路。

origin 的120B长度/hash/地址/resource由执行脚本在内存中校验；输出仅存地址和hash，没有原始120B，所以复核可确认代码约束但不能从此输出重新计算原始字节hash。首次登录是比较基线，无本次登录前的游戏资产快照。**重登一致性限公开稳定字段，不证明 serial 相等、完整原始记录不变、SQL/数据库持久化或交易正确性。** 真实 active 槽为0/1/2连续三槽，本轮没有稀疏 active roster，也没有管理、移动、攻击或跨槽替代操作。

## 截图与脱敏核验

逐张查看 `first_live-pet-panel.png`、`reload_refresh-pet-panel.png`、`second_live-pet-panel.png`：均只包含宠物口袋5/20、槽0–19、宠物名称/图标、槽4雪地狮详情 `HP 5382/5382` 与只读说明。三张图片字节SHA相同，与记录的公开口袋状态相同相容；没有账号、token、ticket、密码、serial、配置面板或其他认证信息可见。未持久化完整页面、HAR、trace或视频。

报告字段白名单不含 password/token/ticket/serial/record_hex/account/username/character 键；API证据只有path/method/status/stage。实际详情文本为公开宠物名与HP。截图相同只能证明该裁剪面板相同，不能替代全屏世界渲染、出战动画或整页视觉验收。

## T135/T139 与本次离线复验

读取 T135 evidence，19项 source_sha256 全部与当前文件一致；其 raw log SHA `73d97b6987378b5e824556e5c3fcc7362c13cdf13c3a89942655f1520635c361` 实际匹配，日志含 `Ran 794 tests` / `OK`。T139最终表及明确沿用的指纹合计17个路径与当前内容一致，原报告结论为153项Python与4个JS文件通过。这里核对的是既有离线证据及指纹，没有重复运行该全量套件。

本次额外执行且仅执行纯离线 helper：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -m unittest test_owner_pet_live_harness -v
```

13项通过。合成 sparse fixture 与故障边界属于离线覆盖，不能转写为本轮真实稀疏/管理验收。T139关于无线代际旧包在同epoch槽复用后首次到达仍不可识别的限制继续成立。

## 复核证据指纹

root 在复核期间归档至 `docs/evidence/t142-owner-pet-live/`；追加逐一比较确认报告及三张 PNG 均与下列 var 原件字节一致。

|产物|SHA-256|
|---|---|
|var/t142-owner-pet-live-01/report.json|46c6e4df2e740b509d000439d5cdbc4c574a35a059cde92f429003c3a7dbff99|
|first_live-pet-panel.png|a1bffb3eab348be477ea4f2ccf1a42da2bfefbf70c91673e5343e69cef3d347e|
|reload_refresh-pet-panel.png|a1bffb3eab348be477ea4f2ccf1a42da2bfefbf70c91673e5343e69cef3d347e|
|second_live-pet-panel.png|a1bffb3eab348be477ea4f2ccf1a42da2bfefbf70c91673e5343e69cef3d347e|

T142任务单的原标题/正文“准备完成、未实服执行”属于准备阶段记录；复核期间 root 已在末尾追加实际执行与归档说明。应结合该追加段及以上原始报告理解当前状态，不能把旧标题单独当作尚未执行的依据。本任务未改写该文档。
