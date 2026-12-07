# T233 — 首次奖励纯权威快照与后态比较

2026-12-07；root 分派基线 `378ff24`（本任务未运行 Git）。只新增 `gateway/starter_reward_snapshot.py`、`tests/unit/test_starter_reward_snapshot.py`、本文。已读 README、CURRENT、CONTRACTS、T221/T225/T229、manifest 模型、owner pet 公开行、gameplay 物品记录、quest/session，以及 T228/T229 配置证据。配置证据是原配置行与派生清单，不是已经生成的奖励样本。本任务无发送、journal、API/UI、联网、console/SQL、真实角色操作、凭据、缓存或历史证据修改。

## 交付接口

- `normalize_snapshot(snapshot) -> dict`：严格校验未来 adapter 的有限投影；返回独立副本、逐项完整性原因、物品／口袋宠物资源汇总及稳定 SHA256。
- `canonical_baseline(snapshot) -> dict`：要求专用 identity、130、所有同代有效屏障、完整空资产／任务、称号0／gold0／skill_points0；不符合则 `ValueError`。返回 profile、规范化完整前态、身份范围声明及摘要。
- `compare_postcondition(baseline, snapshot, manifest, stage) -> dict`：stage 仅 `destination_entry` / `reentry`；结果仅 `incomplete` / `mismatch` / `visible_targets_match`，另含逐项 checks、differences、diagnostics、完整实际快照与两个输入摘要。
- `compare_quests(before, after) -> list[dict]`：T221 的未来任务规则；161/162/163 的原state1变2，不存在仍不存在，2或其他状态保留，所有无关任务保留。首版 `canonical_baseline` 仍拒绝任何非空任务前态。

所有接口无 I/O、时间、随机函数或全局状态修改；数据错误统一 `ValueError`，不返回半份规范化结果。比较不会更新调用方世界，也不会建立可发送意图。输入可能被调用方修改；每次重新验证完整内容和摘要，不能只信 digest 字符串。

## Adapter 输入的精确 schema

这里的 `world` 是未来 adapter 创建的白名单投影，**不是整个运行时 world 字典**。每层的键精确匹配，除原生 JSON 的 dict/list/string/int/bool/null 外均拒绝；整数不接受 bool/float 或数值字符串。

```text
snapshot = {
  epoch: positive int <= 2^53-1,
  entry_generation: positive int <= 2^53-1,
  identity: {slot:0..2, name:nonempty string<=24, type:u8},
  world: {
    map: canonical zero-padded decimal map string (e.g. '130', '057'),
    player: {name, type:u8, cell:[u8,u8], gold:u32, nickname:u16},
    inventory: {pocket:{slot-string:item}, equipment:{slot-string:item}},
    pets:{'storage:slot':OwnerPetSession._rows row},
    skills:[{skill:1..31,level:0..9,allocated_sp:u16}],
    skill_points:u16|null,
    quests:{canonical u16 string:u8},
    pets_snapshot_complete:bool,
    skills_snapshot_complete:bool,
    quests_snapshot_complete:bool
  },
  barriers: {
    entry66, inventory68, pets, skills, quests43, gold, owner:
      {epoch,entry_generation,current:bool,complete:bool}
  },
  owner:{active:[address],pocket:[address],retired_count:0..23}
}
```

`identity` 来自实际已选角色，player.name/type 必须严格一致。首版固定 slot1/name1707120701/type0，允许的身份范围只是单部署 profile；没有被验证的实时 wire serial，不接受账号、uid、SQL serial、认证票据或 envelope。角色级防重复、部署绑定、换账号／删角／改名检测不在本模块。

adapter 必须先验证 `(epoch, client, world, zone, entry_generation)` 的对象身份、当前有效 context 和真实收到的完整屏障，才构造 proof。模块只能检查有界声明及其代际一致性，不能从 JSON 证明来源可信。`current=false`、`complete=false` 或任一 proof 的 epoch/generation 不符都保留为 `incomplete`；不能仅因字典存在、普通 ready、曾收到旧43、或零增量推断完整。world 的三项 complete 也必须为 true，skill_points 必须已知。owner 地址集合必须与 pets 精确相同；有 retired 记录或任何 pet.stats_current=false 时 incomplete。

后态要求 epoch 大于 baseline 的 epoch，当前各 proof 匹配其自身 generation。entry_generation 是进程内计数，重启后允许从1开始；不能将它跨重启比较大小当永久身份。epoch 的耐久高水位和旧进程隔离是未来 journal/adapter 责任，本模块没有声称已经落实。

物品保留原槽及 `slot,item,count,option,option_level,duration,synergy,synergy_level` 八字段。pocket 80槽、equipment 15槽；必须是合法占用槽、count>0，禁止重复／非规范键。duration 是完整 u32 原值，8326配置中的180/type1不会被转换成实际时效、秒数或到期时间。汇总仅累计 pocket 的各 item/count，不预测物品槽数或堆叠布局。

任务上限1865条，对应5598B的43正文限制；技能最多32条并核重复和已知codec域。外层还有深度16、节点30000、单字符串1024、通用容器1865的上限，拒绝递归／循环／非JSON类型，无任意递归复制或无限记录累积。

## 宠物原文与投影

直接接受已存在的 `OwnerPetSession._rows` 公开 shape，不再定义另一套假宠物。每条必须有 origin 中收到的120B小写 `record_hex`、SHA256、原storage/slot。通过现有 `PetView.from_packet` 重新解析原文，核 hash、原地址、资源、level、名称、sex、budget、equipment_items等不可变投影。当前地址的 key、合法槽、generation、projection_revision、provenance、stats_current，以及 HP/stat 和 status/variant 别名都校验。

原地址等于当前地址时兼容字段 record_hex/raw_hash 必须等于 origin；地址不同的转换投影不得伪造一个新的原67。packet provenance 必须 revision0、完整统计且整个 view 等于原解析；派生投影必须 revision>0，允许现有 conversion/revive/stats/stat_delta/state 所覆盖的有限变化字段。模块验证其结构和 origin 一致性，**不会声称仅凭 JSON 已重演／认证所有中间投影事件**；该事件来源仍由 owner adapter 负责。

规范化返回独立保存六份实际记录、统计、性别、variant、配置以外的原字节和来源摘要，不生成“期望随机记录”，不拿一个宠物样本复制六份。generation、slot和hash都只属于当次观察，不能用来跨重登证明三只208的个体对应。比较不以hash改变增加宠物数，也不将重登hash不同判为奖励失败。

`equipment_items` 与 `equipment_durations` 同样完整保留。当前配置并不能推断六宠初始装备，root 确认本任务不新增“非零必为额外资产”的规则；这部分仅归档实际原文与对应投影，不能宣称已比较一个未经证实的装备目标。

## Manifest、后态与诊断边界

只接受 T229 `state=configuration_derived` 的整个 manifest。模块从嵌入的配置重新调用 `derive_expected_manifest`，将完整字段、政策、派生结果及 digest 与原输入按规范JSON严格比较；多余字段、bool伪装整数、重复调用配置不一致、只改数量、只改摘要都拒绝。`configuration_status=unsupported` 返回 incomplete。

这仅验证 manifest 内部推导和完整性。**没有验证 T228/T229 文件来源、工具提交、数据库、部署映像、运行Lua VM或内存表**；可信固定证据加载器由 root 后续独立负责。测试读取归档仅验证模型接受相同配置，不把这一读取描述成来源认证完成。

所有完整性通过后逐项比较：

- 同一 selected identity、当前 map057、nickname1、gold0、空skills与skill_points0。
- manifest 派生的10种物品总数，8423后态0；每种缺少／多余数量各自差异，8593/8115不足的 reason 为 `requested_quantity_not_observed`，不捏造原服务器错误。每件额外装备按槽列出。
- 口袋资源计数208×3、341/327/278各1，每条storage1和variant1；active新增单列差异。资源顺序与slot0..5另列可观察顺序差异，不把槽位绑定原Lua某一次调用或永久个体。
- 空完整43；未来规则另外保留，陌生任务和未知state不会被过滤。没有42在空前态下是正常情况，不要求不存在的扣除／任务ACK。

没有完整后态时仅保留实际 snapshot 和 missing 原因，不依据缺包造“缺少奖励”差异。完整部分结果或额外资产为 mismatch；没有任何自动补发、回滚、清除、重试或新意图。

root 审查明确要求两项只作 diagnostics：

1. 真实 level 与配置 `current_level_u16` 等参数并列保存，并列 equals_current_parameter；配置参数不是已经实证的 Refresh 后最终等级。不同值不单独判为错误或拒绝可见目标匹配。
2. 实际 cell 与 T221 的历史 layer254 矩形x88..94/y107..113并列，记录 within_historical_bounds；范围外不作为未经当前证据证明的硬游戏规则。当前 map057 才是目标，不产生layer ACK。

`visible_targets_match` 严格只代表上述协议可见目标匹配，不能叫25 ACK、整个奖励验收、完整保存或复活点确认。所有阶段，包括 reentry，始终 `revive='unknown'`、`persistence='unverified'`，并显式保留无整体ACK、无永久宠物identity、无运行配置认证的 evidence_limits。未解释的随机原字段和时效仍只有观察值。

摘要使用 SHA256：对除digest外完整返回值执行 `json.dumps(sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)` 后编码ascii。规范化技能、owner地址、各资源汇总和字典顺序不会影响摘要；实际记录／proof／epoch变化会影响。baseline 摘要含完整规范化前态与 profile，不含认证或SQL serial，也没有未来菜单revision/NPC范围证明；后续意图必须自行绑定这些独立上下文，不得把这个摘要当单独发送授权。

## 离线验证与剩余工作

已执行 `python3 -B -m unittest discover -s tests/unit -p test_starter_reward_snapshot.py -v`：24项通过。测试覆盖每个proof的false与旧代、世界complete缺失、空字典不能冒充完整、generation重启、首版空态、身份/认证extra拒绝、称号切图但无奖励、部分物品/宠物、额外装备/物品/金币/技能/任务/active宠物、物品槽变化与时效原值、同资源随机差异、真实公开派生投影shape、原文hash篡改、重登hash变化、配置/基线摘要篡改、unsupported、未来任务规则、类型/大小/循环及输入输出隔离。全部67及奖励后态是合成向量；真实证据只用于配置对照。

只运行本任务专属测试，没有运行实服／浏览器／资源／全系统测试。模型尚无生产引用，未实现消息旁路归因、write前RX水位、发送门禁、journal、外部存档核验或可领取入口。choice2授权状态不因本交付改变。完成后停止写入，待 root 独立验收。
