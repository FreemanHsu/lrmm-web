# 客户端十一验收矩阵

从 [主线复现](../../../../server/acceptance/v010/MAIN.md) 的 `131f3a0b3095c940270f004b619d0b7d99f36ea9` 读取历史资料。[附表](focus.tsv) 来自本轮计划 `lrmm-web-phase-11-plan.md`，整份计划 SHA-256 为 `ea330f436b91d397a8b555b5c24c31091208cd174be92e1f46131dcc58620912`。选择 1A、2A、3A、4A。原服仅作历史和离线对照，双入口分开，自研保持 v0.10 参数。未接任何服务即可复算。

|表|主键与用途|
|---|---|
|[352 项](items.tsv)|S0 原版编号。按 `batch`、`finding`、`case`、`flow`、`web`、`h` 检索。旧 `finding` 的局部 74、待适配 46 优先复核。延期 72、取消 3 逐项核边界，其余沿用 93、变更 40、重做 24 仍需本轮证据。|
|[30 场景](cases.tsv)|11A01–22、11B01–04、11C01–02、11D01–02。旧包状态仅作对照，D 按独立副本验收。|
|[16 流程](flows.tsv)|F01–16 独立签收，`core` 是旧核心用例，`case` 是主查场景，`cases` 含交叉路径。F16 旧四小时与异机要求保存在 old_acceptance。本轮恢复实玩见 11B03、11C02。|
|[A–I 索引](web.tsv)|保留 WEB 前缀。102 行中 94 行在[历史对照](../../../original-client/resources/crosswalk.tsv)有 941 对关联，余下 8 行保留理由及本轮复核场景。无原版编号的行不虚构对应功能。|

`source` 的行号、`behavior`、`original`、`original_case` 和 `legacy_web_s0` 区分原版目录、证据等级、建议动作及旧网页记录。另见 [S0 机制](../../../../research/s0/e/features.tsv)、[H 归属](../../../../research/s0/h/coverage.tsv)、[H 设计](../../../../server/design/rules.tsv)、[玩家流程](../../../original-client/PLAYER-FLOWS.md)。`h_policy` 是原决策，`policy` 是 v0.10 取舍，`decisions` 为关联场景涉及的[决定编号](../../../../server/acceptance/v010/DECISIONS.md)。`entry` 在单项表相对 web，`go` 相对 server/internal，`old_ref` 的行号按[源码复核](../../../../server/acceptance/v010/matrix/REVIEW.md)对应的 5b5631f2 解释。场景表的旧证据相对 server/acceptance/v010，V0.10.md 相对 server/acceptance。历史文件路径不会随当前源码变动。新候选以 `expected`、`retest` 和本轮计划为准，负责人见 `owner`，实际复核人见 `reviewer`。

## 原服缺口

`legacy_web_7_10` 保留早期交接，`legacy_checkpoint` 补入[后续实测](../../client-7-10-checkpoint.md#原服尚缺的证据和复验条件)。七的邀请撤回、服务端超时与双方权威成交查询仍缺。八缺攻击宠技双端位置、抵挡、打断及高等级兑换。九缺 NPC 262、145/146 对应、独立击杀信号和收费落点解释。十缺邀请到期回执与特殊活动资格。八 W 已有失败核账，十 AZ 已有普通药水交接，这两项比早期交接多了样本。保留原服限制，不连接 1707，不用新服行为反签。

## 录入与复算

从该工作树根目录使用 Python 3.11+ 标准库和本地 Git，先检查当前表，再输出空样板。

```sh
M=docs/evidence/client-phase-11/matrix
python3 -B "$M/test_matrix.py"
python3 -B "$M/matrix.py"
python3 -B "$M/matrix.py" --show K30
python3 -B "$M/matrix.py" --template 11A14 11A15 11A16 K30
```

1. 每次样本在本目录 `runs/` 新建一个 JSON，文件名用日期、序号、简写组成，按字典序先后复核，仅用 ASCII 字母、数字、连字符、下划线。文件名去掉扩展名即 run。只填实际覆盖的编号，每项一行。报告先去敏，`evidence` 填仓库相对路径，可用 docs/evidence/client-phase-11/ 下矩阵目录以外的 Markdown、TSV 或 server/acceptance/CLIENT-11.md。原始日志、请求凭据、截图和存档留私有目录。
2. 填日期 YYYY-MM-DD、工作树、40 位运行源码提交、二进制与 SHA256SUMS 的 SHA-256、内容 ID、schema、实际系统和浏览器、样本起点、复核人。通道限「原服离线」「合成」「自研接口」「自研网页」「服务负载」「存档演练」「管理页」。网页只记通过普通控件完成的动作。原服离线及合成对照可关联所比的候选摘要，在 sample 明示实际输入和版本差异。没有可关联的包时先单列离线报告。
3. 分列操作、页面提交、受理、写入、事件、终态、独立重登、实际结果与缺口。未覆盖全项填「待验」，拒绝和无写应写出实际依据。无适用阶段明确写理由。通过须 `gap` 为「无」。部分证据可多次追加，不会自动合成为通过。失败保留，复验已有明确结论须在该行加 `supersedes` 指向前一个 run。对延期或取消的原版动作，若需「不适用」，须以自研网页核边界并填带本项编号的 `reason`，保留不开放的依据；已开放子项和对应范围场景仍单验。
4. 冻结时在 [target.json](target.json) 填入 `{"AC":"联合包清单摘要","D":"独立包清单摘要"}`，值各为 64 位小写十六进制，尚未冻结的键省略。旧包和归档主线包禁止作为签收版本。其他版本只保留在 observations 中，`--show` 显示全部记录。新包需按影响复审，旧实玩时长不能转入。11B04、11C01、11D02 分别以服务负载、存档演练、管理页作归纳签收，其余通过均需自研网页。其他通道另列，人工复核报告内的补证。
5. 11B03 自然新号单独填一份待验样本，actual 中明确写 Lv50。恢复样本签收时另加数字 `active_seconds` 和 `lv50_run` 引用前述独立样本。须同包、不同样本，单次登录恢复后净活跃至少 7200 秒。输入文档另附连续时间线、刷新和断流前后登录核对、其他模板和收益抽验。
6. 新增记录后执行以下命令。只由脚本重建四张表，`--strict` 遇到未签或失败时非零退出。脚本核结构、映射、版本选择和必要字段。实际设备、操作、账本、报告内容、冻结包指纹、旧页切版与人工签收覆盖范围仍须独立复核。

```sh
python3 -B "$M/matrix.py" --write
python3 -B "$M/matrix.py"
python3 -B "$M/matrix.py" --strict
```

## A6 源码核对

下列为 131f3a0b 上的静态复核。网页入口、拒绝提示、无写入和独立重登尚须在候选上验证。每项按 items.tsv 的 expected 与 retest 查对应入口。未开放动作不执行破坏性尝试。

|范围|静态路径及复验重点|
|---|---|
|11A17|[创建表单](../../../../web/remake.js#L19) 只提供创建和返回。[角色路由](../../../../server/internal/httpapi/api.go#L82) 列模板、创建、选择和取消。未登记路径在同文件 L246 返回 501，已退役路径返回 404。核删除、合服改名无误导入口。|
|11A19|[公会动作](../../../../server/internal/store/guild.go#L193) 限基本会务，未识别的动作拒绝 INVALID_REQUEST。[公告](../../../../web/remake-social.js#L98) 禁止普通玩家发言，[服务端](../../../../server/internal/store/social.go#L61) 拒绝 SOCIAL_DENIED。公会内部公告另按权限验收。普通[经济动作](../../../../server/internal/economy/inventory.go#L202) 与直接交易不代表市场、活动、公款或攻城开放。攻击在 [game.go](../../../../server/internal/session/game.go#L329) 校验目标，另核玩家不是可攻击怪物。|
|11A20|[宠物面板](../../../../web/remake-pets.js#L71) 有穿卸腰带。[服务端](../../../../server/internal/pets/pets.go#L282) 只取 1330，重复穿戴 PET_EQUIPPED，卸下失败 FULL 时保留原件。核腾位、转手和重登，不推断成对饰品、时效、转移或共鸣。|
|11A21|[宠物操作](../../../../server/internal/pets/pets.go#L196) 走实例、地点与动作检查，未知动作可能先被实例或存放状态拒绝。另核扩槽、售弃、转换及保护材料无入口。[任务](../../../../server/internal/quests/quests.go#L252) 仅支持已知任务接取及完成，无旧动态脚本调用或通用任务取消动作。对照三珠两段实际扣除，保留 W51–55 处置。|

## 本机检索

在专树根目录运行 `python3 -B docs/evidence/client-phase-11/matrix/view.py /新的私有目录/review.html`。输出文件须不存在。导出前核四张表与运行记录，导出文件内嵌三张结果表、旧交互决定和逐次证据，不读原始凭据或存档。浏览器直接打开，无需服务。切表重置搜索，空格分词取交集，按当前表内的编号、正文和观察检索。待验和失败优先展示，按版本标出异版记录。快照只覆盖生成时的记录，后续签收应重新导出，保留历史文件与严格检查。
