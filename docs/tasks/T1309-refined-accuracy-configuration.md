# T1309 · 固定880配置工具

共同基线 debfe9134fb2a730b2efd4966e39add735a3f259，分支 codex/t1309-refined-accuracy-config。按T1308实施，仅追加显式互斥material880/--material880；固定201/880/5910完整3×54/LIMIT4、末五1,1,3,1,5，复用既有唯一查询与整数匹配工具，无新transport或SQL参数。

惰性读取T1307原880 SHA61ae180adbb1ca3a8ba3f3d6dbc0336debc237992cdd659a4d0fd9539b1f83b5，offset112411与49份numeric_fields严格真int并同fields一致、唯一effect36416=3/1/5；T1307没有numeric_count/original_targets，不制造这两个字段。两目标从独立T1182 SHA5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1取原49，核inherited_windows_source绑定。旧五模式函数/查询/输出/惰性读取保持。所有源核验先于凭据和查询。

旧测试仅两处CLI更新：test_refined_attack_configuration.py参数AST列表追加--material880；test_refined_agility_configuration.py原未知--material880反例移至--material881。root已确认该最小范围，其余879断言不变。

本任务全部测试使用假凭据/假run_fixed_query/内存报告，无网络/SQL/浏览器/服务或实服操作。验证与最终指纹收束后追加记录。

## 有限验证与冻结

命令 `PYTHONPATH=tests/unit:gateway:tools python3 -B -m unittest test_refined_accuracy_configuration test_refined_agility_configuration test_refined_strength_configuration test_refined_evasion_configuration test_refined_attack_configuration`：首轮38项通过（8新+30旧），原日志var/t1309/tests-01.log保留。本次没有失败测试运行，未制造失败记录。

新测试覆盖真实configuration与argparse、固定两表SELECT的54列/LIMIT4/唯一分号、三行完整值和行序无关、重复/遗漏/超限/每字段错值及bool/float/null拒绝、source/target两独立pin、T1307实际shape及numeric_fields/fields一致、effect唯一/错offset、五个显式bool互斥与未知881、先证据后凭据、唯一mock query、错误结果/console未关闭/源码漂移/异常只记类型。没有真实credential读取、查询、输出业务文件或当前配置验收。

旧五模式的source/query/fields/expected完整返回tuple与改前逐值核同，新证据缺失时旧五模式和import仍成功；_evasion_configuration、_strength_configuration、_agility_configuration、classify_rows原文保持。旧原文件和旧五完整输出分别保存在var/t1309/tool-before.py、old-five.json，兼容结论在compatibility.json。

新QUERY字符串SHA `8ca6fb255f91e6be423db58a90f1dfa79de2f6f12d434f2c994b77f4a7a80802`；与root只读独立var/t1313/fixed-query-proposal.json的query/fields/expected_original精确相同。纯期待记录为var/t1309/configuration.json，actual_configuration_verified=false。工具源码SHA `93f8fd5e7fc839662472eea430115371fbb5d3ab475bc13cd08491ce93802c5b`；完整来源、交付与日志指纹见var/t1309/sha256.json。

root后续审查集成后才独占当前配置SELECT；本交付不证明880当前值、普通商店可购、加载后端、实际32/1、恢复或保存。git diff --check通过，有限单提交清洁停止待验收。
