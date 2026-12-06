# T123 · 普通3704部分确认恢复的独立证据审查

2026-12-07，审查基线 `9fc3812f994c7e61fabd7fb724579da9482aa962`，分支 `codex/1707-complete-client`。仅离线读取安全报告和源码、导入纯 validators、运行相关 unit；未调用任何探针 main、HTTP、浏览器、SQL、游戏或凭据路径，未读旧 system.dat，未提交。只新增本任务单。

结论：实际证据支持 T118 的一次 source85-only 拆分中断、旧意图锁存 unconfirmed、新会话不重发与 split 保存；支持之后独立 T121 新合回意图的双85确认、正常重登和 merged 保存。未发现使本次这些有限结论失效的虚假确认或资产漏核。保留两项明确问题：公共 UI 在重登入图后丢失旧 receipt 提示；T118 的“正常重登”实际经历一次登录阶段重试，不能叙述为首试成功或全程无重连。

## 源码与输入哈希核验

逐文件重新计算 SHA256，T118 的34项 source 起止、T121 的63项 source 起止、两份 T120 各3项 source/2项 input 起止全部一致，且与审查时磁盘字节一致。T121 的 source_digest 独立重算为 `621fc902c04ee3a97c4e7260731e84fae7c2914d4861915d25db109a3708581b`。不是仅查看 `source_hashes_stable=true`。

| 实际报告 | SHA256 |
| --- | --- |
| `var/t118-transfer-partial-live/report.json` | `8978eb42343d35cabd6cba3ec02724a9f30918e7bc09acace197e03f6f0f25ef` |
| `var/t120-split-save.json` | `1221394a872086d1ba6e26b733146f5b0daca9895742a9061ffad19faa6547a8` |
| `var/t121-merge-after-recovery-live/report.json` | `628c3b634b4b35aea63527a387f25537204a524284b4590f0e01e74865daf910` |
| `var/t120-merged-save.json` | `7e920f0e7e11f0af8edb552117562ec10f1b3b810e073d577949bdfcacb8b822` |

T118 输入绑定固定 T113 live `4e8c7b6d67899f84bfd8dcb954d9ebc20bfdd248f47c55b90514f6ef30a57322` 与 SQL `0157b313ed2ad7b5e72c22be75479cc3bb3c5c7976d54c6d373c1fc5deb9b34d`。split SQL 精确绑定上述 T118 字节；T121 精确绑定 T118、split SQL 与两份 T113；merged SQL 精确绑定上述 T121 字节和 T113 SQL。不存在用旧正常报告替代本次中断保存的断链。

root随后归档至 `docs/evidence/t118-transfer-partial-live/{report.json,events.ndjson}`、`docs/evidence/t121-merge-after-recovery-live/report.json`、`docs/evidence/t120-split-save.json`、`docs/evidence/t120-merged-save.json`；本审查再次逐字节确认这五份归档与var原件相等，历史报告内部原路径保持不改。

实际 source 集合包含冻结、未接线的 `gateway/pet_lifecycle.py`，SHA256 `f211be26f2c72edb006940900bfb77aca31726f3ffb3a20c66f1cd8dd020c4eb`；本审查未改动该文件。HEAD 本身不包含全部工作树字节，不能拿提交号代替这些指纹。磁盘指纹及 root 的 loaded-source attestation 不能由本离线审查升级为独立的进程内存版本证明。

实服冻结解除后另用不可变Git对象复核：原已跟踪源取 `9fc3812`，实验时已存在但尚未跟踪的pet_lifecycle取 `78c1e40`。T118的32个代码文件、T121的52个已跟踪代码文件全部与报告hash一致。T121另7个生成JS不在上述Git树内，按审查时磁盘重新hash仍相等：animations、avatar-assets、effect-assets、game-catalog、gameplay-assets、runtime-calibration、world-data。后续功能开发改动工作树不构成本实验运行期hash变化，复核历史应使用上述版本与保存指纹。

## T118 真实切点与旧意图核验

原始 `events.ndjson` 的 epoch1：id42 为 `t118-split-once` pending；id51 是唯一 inventory_delta，源18普通3704从986变985；id52 为同请求 unconfirmed；id54 才发布 reconnecting。没有目标79的85投影，也没有 confirmed 事件。`cut.json` 与报告 cut 逐字段相等，切点仍为 pending、source_observed=true、target_observed=false，唯一83的发送 epoch 为 `[1]`。

代码审阅 `test_inventory_transfer_recovery.py:226`：先调用真实 `super().on_packet`，之后检查同 epoch/client/world/zone、同 InventoryTransfer 对象、同 request_id、完整 before/after、`_observed == {18}`、`_changed == {'18'}` 和未终态。没有另行调用 observe 伪造证据。abort 使用完整 current 守卫，再抛 ConnectionResetError；`gateway/client.py` 在逐包 await 回调处直接退出，不继续处理可能已缓冲的 target85。目标先到、无变化/错误85、full68、终态或上下文换代均 fail closed，不生成成功 cut。

自动恢复 epoch2，以及正常 logout 后最终 epoch5 的完整快照均为18×985/79×1、32物品、8宠、金币4172224835；旧操作对象、原缓存先锁存 unconfirmed，后续新会话 operation=null，旧 request_id 不复活。累计 zone send 只有69×3和83×1（连接认证64与心跳另行排除）；累计83只属 epoch1，证明恢复和重登没有经济重发。这里的 epoch1/2/5/6属于探针自己的 StandaloneBridge，不能与持久 HTTP 网关 epoch15/16/18/19混为同一计数器。

补充实际边界：事件 id99/107 为 epoch4 login/characters，id112 为 epoch4 reconnecting/retry2，之后 epoch5才入图。探针的通过条件允许此认证阶段重试，报告六个 checkpoint 没单列中间失败尝试。安全白名单事件未保留异常原因，本审查不能判断原因。应表述为“显式正常 logout/login 后，经一次登录重试取得完整快照”，不能称全程无额外重连。

审查时补算辅助文件指纹：events `85fd3e9f988549ccde1f6089ea93345c00780d0a636b3084cada8b6ab5a71306`；cut `589bad7dd2e04968edea39c933b3f8a3de852b9e9e68469110923d6c5fd8478a`。这些是此次审查的辅助文件指纹，不冒充原报告已内嵌的运行期事件签名。

## T120 split 与 merged SQL 核验

不仅重跑 `live_assets/verify_assets/validate_schema`，另按 `(socket_type,socket_num)` 自行构造预期集合、逐字段比较完整 SQL 行。split 恰32项，只有原18的 count=985及新增79的 count=1；merged 恰31项，18恢复986、79不存在。所有原31物品的 owner、serial、物品/位置、count、opt/opt_level、synergy/synergy_level均相符。普通3704 serial为字符串 `"0"`，split复制同值合法；806槽17×1的 serial始终 `7716259040861298689`，选定17/18/79 duration始终0。

8宠的完整已查询 SQL 投影（owner、position、hench_order、monster_type、64位serial）与固定基线逐行相等；全部序列号用十进制字符串保留精度。金币始终4172224835。分别与最后完整 live checkpoint 4和11核对所有可见物品字段、宠物位置/种类和金币。不是只核3704数量或总行数。

schema_numeric_rows 重解析与固定 schema相等，schema hash、固定只读 queries、verification结果均复算一致。两份报告 console_logged_out=true，三次 offline 采样分别都为 epoch15、epoch19。时间顺序为 T118结束18:47:42.994757Z → split SQL 18:47:56.652503–18:48:00.506990Z → T121 18:48:19.351489–18:48:23.046631Z → merged SQL 18:48:48.236667–18:48:52.057709Z，均为2026-12-06 UTC（本地12月7日）。

工具对最后 asset-bearing checkpoint 缺字段会拒绝，不回退旧快照；要求其后真实offline。固定SQL仅查询已有投影，不提供修复、补偿或任意查询入口。两个结果都明确 `transaction_ack_proven=false`：SQL证明最终观察到的保存状态，不能倒填旧拆分确认。三次offline采样不构成账号锁，唯一操作权仍依赖root外部约束。

## T121 独立新合回核验

纯 preflight 对实际四份输入再次通过。实际网页首次 epoch16完整32物品；取消阶段0新增转移请求/83。新 request_id `396547de-87ce-4630-b6e5-18c6b41dde4c` 与旧拆分不同，精确79→18/count1。原始报告事件严格为同epoch16的 id417 pending → id418 源79×1清空 → id419 目标18从985变986 → id420 confirmed；两85均在pending与confirmed之间，before/after完整匹配。确认路径没有拿新快照替代双85。

转移HTTP恰3条：新merge、同ID同正文cache、仅epoch改为15的旧epoch探针；响应分别200、200、409。cache/409/refresh后的每个 checkpoint仍恰1次83。正常logout后 epoch18重登，83=0，最终 epoch19 offline；两个online会话计数 `[1,0]`，无reconnecting/transitioning/failed事件。全部10个在线 checkpoint的物品、宠物稳定字段、金币重新核对；不只核最后截图或 passed旗标。

T121归档旧意图与T118原操作字段完全相等，始终unconfirmed。合回确认属于独立新意图，不是自动补偿，不证明旧拆分曾收到完整ACK。截图由root另行目视；本任务未打开浏览器，也不把截图目视计入自己的验证结果。

## 缺陷、保护范围与未覆盖项

1. 公共 receipt恢复提示缺口仍存在：`gateway/standalone.py:87` 清空 inventory_intent/requests，新世界也没有旧 operation。探针 `prior_session` 是独立归档，不是UI已保留历史提示。用户在恢复后不能从当前公共 receipt看到该旧拆分的unconfirmed；本次安全恢复成立不代表此产品缺口修复。
2. T118 checkpoint命名不足以表示登录重试细节，须保留上述 epoch4实际事件。它不导致假confirmed或重发，但若仅复述“正常重登成功”容易扩大可靠性结论。
3. 未发现本次探针绕过双85、重放旧83、错误abort新上下文或漏掉选定资产的缺陷。既有8项边界unit覆盖错误切点/旧上下文/取消/新快照不倒填，源码与实际事件相互印证。此结论不等于所有并发交错或所有协议拒绝路径均已实服覆盖。
4. 其它旧物品 duration明确排除于相等比较；宠物live比较允许HP/MP变化，SQL未查询成长/生命/魔力等全部字段。不能写成所有原始120字节宠物记录或数据库全部列完全不变。普通堆叠serial可重复/零，不能套806的唯一身份规则。
5. T118为in-process真实游戏连接探针，`real_browser=false`；只验证此单一 source-first断线切点。T121是真实网页新合回正常路径。目标先到/full68/错误包/取消边界unit、真实拒绝、其它数量/资源/切点、多人并发、长时与完整经济系统必须分别标明，不能由此次通过外推。事件/报告是受审客户端的观测记录，不是服务端事务ID或签名审计。

## 已执行离线验证

- `python3 -B -m unittest discover -s tests/unit -p test_inventory_transfer_recovery_probe.py -v`：8/8通过。
- `python3 -B -m unittest discover -s tests/unit -p test_inventory_transfer_save.py -v`：21/21通过。
- `python3 -B -m unittest discover -s tests/unit -p test_inventory_transfer_merge_plan.py -v`：17/17通过。
- 在禁止 socket connect 的临时解释器中导入纯验证函数，对实际报告执行preflight、split/merged SQL、schema、全部checkpoint、哈希digest、旧意图与417–420事件复算通过；额外手工字段映射的独立SQL相等断言通过。无main/网络/数据库执行，无新合成实服报告。

上述46项unit仅为离线边界验证；实服结论来自本次明确列出的真实报告、事件与随后独立保存检查。T123子范围审查完成，不代表完整客户端交付。
