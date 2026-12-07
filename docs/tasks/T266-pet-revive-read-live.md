# T266 — 资源28正常网页只读服务验收工具（离线准备）

2026-12-07。分派基线8889f34；执行期间root告知公共资源已集成60849c3。本任务没有运行Git、访问18800、启动Chrome、读真实config/journal、连接游戏/console/SQL、操作现有进程或写公共缓存；只新增分派的harness、unit和本记录。已读CURRENT、CONTRACTS、T220/T227/T230/T231/T232/T254/T255及实际生产页面/API实现。本轮结论仅为离线工具准备完成，停写待root验收。

## 固定范围及流程

`tests/browser/test_pet_revive_read_live.py` 导入惰性，help/digest离线。实服执行只供root重新登记独占操作权、核实当前离线完整关闭及已加载进程后使用，CLI不构成取得锁或进程身份证明。固定`http://127.0.0.1:18800`，普通网页登录、实际slot1单选框及“进入游戏”按钮，目标角色1707120701/type0；当次完整02沿已审核helper核对旧slot0全行SHA，不声称旧角色完整资产被重新验收。

先以root参数核offline/close（epoch和Zone数由当次声明，不写死6/5）；当次入图必须单Zone、同一新epoch、retry0、map057，完整pets/skills/quests屏障。记录完整自身player/inventory/pets（含120B原记录及投影来源）/skills/skill_points/quests，限定gold0、12个物品槽、6个storage1/variant1宠物。移动过程中与前态严格比较，只有player.cell/direction属于允许变化的位置信息；其余字段变化保留最新完整public后失败。当前权威地图实体中必须恰有一个kind5/resource28、规范网络索引0..63、实际cell及只读能力；**没有写死历史119,108，资源16/17也不作替代**。

最多12次短段普通地图指针点击，每段native路径最多8步。只读生产`worldPreview`、`Navigation`及当前overlaid walkability计算计划；按生产canvas坐标投影后使用Playwright locator.click发送真实指针事件，HTTP guard再核严格单角色targets或actors/generation。无直接调用command/live.move/live.post、合成事件、私有发送器、patch页面状态或合成网络。目标像素避开NPC、怪物和drop点击区域；当前路径缺失、超长、不可见、目标移除/变化、位置污染或范围不明均停止，不尝试其它服务。

开窗前要求当前motion两个端点在实际网格可通行、无pending、无其它操作、角色活着；距离采用生产reported_near相同的整条运动段保守界，不按deadline推测到达。只点实际`#pet-revive-list/open`一次，严格POST `/api/pets/revive/open`字段/当前epoch/资源28；生产适配器mode0发送9B。当次完整service必须匹配request_id/npc/resource/mode、u8原tax及revision，且实际计数恰一次9B/9C。真实生产PetReviveUI/SSE视图与权威service完全相同、税文本匹配才截图；只截服务panel，不截世界、登录页、配置或其他玩家。

然后只点正常`#pet-revive-close`，核service/pending清空、实际窗口隐藏，再截图同一服务panel。完整资产前后相等，正常`#live-disconnect`退出，严格核T255连接attempt/public epoch/有序角色完整关闭。合法POST序列仅login/select、0..12 move、唯一open/close、logout。任何9F、奖励、NPC open/select、召唤、物品、resync、fault、外部origin、未知endpoint或额外POST全部拒绝；只读GET为config/state/events及冻结静态路径。审计只允许Zone发送heartbeat/64/69/72/9B，9B与72各自受预算约束。

## 证据、来源及清理

- 固定原奖励request_id为b3162d4e-a9ee-4fa7-85f2-18b4a65e124f。实际运行只有第一GET证明完整离线后才只读固定journal；验证永久tombstone、唯一may_have_sent操作及历史destination/reentry完整结果。**不构造journal对象、不写journal、不修复/补写旧结果、不重跑领取**。前后完整operation canonical JSON SHA必须一致，正常epoch watermark允许令journal envelope SHA变化；成功和已正常清理的失败路径都检查。仅在已选角色的online+ready阶段建立并比较原公开receipt，除正常变化的journal_revision外逐项一致，保存首次ready及logout前最后online两端；offline/selecting的生产摘要按身份过滤，必须为operations=[]，这两阶段只用完整journal核原操作。没有复用T251的30分钟有效期或把旧asset snapshot当当次事实。
- 工具冻结commit/source-digest与root声明的loaded-gateway-commit分开记录；只读Git证明当前gateway磁盘字节与声明提交相同，不能证明实际进程加载。harness、传递helper、生产源码和既有公开证据/静态资源均纳入source hashes。浏览器实际每个200静态响应读取`reply.body()`计算SHA并与冻结source对比，含根index；末尾再核磁盘字节。没有以磁盘文件替代实际HTTP响应来源。
- 新输出仅直接子目录`var/t266-pet-revive-read-*`，拒已有目录、符号链接、穿越、重复CLI选项、缩写和任意URL/journal/config/SQL/进程路径。报告保留已转发POST的非秘密严格白名单body及阶段、状态码、完整自身public前后、当前目标/范围/计划、服务tax、关闭摘要、源与截图SHA。错误仅类型，无任意异常文本、token、headers、config正文或认证日志。
- 主流程240秒截止，最多900次非浏览器HTTP、1200次浏览器HTTP、12次move；各等待40秒以内，Chrome启动15秒、普通UI默认10秒。失败有独立35秒/8请求的有限清理额度，调用**同一个T255 `reward.cleanup_owned`**，共享唯一logout/cancel预算，发送前消费，未知结果不重发。捕获同epoch/retry0/角色/Zone数后才允许关闭；旧epoch、替代连接或不完整关闭不猜归属，报告root_action_required。已关闭且证明完全匹配时零config/零POST，即使close预算已用。浏览器driver只清理自身对象；库调用或外部进程底层不响应的硬挂起不等于此软件deadline有OS级强杀保障。

## 离线验证与指纹

最终实际执行：

```text
python3 -B -m unittest discover -s tests/unit -p test_pet_revive_read_live_harness.py -v
Ran 36 tests in 0.035s — OK
python3 -B tests/browser/test_pet_revive_read_live.py --print-source-digest
727805f3b66716293864aae5d938aa84a2d5e9a51bdf40fe5b1b64530047edc5
```

36项纯mock覆盖正常完整UI序列、动态目标位置/无目标/重复目标、资产完整与变动留存、旧epoch/retry/范围、单角色移动结构、原税及9B9C、9F/奖励/召唤和意外endpoint拒绝、一次预算、HTTP/时间预算、原receipt不可覆写、原journal操作不变、失败清理、已关闭零重发、认证期间已关闭/换owner、关闭未知/失败及脱敏、严格CLI/输出和实际HTTP静态字节差异。测试禁真实socket/urllib/process，read_regular全mock；Chrome/页面/HTTP/journal全mock，没有触真实config或runtime。首次32项中的1个失败来自脱敏测试错误搜索`synthetic`，误中报告正常字段`synthetic_events`；修为检验具体秘密字符串后通过，非生产泄漏或放宽脱敏。

T269独立审查曾指出沿用helper的静态响应记录只hash磁盘，已在本文件修成实际body字节并加反例测试。T269消息还报告独立范围公式14641例对照、真实PLAN+Navigation在Node中的指针回算/无状态改写检查以及mock清理检查；这些属于T269交付，本任务未自行运行或扩张为真实浏览器证据。

随后T269在35项暂时通过版本发现确定阻断：新增receipt门禁错误要求offline/selecting有角色receipt，而生产按`self.client.character`过滤为[]；旧mock把online receipt带到闭态，掩盖该工具缺陷。已按上述阶段边界修复。最终fixture直接调用真实`StarterRewardSession.starter_reward_summary/_starter_reward_identity`，journal为内存对象；分别覆盖offline client=None、selecting client.character=None、online已选角色，完整normal mock也使用真实阶段投影。未实例化真实journal/store，未使用运行配置。此前35项不能代表这条生产边界通过，最终为36项修复后通过。

最终源码SHA256：

|文件|SHA256|
|---|---|
|tests/browser/test_pet_revive_read_live.py|`6e48d8c23d72c008c82f3761f0a2797326b5156eef665e4b6c30781a22c47434`|
|tests/unit/test_pet_revive_read_live_harness.py|`e9add5c7906ec618be4d5efb107b07540e964ba2f0dace964ae606eae5c8fb38`|

上述全量source digest是准备时磁盘观察；root若改动纳入源或公共资源应重新计算并审核，不把这里的值当永久当前事实。本任务记录不纳入自指的source digest。

## Root未来执行入口（本任务未执行）

```sh
python3 -B tests/browser/test_pet_revive_read_live.py \
  --exclusive-root-lease --read-only-service \
  --source-commit <冻结工具完整40位commit> \
  --source-digest <当次重新审核的64位digest> \
  --loaded-gateway-commit <root独立核实的已加载完整commit> \
  --expected-offline-epoch <当次offline> \
  --expected-close-epoch <当次last_close连接attempt> \
  --expected-zone-connections <当次前一连接实际1或2> \
  --output var/t266-pet-revive-read-NEW
```

## 未验证边界

尚未实际验证资源28当次存在、动态可达路线、真实Chrome点击/SSE/税回复、正常服务关闭、实服资产前后或已加载进程；不称tax已知、精确fee已证、可负担、已支付、宠物复活/召唤或存档已验。只读返回的原tax不解决T226同NPC发后迟包无wire ID歧义。这里只跑一次普通received-close，不覆盖pending-close、强制断线、自动恢复、跨图或其他NPC/服务。任务到此停写；未提交Git，供root与T269最终审核后单独调度真实运行。

## 实际02（失败，保留原报告）
工具34850b6/loaded3041，source digest6ba661f836c0ebf2a688053ce40f843b2798132438be7731d2ebefaab28be0bf。2026-12-07T02:44:46.732396 UTC结束；275源起止一致，root核实际字节。最初无28，经hint一步后实际绑定5:6/resource28/(119,108)；共三move到target(107,108)，最终范围证明cell(105,108)→target(107,108)。before_open_public及range_proof保存后前端准备阶段超时；旧stage/source未区分624联合等待和625 select_option，不能确认具体调用或子条件。未发送open/9B/9F；六POST恰login/select/三move/cleanup logout。12items/6pets与本次初始逐项相同，原reward operation不变；正常offline10/close9。原报告evidence/t266-pet-revive-read-02/report.json SHA c6e9f13c63feca0fedd20306097576be0b89f80acb84d5e61dafd0f1a6a2fac8。root02:45:32.849529 UTC原始GET独立确认worldnull/offline10/close9，归档t266-after-02-offline.json。T276离线定位UI绑定/工具假设，不以超时猜生产根因。错误source为仓库内.venv的zones.py，工具白名单需改进以保留实际调用点，原报告不回写。

## 实际03：限定正常只读服务通过
2026-12-07T03:03:19.742754UTC结束；工具和已加载gateway均8b7d068f24e21cb4aaee79240089f976c659f5b6。root正常关闭旧自有session46490，端口空闲后通过start.sh启动新session83547/PID75043（父75036、cwd主库、回环18800），未干预共享服务。fresh epoch11/transport全空及固定历史journal operation SHA704a1dcb3dedcc3f9d47034fef8627876ead173c0ee0e9b37cf7bd27a0cfdb43保持；启动前后证据t279-gateway-before/after-restart.json保留。工具fresh入口不伪造prior close。

实际epoch12选专用角色，057/(107,108)已在NPC28范围，当前5:6/resource28/(119,108)。无移动，恰五POST login/select/open/close/logout；唯一9B、唯一9C，模式0、税原值100，当前request_id d4a0fbf3-fbdd-46bd-a73c-ecc0f47ccd10。正常页面选中目标、显示100%费率、关窗；两张panel截图root已目视。全12物品/6宠与实际02初始及本轮前后相同，原完整reward operation不变，正常close12三角色、offline13；03:04:03.381745UTC原始GET再次worldnull/retry0，evidence/t266-after-03-offline.json。

原报告evidence/t266-pet-revive-read-03/report.json SHA38f8b237a83566b4464a680aaae0ab9b12a1e2522dc9460e5e9d68a8397ab1e6；source digest5f55a005047ba51bd19956ee5bf4f44006b36b759b3e9c5ecc5dd6ae3bbaf63e。root核277源起止/当前字节、已跟踪源Git、62gateway字节及两截图SHA；01图de6f2fa8e13eab213121f0c7c40c3e658ed855d70b050682ea054ca746bd6c77，02图2efd2166c047b2bc2cb9df984365f29e4f0bb869ca0ba08d44fc76efae971e4e。

只验收正常只读打开/显示/关闭及本轮资产不变、正常下线。没有9F、扣费、复活、重登后SQL、真实拒绝、pending关闭/断线/同NPC迟包或Windows视觉结论。本轮零移动，因此不把成功直接当作T276移动ACK缺陷实服复现修复证据；其根因由独立离线Chrome对照证明，02原失败不改写。
