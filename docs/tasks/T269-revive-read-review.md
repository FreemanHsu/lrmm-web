# T269 — 资源28正常UI只读 harness 独立审查

2026-12-07。root 分派只读基线 `60849c3`；该基线为分派信息，本审查未运行 Git。仅新增本报告，未修改 T266 文件或生产代码，未提交。已读 CURRENT、CONTRACTS 的移动/复活/奖励约定及 T254、T265，并逐项读 T266、传递旧 harness 与实际生产 UI/API。

结论：截至下列源码指纹，两个确定问题均已由 T266 修复并复审，未发现尚未修复的确定阻断。可以提交 root 做准备阶段验收；这不是实际服务验收，也不授予实服操作权。

## 已发现并修复的问题

1. **静态资源来源曾以磁盘字节替代实际 HTTP 响应。** 原 `Run.response()` 只读取 `ROOT/web/path`，不读取 `reply.body()`；假响应正文为 `b'changed'`、冻结磁盘为 `b'expected'` 时仍记录磁盘摘要，不能证明浏览器实际加载来源。已即时反馈作者。当前 `response()` 对真实响应正文计算 SHA，与冻结 `source['web/...']` 比较，根 `/` 映射 `web/index.html`；结束时另核磁盘稳定。新增 `test_actual_http_static_bytes_compared_to_frozen_disk_not_substituted` 覆盖正文差异拒绝，复审接受。

2. **最后新增的奖励收据检查曾错误要求离线/选角状态公开原角色收据，正常流程必然失败。** 当时 `normal()` 在首次 offline 与 logout 后调用 `original_receipt()`，`inspect()` 还会在选角阶段核它。生产 `gateway/starter_reward_session.py:84` 的 `_starter_reward_identity()` 只从当前 `client.character` 取身份，`:186` 的 `starter_reward_summary()` 据此过滤 operations；`gateway/standalone.py:162` 正常 logout 清 client。故 offline 的 operations 正常为空，尚未选角时也不属于专用角色。初版 mock 将 online 收据继承到 closed/selecting，掩盖此问题。

   T269 用 AST 仅抽取上述两个生产方法及旧 `reward.receipt()`，配内存假 journal、`client=None` 实际复现 `operations=[]` 与 `Fixed receipt missing`；赋专用 `client.character` 后才有一条收据。没有读取运行 journal。作者现将公开收据基线与比较限于 online+ready，退出前最后 online 保存 after；offline/selecting 经 `unselected_receipts()` 核空投影。两端原 journal 整个 operation 的不可改写核验保留。测试 fixture 直接调用真实生产 summary（内存 journal、未构造 store），新增真实空投影用例并走完整 mock 正常流程，复审接受。

## 正常页面、目标与移动

- 实际操作为 `#character-login`、slot1 radio、“进入游戏”、`#world` 的 `locator.click(position=...)`、`#pet-revive-list/open/close` 与 `#live-disconnect`。只读页面 evaluate 没有调用 command/live.move/live.post、注入事件或改写 world。生产 `world-player.js:277` 的 pointer 链最终调用正常 command，`live-connection.js:168` 构造真实 move body。
- `target()` 取当次 map057 中唯一 kind5/resource28，规范 key/id/cell；缺失、重复、另一个资源或坐标变化拒绝，不使用历史位置。角色固定 slot1/name1707120701/type0；旧 slot0 的完整02只核既有摘要，不冒充旧角色完整资产重验。
- `PLAN` 用当前生产 Navigation 和 NPC 放置叠加 flags，要求 player motion、sim 与当前 authoritative target 对齐；只角色 slot0，无 sim 宠物、pending、待应用更新或行走。短段 native 路径最多8步，最多12次指针点击，避开生产 NPC/monster/drop 点击区域。无可用可见短段即停止。
- 当前生产 entry 使用 ownerRevision 与 `{epoch,actors:[{slot:0,generation,target}]}`；兼容 targets 形状也严格只有一目标。guard 在转发前重读当前 state，复核计划起点、NPC 与同一 generation。T269 另用作者已隔离 fixture 实际运行 guard：generation1 同代仅转发一次；0/2 旧代/未来代均 abort，未消耗移动预算、未转发。
- harness 的 near 公式与 `gateway/movement_guard.py:9` 相同，核两端16格范围并以原 native score 给出整段保守界，不按 tick 猜到达。开窗前另读页面当前叠加网格核两端 walkable；生产 `_pet_revive_entity()` 在锁内再次核真实 flags、motion_proof、attack taint、实体对象及坐标。异步变化由生产门禁最终拒绝，不能把本地路径预测称为实服已走到。

## HTTP、包计数与一次性清理

- 固定 origin `http://127.0.0.1:18800`；GET 只为 config/state/events 与静态路径，拒 query/fragment/外部 origin/未知 API。普通成功 POST 精确为 login、select、0..12 move、唯一 revive/open、唯一 revive/close、logout；精确 body 字段与阶段绑定，不允许额外 key。
- 奖励、普通 NPC open/select、购买、9F、召唤、物品、resync/fault 无可放行的 POST。budget 在转发前消费；open 或 logout 结果未知后不重发；logout 与 characters/cancel 共用唯一 close 预算。
- `Standalone.state()` 的 latest 是 list，pending 位于顶层，npc/shop/revive flow 与 harness 使用结构一致。ready 生产屏障包含66/68/4A/46/44/CE与宠物/技能完整性；harness 的 public_snapshot 还要求 quests 完整。最终包审计要求64/69及Manager完整选择链。
- `client.py` 用 payload 第一个字节的整数记录 opcode，`Standalone.trace()` 以十进制串组成计数键；72=114、9B=155、9C=156 正确。harness 只从旧 passive 审计中放出预算内72/9B，`received()` 要求实际一次9B和一次9C；发送9F=159及其它行为仍被拒绝。关闭服务本地清窗，不发游戏取消包。
- inherited T255 cleanup 先验证捕获的同 epoch/retry0/角色/Zone 归属，再读取认证 config 于内存，转发前再次重验。仅自有连接正常关闭；已完整关闭则零 config/零 POST，旧 epoch/retry/替代连接拒绝。清理失败保留失败并提示 root，不操作未知连接。
- T269 的独立 AST+fake opener 检查通过：offline6/close5、online7、offline8/close7；已关闭零请求；首 logout 抛模拟 timeout 后第二次不再 POST；epoch8 替代在线连接在任何 cleanup HTTP 前拒绝。仅内存假 HTTP，无 socket。

## 资产、永久奖励、来源与脱敏

- before/after 是当次完整自身 player、inventory、pets（包括120B记录/来源）、skills、skill_points、quests 及完整屏障；限定gold0、12物品槽、6个storage1/variant1宠物，仅剔除允许步行变化的 player.cell/direction。变动快照先保留再失败，无本地“修复”资产。
- 原奖励固定 request_id `b3162d4e-a9ee-4fa7-85f2-18b4a65e124f`；原 journal 校验纯 `_validate()`，不构造 StarterRewardJournal/store、不写 operation。运行前后须同一 tombstone、唯一 may_have_sent 与历史 destination/reentry，并比较整个 operation canonical JSON 摘要；envelope epoch/revision正常变化另记。公开 receipt 只在已选 ready 状态比较，除 journal_revision 外不删改字段。
- 本审查未读取真实 config、运行 journal、HTTP、Chrome、SQL、console、进程或认证日志，未修改缓存。上述 journal 结论来自静态调用路径与内存 mock，不能证明真实磁盘内容。
- `loaded_gateway_commit` 与 tool `commit_start/end` 分开。工具只读 Git 比较当前 gateway 字节与 root 声明的加载提交，并明确 `loaded_gateway_is_root_attestation=True`；该比较不证明进程已加载。当前运行 loaded3041 来源由 root/CURRENT 提供，T269 未重证；后续工具冻结提交不可改写为 loaded3041。按 root 通知，T264读取未改变游戏 epoch；真实 T266 前置仍须 root 当次确认6/5，不能用本报告替代 GET。
- 报告请求 body 来自严格白名单，错误只留异常类型/固定诊断，config token/headers/任意异常正文不写入。截图只截独立 pet-revive-panel，源码中不包含登录、世界或其他玩家截屏；T269没有实际截图，因此不声称真实图片已验过脱敏。静态响应只保留 SHA，不归档正文。

## 本审查实际执行的离线验证

先审查 test import 链和 `_paths.py`，确认顶层只有导入/定义；unit setUp 阻断真实 socket/subprocess/urllib，并 mock read_regular、opener、Chrome、journal。未调用 harness main/Run 的真实 IO 路径。

```text
.venv/bin/python -B -m unittest discover -s tests/unit -p test_pet_revive_read_live_harness.py -v
Ran 36 tests in 0.037s — OK
```

上述为T269独立复跑：harness已是下表最终SHA，unit当时SHA为`319b3e302faa80922d1d037f84eecbf7fda46af314f6747d8adf7a0cb6ff5d9f`。作者随后仅将选角fixture细化为存在client但character=None，最终unit为下表`e9add5...`；T269已逐项复审该生产投影细化及最终任务记录。root另告知最终字节36项复跑通过（0.039s），这是root验证结果，不冒充T269又运行一次；遵照root停止重复检查的要求未再重跑。

另外已执行、只在本次工具输出记录的独立检查：

1. AST抽取纯函数的 HTTP 正反例、精确字段/epoch、额外动作拒绝、12次预算及共享close预算；通过。
2. 14,641组端点（各坐标90..130步长4，NPC110/110、全通行内存flags）的 near 与生产 reported_near 对照；完全一致。阻挡由另项生产 Navigation 检查，不把这个全通行集合当全部地图验证。
3. Node仅加载纯 `web/navigation.js`，以256×256内存网格和NPC叠加执行实际 PLAN：产生6步目标96/96；非1:1 CSS缩放指针反算正好同目标，输入world JSON未改变；旧epoch、额外pet slot、阻挡起点均拒绝。未启动浏览器、未读取地图缓存。
4. 上述 AST fake-opener关闭矩阵、真实生产summary空投影反例、guard generation矩阵；均符合最终预期。

完整 mock UI流程不执行真实 DOM 渲染、SSE、路径行走或网络；Node计划检查也不是Chrome可见结果。尚未实测当次NPC存在/可达、税值、真实9B/9C、正常服务关闭或实服资产稳定；原收费、9F、复活/召唤、保存、同NPC迟包归属、强断线及跨图都未获本审查证明。

## 最终审查绑定

|文件|SHA256|
|---|---|
|tests/browser/test_pet_revive_read_live.py|`6e48d8c23d72c008c82f3761f0a2797326b5156eef665e4b6c30781a22c47434`|
|tests/unit/test_pet_revive_read_live_harness.py|`e9add5c7906ec618be4d5efb107b07540e964ba2f0dace964ae606eae5c8fb38`|
|docs/tasks/T266-pet-revive-read-live.md|`f235893010c13b2e25e59fa863eb187ee7d3557f3e4c0a3a005257beaae8b34c`|

已收到T266最终停写通知，以上三个SHA均由T269本地逐字节复算，与作者最终通知相同。若上述字节再变，结论需按实际差异重新审查。仅本报告归T269独占，不修改作者文件；本轮到此停写。
