# T1003：主人 5 对当前报告移动怪的一次候选请求独立审查

结论：**策略与原 5 合同兼容，可按此次明确范围实施；不是执行时必定在 8 格内或必定成功的保证。** T991 将静止主人/静止怪写成首批最小工程范围，并明确“是否拓展移动另作决定”，不是原服务器禁止移动怪。T975 已核原客户端选择/98 发送路径不以怪移动为拒绝条件，服务器按处理时双方 current 判范围、射线和其他条件。本次只解除 skill5 的怪物 C=T 前置；主人仍须现有权威静止条件，不借 T970 的移动主人资格。

范围：只读指定主库与有限相关代码；所有自有产物在 `/private/tmp/t1003-exclusive`。未修改产品/共享文件，未连接实服/网络/SQL/Chrome，未控制进程、读取凭据或创建子代理。没有重复原二进制研究。本报告基于 `reviewed-source` 固定副本，逐文件 SHA256 见 `source-hashes.json`；root 并行后续改动不属于该固定基线验收。

## 合同依据与边界

- T975 report 原客户端补查：00434ba0/00433340/0041cbc0 已选怪目标可发送98；不存在怪物 C=T、moving 或本地8格前置。服务器 GetCreatureInfo 取 current；同图/射线失败8，距离失败3，怪物存在/死亡/物种条件可失败5/7。
- T991 report“现网关投影与最小实施边界”：静止是最小首批选择，移动扩展另决策。5 的 HP 吸取、七级 MP/CD、kind4、HP BD+精确MP扣费+匹配99、名义伤害一次投影、历史身份及无重发仍原样成立。
- 两份 source.json 的 server_asm SHA 都是 `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`，client ASM SHA 都是 `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`。这里只核已归档来源一致，不重新运行原程序或验证当前数据库。
- revision 只表示网关已接收的同代怪物运动/状态更新；不能观察未发78的 AI queued 意图或在途包。即使 C/T 和 revision 均没变，服务器仍可能拒绝；不需要为一次原协议候选请求制造包络保证。

## 最小实现钩子与已确认缺口

1. `gateway/standalone.py:626–655`：6A/B/C 建立 kind4 entry 时初始化整数 motion_revision=0；每个已解析、命中当前同代 kind4 的78递增，包括同值重复包。6E会更新坐标/状态，亦应递增。换代由 entry_generation 隔离；未知实体78不建立候选。revision 不能接受 bool/float/缺失，不能超过 JS safe integer 或饱和后继续认可旧前像。若溢出/异常，候选必须 fail closed。其它实体不必添加此字段。
2. `gateway/owner_snatcher_session.py:126–172`：拆分主人和怪物位置校验。主人保留 motion_proof、无 attack taint、generation0、position_valid、合法 C/T 且 C=T。怪物保留当前身份、存在/活、合法 C、有则合法 T；已被标为移动记录却缺 T（例如仅 deadline）应继续拒绝。距离仅用 latest reported C 与主人 C，Chebyshev<=8；T可以在8格外但必须合法。不要把地图 attrs 或未来路径证明增加成本次目标。
3. **预览到入口竞态必须端到端封闭。** 当前 HTTP expected 只有 skill/level/mp，入口才 frozen：浏览器尚未收到已由网关接收的78时，旧预览仍可提交并被入口采用新状态。root 提议 expected 新增 `target_motion_revision` 是正确最小修正：严格整数且精确等于当前 entity revision，入口及最终 write guard 均验证。target 保留原 key/resource/entry_generation 三字段；OwnerSnatcher pure/receipt 的身份形状不变。request cache 的 intent 精确比较也应包括新增 expected 字段。
4. `web/owner-snatcher-ui.js:14–17,56–75,105–142`：改怪物位置资格，preview 记录服务器发布 revision，previewValid 比较修订并在 entity 事件/paint 时撤销。confirm 发送 frozen revision，不能临确认重新取新 revision 填回旧预览。6E、同值78、A→B→A 均撤销；状态快照现 sync 清 preview 可保留。UI 直接写“按当前报告位置请求，服务器最终判定”；范围说明不能宣称移动全过程8格或必成。
5. `owner_snatcher_session.py:265–278`：沿原 transport write lock guard 重核完整 frozen 资产、MP、HP/技能、配置、当前身份/CD及新 revision；不另建绕过共享锁的发送通道。`_owner_snatcher_current` 写后只核身份/上下文等原条件，**不要让正常写后78的 revision 变化取消99/HP/MP收据归属**。
6. `tests/browser/test_fireball_live.py:324–342,531–572,600–609`：skill5 独立 chooser/prepare/body 更新，取消静止怪等待作为必要步骤；仍只一次正常 UI 预览取消/确认，旧预览失效就停，不自动重选重发。主人接近后仍必须按原守卫 resync，宠 HP/MP 回退/资产异常继续停；不能借候选扩展掩盖 actual02/03 原停止理由。3/5/7/8 和 unknown 沿现 receipt 记录后停止。

## 共享影响

新增 kind4 字段不会扩大其他技能候选资格，但 fireball_session:153–171、monster_stun_session:216–235，以及 area_stun/area_damage 的 target_state 都复制整个 entity，仅移除 received_ms/observations。因此这些技能排队写前遇到同值78/6E也会因 revision 变化而更严格撤销。此为可解释的收紧；需在共享回归中明确，不能把 revision 随手从 target_state 移除以“修复”5的ABA测试。

5 HTTP schema 变化要求单元 fixture、UI 请求断言、live driver body 同步；receipt expected 仍是 mp/cost/hp/max_hp，不能把请求 expected 和收据 expected 混为同一字段集合。旧前端缺 revision 应拒绝而非默认0。

固定基线 SNATCHER_EXTRA 列表没有直接列 owner-snatcher-ui.js/standalone.py（OwnedSession基础列表是否已含应一并核实）；实际执行的来源hash应覆盖此次有行为改动的文件，以免只记录旧闭包。

## 离线探针与必要测试

已执行 `python3 -B /private/tmp/t1003-exclusive/probe.py`，输出 `probe-result.json` 七项全部为 true。探针从固定源 AST 抽取真实 `_owner_snatcher_selection`、`strict_equal`、`entity_motion`，只用合成字典和字节，不构造网关/连接、不执行驱动：

- 基线拒绝移动怪；基线 A→B→A 和重复同值78通过旧 frozen 比较。
- target_state 新增递增 revision 后，两者均被已有严格比较拒绝。
- 入口重新冻结自身仍可通过；显式将 UI preview 的 expected revision 与当前比较才能拒绝入口前竞态。

这是原实现缺口和修复挂点的离线证明，不是最终产品通过测试，也不是实服证据。

root 实现后最少需覆盖：移动怪合法 C/T 且 C<=8成功写一次；C>8拒绝；非法/缺失C、非法T、移动记录缺T拒绝；移动主人与 resync-needed 主人拒绝；入口前 revision 变化拒绝；写锁等待间变动、重复78、A→B→A及6E撤销零写；换代/死怪拒绝；写后继续移动仍可三证确认；3/5/7/8和unknown零重发；静止6A/B无T继续可用；新增 HTTP 字段缺失/bool/float/溢出拒绝；UI preview/cancel零POST、旧revision preview事件撤销；共享技能候选与receipt回归。

未发现还需要扩展原合同研究才可实施的阻塞项。实施和实服结论由 root 按当前独占范围另验；本审查到此完成。
