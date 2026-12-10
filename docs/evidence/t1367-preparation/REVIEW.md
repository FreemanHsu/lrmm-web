# T1367 · 普通807当前配置固定查询准备

**已准备唯一固定807 SELECT及纯matcher，未执行查询。** 1行×27列，LIMIT2；无任意ID/SQL参数，无账号/角色表，无新认证或transport。原值来自T1366已核T783原807行，不能把T784历史效果或本轮合成行称为当前807购买配置已匹配。请求基线962cce54，未改任何产品/公共文档/分支。

## 固定接口

- `query.sql`：928 UTF8字节的单条SELECT，文件末LF；正文SHA `eee0720346766e9c7dc422b65ac9b9bf131cd36356693f3bdb4e090cdece5c80`。
- `matcher.py`：常量`FIELDS`、`EXPECTED`、`QUERY`、`ALLOWED_QUERIES=(QUERY,)`；`expected_rows()`返回独立list副本，`classify_rows(rows)->bool`只接受精确1×27真int列表且全部值严格相等。没有import、I/O、main或任意查询参数。
- `schema.json`：逐列ordinal/name/原期望值；`expected.json`：完整单行原期望；二者均明确current_configuration_verified/provider_approved/live_catalog_verified为false（验证状态在schema）。root可按此固定接口直接组合已有外壳。

列1..22完全沿`tools/check_ordinary_purchase_configuration.py`的FIELDS顺序：idx、type、price、maxCnt、require_level/type/value、equip_type、equip_part0/1/2、block_part0/1、duration、duration_type、restrict_type、make_synergy_type/level、roll_spell_idx/level、rarity、barter_price。原期望为807/2/200，其余19个字段0。

列23=item_count、24=effect_count、25=effect_type、26=effect_sub_type、27=effect_value，精确`1,1,5,200,23017`。原效果条目的item_idx由`e.item_idx=i.idx`与固定`i.idx=807`绑定，不再增加一个重复身份输出列。

SQL只访问`S_Data.s_item`和`s_ItemEffectiveData`。固定`WHERE i.idx=807`，LEFT JOIN对应全部effect；两个独立COUNT分别统计所有idx807与item_idx807记录，不把type/subtype/value作为过滤条件。这样错效果不能被WHERE隐藏；合法效果旁额外一行也导致count>1，不能只取首匹配效果误通过。没有聚合代替完整22值，没有动态IN或调用者拼接。

所有22个item字段和3个effect字段均`COALESCE(...,-1)`；缺effect产生effect_count0/三处-1，必拒。缺item返回0行，必拒。重复item或effect通常返回2行而拒；即使实际更多被LIMIT2截断，COUNT仍为真实总数、且非1行形状已经拒绝。NULL/错字段/负值/float/bool/字符串/宽度错误均不匹配。LIMIT2只是结果行上限，不声称SQL执行代价或事务快照隔离保证。

此查询只用旧T784已实测的表/列、LEFT JOIN、COALESCE、标量COUNT及LIMIT；无CTE/窗口/JSON函数。与既有legacy MySQL语法兼容的判断为静态复用，**没有运行SQL解析器或连库测试**。

## 已有工具能复用到哪

`check_dye_configuration.py`现固定806/807/808三行17列，已能核807效果但不覆盖购买22字段；不应重新运行它来冒称完整购买准入。`check_ordinary_purchase_configuration.py`有精确22字段标准，但固定3704且接旧registry/多层工具，不能仅换ID直接执行。最小补充就是本任务纯固定query/matcher，不改两工具旧默认行为。

T1331实际固定配置外壳已证明相同单次`run_fixed_query(credentials, query, allowed_queries=(query,))`组合方式；本轮仅读其已归档源文本/实际结果，没有import其顶层PINS或运行--check/attest。T1331完整3×54匹配/正常console退出/源证据与offline稳定均为其历史实际事实，不转移为807当前事实。

## root后续最小调用建议（不是本轮执行）

1. 根独审本query/原22值/效果与本任务SHA；固定query.sql正文与matcher.QUERY完全相等、schema/expected与matcher常量完全相同。冻结T783/T1366来源、当前工具/transport与本任务产物，保留独立proposal比较。不要把当前普通目录的历史价格100写成新的商品价格期望；本查询200为原item.price，实际目录/税另核。
2. 复用当前root所有权/现场attest，确认前一T1364操作已released，fresh实际offline与last_close正确，源码/pins稳定，建立单console/retries0租约。不能继承T1331的offline840、881物品或原输出路径；当前offline由root现场核，不由此纯matcher猜测。
3. 所有本地前置通过后，root才在唯一查询前读取其授权凭据，调用原`owned_console_query.run_fixed_query`，allowlist只含本QUERY。原≤12000字节query、50秒调用上限与2MiB输出边界保持，不复制认证或引入任意SQL CLI；不自动重试。
4. 用`classify_rows(reply.get('tabular_rows'))`得到configuration_matched；必须console_logged_out is True、查询前后源/pins与当前离线状态均保持才complete。匹配失败保留实际数值报告，不改expected追数据；正常退出且其它归属/源门保持时可按原外壳释放，但complete仍false。退出不明不声称释放。
5. 即使配置匹配，也仅证明此时数据库配置；购买provider必须后续独立受审添加807，真实正常NPC66目录/quote、有限购入与染色消费仍另立范围。查询不自动启用能力、不代表服务内存已经加载，更不证明807已经取得/消费或保存。

## 验证与范围

`build.py`从仓库固定原证生成字段/查询，并核T1366原SHA、T783字段和值以及输入前后SHA。`test_matcher.py`七项首轮通过：每一27列逐项变化拒绝、精确list/int与复制隔离、缺行/重复/超限、缺/重复/矛盾效果、NULL哨兵、固定SQL和无IO模块结构、原22字段及T784历史唯一效果交叉。所有返回行测试为纯合成；没有模拟console成功来冒充当前查询。

无测试失败，无需制造原失败记录。只写var/t1367，未读任何记住登录/system.dat/凭据文件或loader实现，未访问研究目录，未启动VM/浏览器/服务、未SQL/网络/游戏。source-sha256.json列所有输入；SHA256.json列产物。完成停止。
