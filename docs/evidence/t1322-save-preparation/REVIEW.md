# T1322 · 普通880所选保存纯准备

基线10544fe5df71bc594925b67b946e602cbe6c02e1。仅准备固定SQL和纯matcher，未执行SQL、attest、网络、凭据、浏览器、服务或任何实服动作；没有读未来880实际结果或创建actual expected文件。主库执行源码与文档未改，无提交。旧T1304/T1306原件保持。

沿T1304已验单条SELECT19列结构，固定owner1/order0/type0/BINARY arlen1707；英雄唯一、所选全socket总行数7、各被选socket所有物品行数1。LIMIT8捕获额外行，物品集合固定201/876/878/879/880/8593。878/879/880合并全角色COUNT与SUM均0，连零count幽灵行也拒绝；这些聚合不受pocket筛选或LIMIT截断影响。未扩到无关账号、表或完整存档。

旧六记录精确固定：袋1/8593×93、袋15/876×9，袋19..22四201×1依次2/1、4/1、8/1、16/1；duration/synergy/synergy_level均0，旧两材料五aux0。已只读核这六记录逐字段等于T1306实际833所选保存expected，见predecessor-check.json；不从旧GP推算未来GP。

新增第五件201必须为count1/option32/level1/duration0/synergy0/synergy_level0，slot由root未来审计的实际完整记录提供，为真int0..79且不重叠1/15/19/20/21/22。expected_by_socket必须七键，含六固定键与一个规范`0:<slot>`新键；slot与键绑定，拒绝跨socket、别名、漏字段/多字段、重复或多目标。没有硬编码新slot23，也没有把合成slot当实际目标。新旧每件完整八字段严格匹配。

接口保留matching_rows(rows,expected)与serial_observations(rows,expected)。expected仅final_gold与expected_by_socket两键；final_gold只能是真u32，并由root实际最终审计快照提供。rows严格list七行、各19列真int，排除bool/float/string/NULL，顺序不作身份。serial只接受新观测uint64并十进制输出，不声称wire前像、历史连续性或跨物品唯一性；相同serial允许。

query.sql无尾换行，字节精确等于matcher.QUERY.encode('utf-8')，两者SHA均628d3b9646ae03c0b8a1147661155cef7a690c2f0ff07dd30eb8a0dc56f37a39。没有报告值插入SQL、模板参数、新CLI或新transport。ALLOWED_QUERIES仅含这一常量。保留T1306原零SQL换行SHA误比的历史，不重做它；本次字节一致性在纯测试中明确检查。

`python3 -B var/t1322/test_matcher.py`首轮7组通过（tests-01.log）：动态0/37/79合成槽与GP端点/样例、完整七行及乱序不变、漏多行/重复/owner/hero/socket/残留、19列/真类型、六旧记录不可重定义、新目标边界/冲突/全字段、serial完整uint64端点与越界。测试GP123456789及槽位均明确synthetic；没有生成或伪装真实SQL rows。本次没有失败，不制造失败日志。matcher导入无I/O/顶层调用，且无任何import。

root后续须先完成并审计本次唯一880实际三证32/1、全部资产/恢复/正常退出，固定新目标实际地址与最终GP，绑定report/raw/root-audit/source/released记录；fresh核自有offline/lease后，仅复用既有owned_console_query.run_fixed_query一次固定查询。正常console退出、前后source/context与release仍由root负责，本产物不取得操作权。只可报告所选七行保存，不能扩成收益/全库/长期/活动宠修复结论。

query-design.json列完整19列/接口/依赖SHA/根执行前件；sha256.json冻结本目录产物。完成停止，等待root未来真实结果。
