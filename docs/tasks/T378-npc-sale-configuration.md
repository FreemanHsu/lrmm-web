# T378 · NPC90及七件出售候选当前配置固定查询

2026-12-07，分派及读取基线6c3f6b7。仅新增`tools/check_npc_sale_configuration.py`、`tests/unit/test_npc_sale_configuration.py`及本文件；未提交，未修改生产、共享helper、缓存、T372/T377。子agent仅离线准备，无18800/SSH/SQL/凭据/进程/游戏操作。真实执行由root持唯一操作权。

## 固定范围和输出

单条固定UNION ALL SELECT仅访问`S_Data.s_npc WHERE idx=90`及`S_Data.s_item WHERE idx IN (5904,5905,5906,5907,5908,5909,5910)`，无任意SQL、商人或物品CLI参数。NPC字段为`idx,type,birth_zone_idx,birth_zone_x,birth_zone_y,sell_type,sell_ratio`；物品字段为`idx,type,price,maxCnt,duration,duration_type,restrict_type,make_synergy_type,make_synergy_level`，列名/意义沿T077/T091/T225/T372证据。没有读取名字、用户存档、概率或其它商人。

报告`configuration={schema_version:1,profile:'npc90-items5904-5910-configuration-v1',npc:{上述7字段},items:[上述9字段七行]}`。物品按idx排列，保留所有实际数值；合法范围内价格、倍率、type、时效或restrict等与镜像不同仍返回`configuration_observed`，不能擅自修成550/825/50或默认0。profile标记固定查询结构和范围，不是已准许售卖的价格表。

所有字段COALESCE(NULL,-1)，后端严格非负整数、原加载字段宽度；布尔/浮点/字符串/负值/截断高位拒绝。NPC idx/map为u16、type/坐标/sell_type/sell_ratio为u8；物品idx在原20000表范围，price为u32、maxCnt/duration/restrict为u16、其余为u8。身份必须固定90与七件完整集合。每行固定10列，严格marker/padding；NPC LIMIT2、物品LIMIT8取额外一行以发现重复；另两个有界COUNT须恰1/7，即使旧numeric filter漏掉非数值行也不能误认完整。共9行，缺行/重复/多行/NULL/计数不符均拒绝。各UNION分支不提供原子快照承诺。

静态原UI候选门禁复用T377：七件客户端SCT列19均0，列20 restrict均2；本工具不读取或重解客户端。当前数据库配置仍须由root审查与原UI/profile范围相符，且真正操作前获取当次9C mode1/type2/ratio。数据库配置不能证明进程已加载，更不能代替服务端85→BE的单件删物/加GP双证。

## 安全传输、CLI及证据边界

沿已实跑T347薄适配模式，直接复用`check_starter_reward_save.REMOTE`；不复制远端console实现。不读取T102 system.dat，不自动发现凭据，只有实际执行时明确`--setup-doc`由既有loader内存读取；凭据通过SSH stdin进入既有REMOTE内存/受控登录，绝不放入argv、stdout、报告、原始console或错误文本。DB密码关闭回显后输入，固定命令按192字节确认分片。

单次自有console登录、单条固定查询，无重试。已有shell拒绝且不退出别人的shell；正常查询或SQL错误后正常退出到login；超时/未知提示仅关闭自有transport，不盲发exit。报告只保留固定数值字段/诊断枚举、source SHA及退出状态。transport不明时登录/退出状态为null，不伪称未发生。finally清空凭据并新核离线。

沿T338已跑helper，在取凭据前、进入console前、console结束后各新读离线状态，要求明确epoch/retry、world=null、not connected/not ready、close=epoch-1且三连接complete close；每次同时核source未变。分派历史offline44/retry0/close43、gateway55097/loaded529347e只是历史事实；工具不硬编码，root运行前须新核并填完整SHA。PID/源commit/loadedcommit为root attestation，不伪装工具实际检查进程。

离线入口：`python3 -B tools/check_npc_sale_configuration.py --help`或唯一`--print-source-digest`。digest必须读取本三文件及既有helper正确路径；拒绝混合参数，包括`--expected-retry 0`，无副作用。实际入口要求以下全部参数，缺少任何运行声明/配置先拒绝，不读取凭据或联网：

```text
--exclusive-root-lease --execute-fixed-query
--gateway-pid <当前自有PID>
--source-commit <主库40位SHA> --loaded-source-commit <loaded40位SHA>
--source-digest <本次离线64位摘要>
--expected-offline-epoch <当前值> --expected-close-epoch <当前值> --expected-retry <当前值>
--setup-doc <明确文档路径> --output <全新var/*.json路径>
```

source_fingerprints只含本工具/测试/任务单和既有`check_starter_reward_save/check_created_character_save/check_inventory_save/check_creation_slot/run_revive_math_probe/starter_reward_save_model`，模型实际路径为tools。无未提交T375/T376生产依赖，不依赖隔离worktree。输出独占创建；不覆盖报告。

结果永久保留`runtime_loaded_verified/live_service_verified/sale_quote_verified/sale_transaction_verified/funds_obtained=false`。即使查询成功也不声称成交、保存或收入；当前仅交付查询准备。

## 离线验证

专属测试使用合成数值与既有fake console/time，覆盖合法配置差异保留、确定排序、每字段边界、缺漏/重复/NULL/多行/错误marker/padding/count、固定只读SQL、CLI缺参/任意SQL/混合0拒绝、真实依赖摘要、stdin保护、timeout脱敏、已有shell拒绝、正常/错误退出、来源与当前离线守卫及凭据清理。没有测试执行真实查询。

已执行`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests/unit -p test_npc_sale_configuration.py`：9 tests / 0.146s，OK。真实`--help`退出0、`--print-source-digest`产生64位摘要；真实仅`--execute-fixed-query`缺配置拒绝退出1，真实`--print-source-digest --expected-retry 0`混合模式拒绝退出1，均仅输出固定preflight_failed，不读凭据/联网。早期8项通过后新增source drift门禁测试，最终为9项；不是实服查询运行次数。

无生产改动，未跑全套生产回归或真实查询。交付后停写，由root审查、提交本三个新文件并读取最终digest；主agent未执行前，不将合成行作为服务器配置。

## root实际主验

17b317e工具、loaded529347e，root在专用角色offline44/close43时执行一次固定查询，configuration_observed、console正常退出，前/中/后三离线状态完全相同。NPC90位于057/(100,104)，type2/sell_type2/sell_ratio50；5904–5907price550、5908–5910price825，七者type1/maxCnt0/duration0/duration_type0/restrict2/make_synergy_type0/level0。root重新核9源前后摘要一致。证据evidence/t378-npc-sale-configuration-01.json SHAba0e38436b1e736b7d04a4aa760a158b2633b477f6a377c9cc59b15563ba15d8。

root新增shop_sale_price.profile内部7项有界provider，三项测试绑定实际证据/未知item拒绝/不可变返回通过。没有成交、没有9E，也不把DB配置当当前进程内存或未来配置保证；正式接线后仍要求真实9C与85→BE双证。
