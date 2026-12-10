# T1187 · 877精炼回避石固定配置核验工具

共同基线470e6834，按T1186首个独立交付，仅配置工具和有限离线测试；没有业务能力启用、当前配置读取或实服动作。

增加显式互斥`--material877`及keyword-only布尔`material877`。默认875与显式876 SQL、返回字段/期望、来源集合保持；非bool、双true及任意SQL/材料参数拒绝。877独立lazy读取T1182 source-evidence.json，固定SHA5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1，不存在该包不影响旧mode。精确201/877/5910完整49值、唯一item行与唯一877 effect3/1/2合计3×54，字段顺序与FIELDS严格同；只固定一个SELECT，LIMIT4检测额外结果，无重试。

复用run_fixed_query、load_credentials及classify_rows；没有新连接、SQL参数、认证/角色/银行查询或DB写入。console明确退出且每个值为真int、唯一身份、全部期望和执行源SHA稳定才complete。输出仍说明当前配置不是已加载内存、真实营业、购买/施用或随机样本。

根追加授权仅将旧test_refined_attack_configuration.py的CLI AST参数集合期望追加--material877一处，旧SQL/字段/效果断言不动。main对旧测试SimpleNamespace缺material877采用getattr默认false，真实argparse互斥不变。

T1182旧限制错误已在原证中保留并更正；T1185明确当前T801生产模型/session/ShopUI可保留旧附加201并新购普通201。本任务不改购买模块；未来仅有限取得driver/资产准入需要选择新普通目标并保护旧件。

验证结果与执行源SHA见独占var/t1187；全部控制台、凭据、subprocess和输出写入均为mock，不读取setup文档。工作树初次写入遇宿主PermissionError（目录不在默认可写根），未落代码；后按已授权独立树范围升级写入，不涉及产品失败。根将另登记console操作权并实际核配置，子任务停止待审。

有限验证：`PYTHONPATH=tests/unit /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest test_refined_evasion_configuration test_refined_attack_configuration` 首轮17项（新8、旧9）全部通过，0skip，日志var/t1187/tests01.log。新测试实际走argparse，核互斥、缺877证据时旧mode可用、单次固定查询、完整字段与计数、来源漂移/退出失败/异常不complete和敏感占位符不泄露；所有外部操作mock。`git diff --check`通过。没有产品测试失败，不以17项代表实服配置或业务验收。
