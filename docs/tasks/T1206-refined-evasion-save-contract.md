# T1206 · 877首次普通201所选保存固定模式

基于已根审T1201实际807两笔取得、809唯一877施用、810完整恢复及811正常退出；旧876/8593/附加201均保持，无877失败尾段。取得证据docs/evidence/t1201-acquisition-actual01，施用docs/evidence/t1201-prepared-actual01，T1205已取得独审，T1208另作施用独审。原var报告、包、root审计路径对应t1201-acquire01与t1201-prepared01。实际finalGP4164079835、旧8593槽1×93/876槽15×9/201槽19 option2/1，新201槽20 option4/1、877槽21空；**期望必须从已审实际receipt/完整final读取并验证链，不将上述摘要当替代原证。** 已完成任何业务不得重放。

采用T1203设计（docs/evidence/t1203-review）在现tools/check_enchant_result_save.py追加互斥--material877，无新增任意账号/物品/槽/SQL CLI。保持旧五种QUERY/RANDOM_QUERY/OPTION_QUERY/REFINED_QUERY/WEAR_QUERY逐字节及默认函数行为。新EVASION_QUERY固定19列、恰4行、LIMIT5（草案去末换行1209B）；唯一id1/order0/type0/BINARYarlen1707，完整201/876/877/8593行明细、socket_rows唯一、selected_rows4、877 rows/total0，不用聚合或按option过滤掩盖额外行。具体列/SQL按T1203已审原件，不新设计。

接口 `evasion_expectation(src)` 纯本地先审实际report/raw/source/deployment/config和root审计完整SHA，返回固定expected_by_socket、new_target_slot、finalGP、全部证据SHA；`evasion_matching_rows(rows,expected)` 仅接受恰4×19真int，按socket映射完整行；`evasion_main(args,src,out)` 复用既有一次固定run_fixed_query、原console登录/正常退出、先后fresh offline及证据/执行源码稳定。未完成离线审计之前不可读凭据或联网。JSON不经过JS Number，旧201 serial7717507879908483079精确来自T1188 SHA锚；新serial仅实读正值且不同旧值，明确没有网络serial前像/全库唯一证明；两stack serial0。

离线审计必须独立复用现真实模型/原包、asset_observation显式877mode及refined_entry_proof。采购恰两receipt依item201→877与唯一body/UUID/current9C绑定，四目录、85/BE、全部中间/root前写核，来源fresh无准备或部分源。prepared唯一C3原材料85/C4/目标85有序，完整源映射、正常取消/硬刷新零重发、一次完成态恢复、八宠与九timer、fullentry和正常关闭；本次仅支持正常完整成功原报告，不套旧876 tail失败例外。

重复label仅采购refined_purchase_confirmed及refined_cancelled各2，按真实顺序/对应receipt，不字典覆盖；prepared before_resync只允许恰2全JSON相等，其他重复不泛化。新的asset helper与root预算守卫及原宠物120B跨entry仅96..99边界保持。跨长离线/跨采购fresh由现冻结CROSS原证独立重算或等价完整证据复验，原805→部署806→807采购/808退出→809施用/810恢复→811退出连续性明确。旧876真实failed与已核45/BC尾段不改。

T1207独立codex工作树，仅拥有现tools/check_enchant_result_save.py、新tests/unit/test_refined_evasion_save.py、docs/tasks/T1207-refined-evasion-save.md；var/t1207独占。旧单测仅为新增互斥CLI的AST期望若必要可报root精准一处变更，不自行放宽旧断言。全部旧模式相关测试及新正常/错行/源漂移/缺包/错误body/部分成功/重复快照/未决/console异常覆盖有限必需；没有网络权限。实际var材料缺失可只读主库已归档/原var，不算产品回归，不造实际源。root核代码后顺序集成，并自己持唯一只读console租约执行恰一SELECT及fresh offline核验。
