# T308 — 交换后的有限被动重登工具（仅离线准备）

2026-12-07，root 分派主库基线 d0eade0。只新增本记录、`tests/browser/test_pet_pocket_swap_reentry_live.py`、`tests/unit/test_pet_pocket_swap_reentry_driver.py` 与 `var/t308/`。已读 CURRENT、CONTRACTS、T304/T305/T296 与现有实际交换/被动重登工具及调用链。有限复用方案先报 root 并获同意；没有抽取公共代码、替换旧模块 globals、改旧报告指针或修改生产文件。

## 固定真实前态

固定 `docs/evidence/t304-pet-pocket-swap-live-01/report.json`，SHA `6fdb8336bbe6da8dd87629c325b28dfc5412800f03f6eb80a645517f45fa2cf1`；其工具 commit `367c3fd61a8b66cd96c7a884d841bc122fb644dd`、loaded `f002a6ab63fdd096348f9d1b01b50c610f0ff525`。正常交换已完成，offline20/close19；槽3=208、槽19=341，槽1/2/4/5与12物品、金币0和057/(107,108)不变。严禁重跑 T304/T292、恢复原槽或重复奖励来补证。

`pinned_prior` 验固定 SHA、observed、正常完整 close19、四 POST、取消零 POST、完整前后记录与原奖励 operation。直接调用 T304 纯 `compare_assets` 核双方118B及其他资产，逐项核归档真实 receipt、source/target记录、写前/写后counts；公开 `swap_context` 直接传入计数 audit。没有拼出 world/private owner/barrier snapshot，没有将模型重放报告为真实观察。

T292/T296/T300 依既有固定 SHA/纯模型校验链；T304 before 与 T296 reentry 公共资产跨会话全等。T300仍是交换前的 `partial_field_observation`，不是新交换后的 SQL 证据。T292/T296/T304 的 source start/end/digest/commit 与各自冻结 Git blobs 独立核验，tracked 覆盖须与原报告全等；T300使用其既有 frozen Git blob helper。旧任务文档后来追加内容不被误当成旧报告来源。

当前新工具、单测、全部 helper 链、生产/静态字节与固定归档另行冻结；实际 HTTP200 body SHA 再独立核对。root声明的 loaded commit/逐文件字节独立记载，工具不声称自行证明运行进程来源。此次准备阶段历史 Git 接口仅 mocks，没有执行实际 Git 命令或读共享生成 cache。

## 唯一正常路径

只允许 root 独占声明的 uid1/slot1/type0/name1707120701，uid归属仍为 root声明。实际当前 lobby 经原完整 validator 核验；旧 slot0 的完整行 hash 同时与创建证据和 T304相符，select guard 写前再次核 selection 与角色行。

构造和 CLI 均要求正常 closed，offline≥20、close=offline−1、旧Zone恰1；无 fresh-start 参数或绕过路径。初始完整close/epoch/retry/world门禁先于 journal、Chrome或登录。历史offline20/close19不替代 root 执行前的新GET。

正常 UI 恰三 POST：login→characters/select→logout。只登录、选择已有角色、被动等完整入图、核验后下线。guard使用精确同源白名单/精确payload、写前当前source/owner检查与一次预算；请求投递未知即消耗预算，不重试、不补偿。所有游戏意图（包括83、移动、NPC、购买、奖励、召唤、复活、背包、resync）均拒绝。禁止WebSocket；不合成SSE/游戏状态。

新入图epoch必须>19并等于本次owned epoch。完整公共字段集只归一 `epoch`、`player.entity_id`、`pets.*.generation`；每只完整120B、地址、origin、raw_hash、projection、stats_current及其他公共字段都保持。六宠精确槽1/2/3/4/5/19，槽0空，当前3=208/19=341。玩家位置、金币、HP/MP、称号、技能/点、任务、12物品数量和duration均不得漂移。入图后的同会话再次观察不归一上述三个字段。

原 reward operation 固定 SHA `704a1dcb3dedcc3f9d47034fef8627876ead173c0ee0e9b37cf7bd27a0cfdb43`，墓碑/watermark校验链保留；在线原receipt不得变化（既有helper允许envelope revision推进）。实际只读永久 journal 在未来 root执行阶段才由原helper内存读取，准备阶段从未访问。

包计数除既有被动登录/选角/心跳门禁外，要求完整入图恰1×66、6×67、1×68、零91/83；额外或缺失记录、重复初始化、旧epoch、retry/角色/地图变化拒绝。登出后再核计数。没有raw wire顺序证明或永久宠物身份推断。

## 证据与有界失败

新报告保留完整 prior_after_public/reentry_public/last_public、真实公开 reentry_context、原receipt、实际请求/响应、当前/loaded/历史来源、实际静态body SHA和关闭身份。context只拷实际公开 mode/phase/connected/ready/epoch/retry/transport/packet_counts/latest/pending及存在时world_clock，`current_starter_snapshot_available=false`。失败完整资产差异先留存，不伪造private snapshot。迟到HTTP只记录状态/静态body，不能覆写公共world或已核baseline。

复用既有240秒/900非浏览器请求、1200浏览器请求、单等待≤40秒；cleanup单独35秒/8请求。每次cleanup读state（包括config之后）重验owned epoch/retry/角色/selection，Zone1→0回退或config后扩张拒绝。只关闭本工具已尝试登录且仍能证明归属的连接；完整已关闭零config/POST。未知close投递不重发；无法证明归属则保留failed与root_action_required。正常成功路径严格三POST；失败时若仍处于本次自有lobby/Zone0，root明确批准一次 `/api/characters/cancel` 清理，与logout共用一次close预算，每读后仍核epoch/selection/zone。此失败取消仅关闭自有连接，没有自动重登、还原交换或生成新奖励。

输出仅 `var/t308/pet-pocket-swap-reentry-<新名称>` 直接新子目录，拒绝已有路径/符号链接/穿越。源码或静态响应变化、浏览器错误、未正常关闭均保留failed。匹配重登仅证明当前正常重登可见保留，不证明SQL字段、事务/崩溃持久性或Windows视觉一致。

## 离线验证与执行边界

单测使用socket/urllib/subprocess/runtime-read fence，Chrome、HTTP、journal均mock；一个明确公开仓库证据白名单测试纯重算 T292/T296/T300/T304 归档，不是新SQL观察。覆盖全部六宠118非地址字节逐一变化、地址字节、所有public字段、槽/完整origin/generation、旧entry、迟到HTTP、精确包数、真实lobby validator旧slot0保护、源码/静态实际body、一次投递、全正常三POST UI模拟与清理归属/预算。

未执行真实 driver/help/digest命令、真实HTTP/API、Chrome、实服、SQL、console、进程管理、配置/凭据/运行journal读取或Git写入。import/help/digest惰性通过mocks校验。未运行全套回归，等待root主验收与freeze；实际单一操作权始终归root。

Root审查后的入口（本任务未执行）：

```text
python3 -B tests/browser/test_pet_pocket_swap_reentry_live.py
  --exclusive-root-lease --allow-passive-reentry
  --source-commit <当前已冻结工具40位commit>
  --source-digest <当前已审完整64位digest>
  --loaded-gateway-commit <root独立核实loaded40位commit>
  --expected-offline-epoch <当次新GET的正常offline≥20>
  --expected-close-epoch <当次完整close=offline-1>
  --expected-zone-connections 1
  --output var/t308/pet-pocket-swap-reentry-NEW
```

实际离线结果：`python3 -B -m unittest discover -s tests/unit -p test_pet_pocket_swap_reentry_driver.py -v`，30项/0.957秒全部通过；日志 `var/t308/offline-unit-01.log`。最终新driver/单测/任务/日志SHA见 `var/t308/delivery-sha256.json`。已交付停止写入，待root主验收；未执行真实模式。

Root已读全部driver与复用close/transport链、真实T304回执/记录/counts直接核验方式，并复跑30离线测试通过（见var/t308/root-unit-01.log）。正常只login/select/logout；失败仅允许一次仍属本次的lobby cancel或logout，双重身份重验，不留未清理自有连接来满足“正常三POST”字面限制。真实模式尚未执行，先冻结工具并核当前offline20/close19。
