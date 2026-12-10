# T1341 保存外壳有限只读审查

结论：在本次有限差异与接口范围内，未发现新增确定阻断。结论绑定var/t1341_selected_save.py SHA f7c308654d2fcd0e41f57a3a08004cf57e649b35d70a817f6a299021117be9f0。对照原var/t1325_selected_save.py SHA41329c16c48e8492214020bfc6589ebbcb8fe516292d25a994c3e82cc0100632。未import/执行两wrapper、attest或任何SQL/网络/凭据/进程/浏览器入口，仅读取源文本/AST。

变更检查：

- 16–27行改指向T1341 pins、T1337 prepared/report/raw/root-audit/released lease和当前source。报告必须原正常完成状态且errors/failure空，审计需root_prepared_enchant_verified及一次施用/无刷新恢复重发/正常关闭；report/raw实际SHA互相绑定，lease需released/close且同report/raw。旧881业务不能靠现有880证据顶替。
- 28–34行唯一refined_before_close提供完整实际final。target来自root-audit且严格真int0..79，排除七旧槽1/15/19..23；八条预期从该final读取，final_gold不推算，T1340._expected再核七旧全八字段及新64/1。profile/material改881、全inventory检查878/879/880/881残留；无写死新槽24。
- matcher/query接口一致：19列，八行、LIMIT9；SQL全角色COUNT/SUM覆盖四残留材料，所选总行及每socket所有记录唯一；全部八字段真int和serial uint64规则由已验T1340匹配器执行。query不插值，56行唯一run_fixed_query使用fixed.QUERY及fixed.ALLOWED_QUERIES。43–44行--check在读取凭据/查询前返回，但仍会实际attest，故本次未运行--check。
- 35–42及60–69行的正常关闭/owned offline核验与旧版AST相同：完整终态身份与transport等同、offline=最后online+1、last_close完整login/manager/zone；查询finally后再次attest，来源/pins/离线状态均稳定且console_logged_out严格True才可complete。查询异常不重试；即使所选字段不匹配，console已正常退出且其它保护成立时可释放操作权，complete仍False，沿既有语义。
- 45–49行独占输出/active/released路径、root目的/单console/retries0保持；56–59行沿现owned_console_query与原T250单查询transport，没有新连接栈。只审静态调用，不代替未来正常console退出的实际证据。

有限检查：python3 -B var/t1341-review/static_check.py，8项纯AST/字符串接口检查首轮通过，static-01.log保留；无测试失败，不制作失败记录。检查从未执行wrapper的函数或代码片段，也未生成未来actual/pins/expected。

尚未验的执行前件：未来T1337实际report/raw/root-audit/released lease、T1341 expected/pins尚待root形成，本次没有读取或证明其内容。root冻结pins时仍须纳入matcher/query、真实report/raw/审计/释放/expected及必要当前源，然后按既有单权流程先check后唯一SELECT。这里仅认可源级最小适配；不表示实际已取得/施用/保存或允许跳过fresh所有权/来源检查，不证明收益/全保存/活动宠回退。

只新增var/t1341-review，未改任何外壳、匹配器、公共源码或原件，无提交。sha256.json列已读源及本报告/检查指纹；完成停止。
