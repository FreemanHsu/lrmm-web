# T1289 · 878五行所选保存准备

仅准备，**不表示保存通过，也未授权本模块发起查询**。原prepared01仍failed；root已确认单次878三证8/1，硬刷新工具失败，正常offline825；原root审计为`root_prepared_enchant_partial_verified`，恢复未完成。本目录候选必须经后续零消费fresh/恢复及root核验后，才能由root原private transport执行一次固定SELECT。严禁重施878来补证。

## 纯接口与固定范围

`selected_save_matcher.py`无import、顶层调用或IO，导出`QUERY`、`COLUMNS`、`ALLOWED_QUERIES=(QUERY,)`、`matching_rows(rows,expected)->bool`与`serial_observations(rows,expected)`。只复用现EVASION_QUERY，将877改878、LIMIT5改LIMIT6，其余SQL逐字一致；没有任意账号、ID或SQL参数，也没有新CLI/transport。`query.sql`为该唯一查询，19列定义和语义见`query-design.json`。

范围固定owner1/order0/type0/BINARY arlen1707。目标恰五个pocket记录：8593槽1×93、876槽15×9、201槽19的2/1、槽20的4/1、槽21的8/1。每条保留完整八字段；其余aux均实际0。GP候选4159077335。878材料槽22已清，所有socket的878行数与count总和均须0；即使出现count0的残行也拒绝。

SELECT的selected_rows在**全部socket**计所选四类item，必须5，外层LIMIT6捕获第六行并拒绝。每个返回地址的socket_rows计该地址**全部item**，必须1，防止未选中物品占同槽而被item过滤藏住。hero_count固定id/order的总行数须1，主行另核type/name。五返回行按唯一实际地址匹配，不依赖SQL排序；缺行/多行/重复/其它容器/隐藏878/其它物品同槽/任何完整字段或GP不同均失败。查询不读仓库余额或其它账户，不写DB。

expected精确两键：`final_gold`（真u32）和`expected_by_socket`（五个固定地址→完整八字段）。字段严格真整数，bool/float/string/NULL皆拒；候选物品/槽/count/aux固定为本次已观察值，不能用同步修改expected和SQL数据来扩大选择范围。GP由后续root独立审核并封存expected，matcher本身不认证其来源。

serial严格真uint64，范围0..18446744073709551615，输出精确十进制字符串和`newly_observed_no_wire_preimage`。五条都只记录本次SQL新观测，不推定旧serial、不从wire补串号、不声称全局唯一或连续；这与旧EVASION保存链的旧serial精确锚点不同，是本次授权边界。

## 实际候选来源与有限验证

`prepare_candidate.py`仅固定本地文件读取/AST常量提取与纯生产模型重放，未导入旧保存工具main、attest或传输。实际report SHA与root-audit内固定值相等，原packets SHA同；gateway四个模型/解析依赖SHA逐项等于执行报告的source_sha256。

从唯一receipt前像重放实际同epoch824有序三包：`851600`→`c4010015`→`851501c90001000801000000000000`。每包在原NDJSON唯一定位、时界在当次before/after内，真实EquipmentEnchant public与报告/root proof完全相等，完整pocket后像一致；`root_failed_current`完整inventory与confirmed后像一致。末态无878，提取五条所选记录及GP至`expected-candidate-from-actual824.json`，不填serial。原包行号、请求ID、全部输入SHA与未恢复标记保留在`candidate-evidence.json`。这只是所选候选与实际三证复核，不替代605执行源/全部资产独审或新入图恢复证明。

`python3 -B var/t1289/test_matcher.py`：6组首轮通过，日志`tests-01.log`。使用明确synthetic SQL行，覆盖顺序独立/输入不变、每个非serial列篡改、五行/六行/重复/跨socket、878残行/总数、每列严格类型、expected不能扩大固定源、serial边界和无副作用模块AST。`prepare-01.log`记录实际三证纯重放首轮通过；本次没有失败需改写，也没有SQL结果。

root后续须先核新的零消费加载/恢复结果、完整所选记录和GP，再pin此模块/QUERY/expected/实际与源证据。若任何候选不等，停止并解释，不能动态放宽或以聚合代替完整映射。只在独占现场满足后复用既有唯一固定SELECT；实际匹配、console正常退出、现场前后及源/证据稳定全闭合才另记保存完成。原failed始终保留。

仅写本目录，无产品/工具/测试公共文件修改；无SQL、网络、凭据、浏览器、服务或实服操作。指纹见`sha256.json`。准备完成停止，后续pin/恢复/执行由root负责。
