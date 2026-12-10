# T1216 · 普通1018固定配置核对设计

建议**仅查询1018，一次固定SELECT，预期1行×51列**：完整49个item数值字段，加item_count=1、effect1018_count=0。9004复用现provider绑定的T387已验配置，不夹带另一次9004/hero/存档查询。本目录只有离线设计和纯匹配候选，未执行SQL，未读取凭据，也未干扰root正在进行的877保存。

## 固定查询与原预期

- 精确可审查SQL：`query.sql`（末尾仅文件LF）；传给既有transport的是 `matcher_design.QUERY` 或只去掉文件末尾LF后的同一字符串。无参数、无任意ID、无报告值插入SQL。
- SQL UTF8正文1565字节，SHA256 **ebb762aa7243441f64b6899a5feb731fa318844755b2ce4751cc5c66cdf635fb**。
- 固定 `S_Data.s_item WHERE idx=1018 ORDER BY idx LIMIT 2`。49个数值列按原frm顺序以COALESCE(...,-1)投影；固定同idx的item计数与 `s_ItemEffectiveData WHERE item_idx=1018` 全部效果计数。没有读取字符串name/说明、NPC商店、其它物品、hero、账号或任何保存表。
- 完整字段顺序、expected_rows及每列映射均在 `query-design.json`；`matcher_design.py`亦固定51字段/完整期望，不接受调用方传入expected。
- 49数值仅6项非零：idx1018、price1000000、type4、maxCnt999、equip_type7、restrict_type2；其余43项全0。尾两列固定 **[1,0]**。不能把普通1018的restrict2变成保证位6，也不因为名字含“宠物”改成C3/01。
- 原1018没有effect行，本分支按equip7走SynergyItem/UpSynergyLv，不调用GetEchData。所以不复制877的“唯一effect + 三个值”共54列，也不伪造effect0/0/0。只核count0即可拒绝任何额外effect。

原预期来自T1213 `var/t1213/source-evidence.json`，SHA **b09ce0a9f8ca235f7ffb6a3005fe2d92a1d37f2b7decdcef8ea1890997e0125d**；原item offset130935的完整50字段/raw，item数值49字段，effects为空。T1213四原二进制/反汇编及四静态表SHA已核；本设计重新核该源文件pin及完整1018记录。源文件、原row raw SHA、四表和二进制来源SHA均保存于query-design.json.source。未来先归档该原证，再把固定路径+SHA加入执行源闭包；不让临时文件路径成为可替换的任意配置输入。

## 严格纯匹配规则

`matcher_design.matches(rows)`没有IO、transport、CLI、动态SQL或secret依赖：

1. 外层必须真list且恰1行，行必须真list且恰51列。
2. 每值必须 `type(v) is int`；bool、float、字符串与null均拒，不能先int(...)纠正观测值。
3. 51列严格逐项等于固定期望；没有“只看type/equip”的部分匹配。id、未使用的旧ech列、duration/生成字段、价格及所有零值也必须同。
4. LIMIT2暴露额外行并拒绝；同idx重复但其中一行被旧numeric过滤省略，item_count仍非1而拒；唯一非数值/空行则行数不足而拒。NULL数值会是-1，不等预期。效果计数必须0，不能用LIMIT1遮掉额外effect。
5. 单行无需按数据库文本排序重排。改变源码pin/字段顺序/期望或SQL正文必须另审；不能以观测结果反过来更新期望。

`check_design.py`18个有限检查首轮通过：正确1×51、缺/重复行、容器与列数、bool/float/string、NULL哨兵、错ID/子型/保证位/生成字段、隐去的重复行计数、额外效果、固定查询形状与SHA。这里未执行SQL语法或数据库，没有当前配置匹配结论。

## 9004可复用的证据及明确边界

现 `gateway/equipment_profiles.py`绑定 `docs/evidence/t387-equipment-configuration-01.json`，实际SHA **1aabc8865782aa83e79d2dbf6ee8a150f25062b70e081c1d036e95adf3e412fd** 与provider常量一致。T387 observed时间为2026-12-07T09:53:28.846458Z至09:53:30.964402Z；status=configuration_observed、read_only、matches_static_expectation及console_logged_out均true，differences空，9执行源前后SHA同。

本批逐项核9004的18个已观察字段：idx9004/type1/maxCnt0/require_level140/require_type0/require_value0/equip_type23/equip_part0=6/part1=part2=0/block_part0=6/block_part1=0/duration0/duration_type0/restrict2/ech_type6=ech_typenum6=ech_x6=0；它们与当前provider及T1213原9004行完全一致。既有type0 equip_able=201318434同provider hero_mask(0)。

这些已覆盖1018服务端目标type1和每个装备部位<=10的配置门，以及正常9004脱下/穿回使用的原level/mask/普通生成配置。1018随机分支不读取目标效果表或其余旧ech字段，也不读取目标option/option_level。因此此次新缺口是1018材料配置，不必为它重新查9004全49字段或hero行。

**可复用不等于重新观察：** T387没有声明runtime_loaded_verified、live_service_verified、equipment_transaction_verified、packet_success_verified或persistence_verified，五者原值均false，不能被本设计提升。T387不是本日当前SQL或内存快照。若root另有9004配置改变/来源失效的具体证据，须隔离provider并另定范围；本批未见此种差异，不能仅因“可多查”扩大唯一查询。

当前真实实例仍要未来fresh全8字段核；历史810的 `{slot:6,item:9004,count:1,option:8,option_level:10,duration:0,synergy:194,synergy_level:24}` 是合法取得证据，不是本次配置查询目标或SQL参数。当前袋内两201共鸣0不合格。材料1018×94也不能替代当前配置或未来源前像验证。这里没有安排脱下、穿回、施用或重复取得。

## 复用工具与root最小后续执行步骤

参考 `tools/check_enchant_configuration.py`及T1191归档：后者一次3×54固定numeric查询、complete/console退出/源稳定均true，报告SHA **6b056c7c0c52eab1b3eab8a9c87a048d67fb19d2aa9fdea4c40a4abd02f23989**。只复用其固定预期、源闭包和完整报告惯例，不调用它的material877模式、也不改其硬编码三行classify_rows。

最小执行封装沿既有 `owned_console_query.run_fixed_query` 和现有受控credentials loader；传唯一 `allowed_queries=(QUERY,)`。本设计未导入这些transport/loader运行，也没有读取任何setup-doc或凭据；matcher不是新的通用查询器。

root后续明确冻结实施/执行范围时：

1. 先完成/释放当前877保存操作；根据那时真实offline/完整close与独占操作权建立本次fresh前置，不沿用本设计里的旧epoch，不停服务或占用当前query。
2. 将原T1213证据、固定51字段/SQL/匹配器及既有transport依赖全部纳入执行源SHA；确认只授权一个1018 SELECT、最多一次owned console登录、无自动重试，fresh输出文件不可覆盖旧失败。
3. 通过既有loader仅在内存取凭据，调用一次 `run_fixed_query(credentials, QUERY, allowed_queries=(QUERY,))`；不向结果或日志输出凭据、底层原console内容、错误detail或额外SQL。异常只记经审允许的error_type/诊断，未知不补发。
4. 保存原tabular_rows、完整expected/fields/query及query SHA、源前后SHA、console_logged_out、root lease/runtime引用与前后offline证据。只有 `read_only is True`、明确console退出、完整严格匹配、source_hashes_stable及root前后边界全部满足，才能标 `configuration_matched`/complete。数据匹配不替代console退出，也不声称loaded memory或实际使用。
5. 退出与释放独占权；原报告成功或失败都归档，不追加9004/账号/存档查询，不因失败改预期。只有该材料当前配置前件完成，root再冻结产品provider/独立kind2 C4模型及未来一次1018玩家流程。配置查询自身零C3/游戏POST，不是资产/随机/保存验收。

执行报告建议固定：tool/profile_id/material_item1018/read_only=true/actual_game_server=false/source_commit/source_sha256_start/end/query/query_sha256/fields/expected_original/rows/configuration_matched/console_logged_out/source_hashes_stable/complete/observed_start/end_utc/lease-runtime-offline证据引用/limits。限界明确“current configuration only”，不得报使用成功、已穿回或完整保存。具体root封装仍待其独立执行授权；本批仅设计完成。

## 交付

`query.sql`、`query-design.json`、纯 `matcher_design.py`、生成/检查脚本与原首轮成功日志、`input-sha256.json`及`sha256.json`。无失败测试被覆盖；没有产品或公共工具改动，没有新工作树、网络、SQL、凭据或服务操作。完成停止。
