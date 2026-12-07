# T301 — T299 纯存档核对独立审查

2026-12-07，root 分派基线 `e9560c0`。独立读取 CURRENT、T299/T292/T296 任务记录、T299 模型与原测试、原 T247 `starter_reward_save_model.py` validator、`PetView`/`pet_entry` 解析链，以及固定 T250-04/T292-01/T296-01 非秘密归档。结论：**本次有限审查未发现可使被测字段漂移或错误输入伪称匹配的阻断缺陷**；不验收 T300 driver 或真实保存。

仅新增 `tests/unit/test_pet_pocket_save_review.py`、本文和 `var/t301/`。未修改生产、原模型/测试、公共文档、历史证据、Git、helper 或共享缓存；未执行 HTTP18800、SQL、console、浏览器、游戏/服务进程操作，未读取配置、凭据或运行时 journal。Python 均使用 `-B`。下述新 SQL 行全部由已归档旧结果显式合成，绝非当前数据库观察。

## 选定 SQL 列与原内部序号

模型直接复用原固定五表查询/元数据/计数/行 validator。观察范围为 hero 11 列、item 12 列、pet 32 列、quest 4 列、skill 5 列；hero 另有原名称二进制匹配结果。没有动态表名、用户、角色槽或扩列。实际旧 profile 是 1 hero、12 item、6 pet、0 quest、0 skill。

`expected` 从 SHA 钉住的 T250-04 `comparison.stored` 深复制，所有选定列进入按 serial/item 地址索引的完整差异比较。唯一宠物例外是原 `(position=1,hench_order=0)` 的内部 serial **7716366045677772801**，允许 `hench_order=19`。其他五只各自 serial 及所有字段保持；物品允许原证据中的 serial0/重复，但地址唯一，每个地址完整字段严格保持。resource208 相同不能代替内部序号归因。

hero 仅 `now_zone_x/y` 从旧 93/111 更新为当前公开坐标；当前公开值又与 T292 after 的完整稳定投影比较，故只有归档的 **107/108** 能匹配。同步改 SQL 和 public 坐标仍 mismatch；不能借 SQL 预期从 current 构造而扩大允许坐标。任务/技能任何新增行或公开新增内容均拒绝匹配。

## 公开字段与实际 120B

独立归档核对确认 T292 before/after 移除源0与目标19后其余全部公开内容相同，源/目标实际头两字节分别 `01 00`/`01 13`，余118B完全相同。T296 六宠120B逐只等于 T292 after。

源码在历史 before/after 和 current 每次均对实际 `record_hex` 加 `67` 后调用 `PetView.from_packet`，底层要求恰121B及合法地址。完整重建 view/origin/raw_hash/revision/provenance/stats_current，与传入行严格 JSON 比较；不是仅信任摘要。新增测试同时修改实际level字节、两份record_hex与两份hash而保留旧level投影，仍 ValueError。

跨会话只删 `epoch`、`player.entity_id`、`pets.*.generation`，其他公开字段与未知新增字段仍参与比较；generation 必须为各宠独有正整数，当前epoch必须大于历史15。inventory、坐标、HP、stats、duration、完整raw都未归一。较新epoch只排除明显旧会话值，不认证真实来源、新鲜度或正常退出；这些明确归外部driver。

## Schema、范围与错误输入

原 validator 要求五个唯一 BASE TABLE、精确完整 metadata 分组/列名、每表唯一ordinal、整数型及 serial/exp bigint；按观测 signed/unsigned 位宽与已支持字段位宽的较小值约束。SQL输入须精确 Python int；bool/float/string/NULL不能通过数值验证。nullable元数据可以合法存在，但NULL实际数值仍不能冒充完整行。前后计数须相等，并与传输行数一致；不将计数相同解释成事务快照。

owner/角色槽固定1，hero serial/name/type独立门禁；物品地址只准口袋0..79或装备0..14，宠物只准活动0..2或口袋0..19；重复地址拒绝，宠物serial还要求非零唯一。独立测试将重复行加入并同步增加两次计数，仍因地址重复拒绝。合法地址变更返回 mismatch；跨容量则 ValueError。

独立测试验证 unsigned bigint最大值 `18446744073709551615`、signed bigint最大值 `9223372036854775807`在允许schema下保留为精确十进制字符串并返回 mismatch，各自再加1均拒绝。元数据表归属移接、重复ordinal、重复表、owner/slot同时改2也均拒绝。

非阻断文档精度：T299原任务说明“不支持或不完整公开形状直接ValueError”略强于实际行为。`inventory=None/[]/缺equipment/非规范嵌套地址`返回包含具体public差异的 **mismatch**，随后跳过依赖映射；顶层门禁/宠物非法形状等会 ValueError。新增测试证实这两类均不能 match。root随后仅澄清T299任务文字与函数docstring；本agent不修改原文或模型。把最终docstring在内存中换回旧文字即可重得原模型完整SHA，证实运行代码字节未改，见 `var/t301/docstring-only-check.json`。

## 时效与证明边界

所有选定 SQL duration 保留旧值；8326仍要求10800。新增 public 与 SQL 同步改10799的组合测试同时产生 `public.inventory.pocket.0.duration` 和 `sql.u_item.0:0.duration` 差异，不能以两边相等逃过历史守恒。pet raw92/96与SQL duration以 `interpretation='unresolved'`分别保留，不解释单位/耗时关系。base stats/race/max level等选定SQL字段虽然严格守恒，仍未声称已建立到public的映射。

成功输出仍为 `persistence='partial_field_observation'`，保留 `old_sql_is_new_observation=False`、`permanent_pet_identity_inferred=False` 和 unknown。只证明提供的数据在指定列/固定样本中相符；不证明当前SQL确实执行、账号归属、时间新鲜度、查询顺序、正常关闭、动作轨迹、未选字段、保存队列屏障、原子性或崩溃耐久。T296原报告本身明确 `sql_reexecuted=false`、`persistence_verified=false`、无当前私有starter snapshot；本审查没有补造owner/barrier。

## 实际测试与范围说明

- 新增8项独立边界：首次 **8/8通过，0.159秒**，`var/t301/independent-unit-01.log`。
- 精确加载 `test_pet_pocket_save_model` 与 `test_pet_pocket_save_review`：**22/22通过，3.152秒**，`var/t301/scoped-unit-01.log`。原14项实际复跑；新8项没有复制原348SQL/118B逐项矩阵。
- root澄清文档后的最终精确复跑：**22/22通过，3.147秒**，`var/t301/scoped-unit-final.log`。
- 中间使用宽glob `test_pet_pocket_save*.py`误纳入同期已出现的T300 driver 12项mock，**34/34通过，6.817秒**，保留 `var/t301/combined-unit-01.log`。没有执行driver CLI或真实查询；不依赖该12项、不据此验收T300。随后改用上述精确22项确认本任务范围。

没有完整默认回归或实服测试；对纯审查/新增边界测试，本次结果仅适用于下列实际源码与固定归档。

## 实际 SHA256 与停写

首次测试前后指纹一致，详见 `var/t301/source-before.json` 与 `source-after.json`。root随后只改上述两处文档；最终实测指纹见 `var/t301/source-final.json`，其余审查来源保持相同。下表模型SHA为最终版本（原模型为 `ca527bae27ebade115cb58fda0e2fbb5f598b904827697871f854315e92ed1dd`）：

|文件|SHA256|
|---|---|
|`tools/pet_pocket_save_model.py`|`d5b91e0e575ddd50eec3e3eefb85ec5416fbf64f0dbf0d69726223f740776cb2`|
|`docs/tasks/T299-pet-pocket-save-model.md`|`7e17405d57fe2f0108aee4f4414f140e51c930ce76e888e0cad1eec65ce46a66`|
|`tools/starter_reward_save_model.py`|`e35105940689fd4e7afeb771e0dcccb39e49e470f9019a3fba42a01d3f565861`|
|`tests/unit/test_pet_pocket_save_model.py`|`1c3404f033b70b891fe839559ba889c8ca2568e0dd539f2adb0b7be3493b9e59`|
|`tests/unit/test_pet_pocket_save_review.py`|`4de9310b89e304180be16eb74c7b8ad977ec5aa94a9c42040adff73e787c29ce`|
|`gateway/pet_view.py`|`77fe15c5943c3ef9b1bf479d13137cf258772c1dc76555271354941193ba0e63`|
|`gateway/entry.py`|`67ee30db5af32a22e77a837bb4e3900ac36f1823c20d1647e39db9d9d682dd60`|
|T250-04 report|`5b2ab1911e4619aec3187aaee767fb0ce79f5b10fbe0178c2e1d3135bd25745e`|
|T292-01 report|`bb4ca5094e6c14df0637dfda150de0b17ddbb60b59846000f1a5072410edbe96`|
|T296-01 report|`72566263efefbfec14510b15c83992c75f156fc3c82aebbdc2a93d0ba886bd5e`|

交付root后停写。后续driver审查、冻结来源和任何只读实际SQL均不在本任务授权或结论内。
