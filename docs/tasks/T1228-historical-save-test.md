# T1228 · 877 历史所选保存测试隔离

仅修正 `tests/unit/test_refined_evasion_save.py`，新增该测试专用 `_historical_evasion_save.py`。生产 `tools/check_enchant_result_save.py`、五条旧SQL、新877固定SQL、所有原报告/包/查询证据均未修改。T1215 已完成的唯一 SELECT 不再执行；当前源码漂移的生产拒绝继续有效。

原 setUpClass 把877实际执行的 gateway/browser SHA 与当前工作树直接比较。T1217新增1018使 standalone/inventory_history合法变化，旧八项因此在setUpClass报错、执行零项。主库原失败原样保存 `var/t1228/original-main-failure.log`；它说明历史测试前件过窄，不是877实际结果/保存失效，也不是生产源码门需要放宽。

新测试类只创建一次独立临时根，每个测试方法使用同一Python解释器的 `-I -B` 子进程运行真实原方法，保留逐项unittest名字/结果。历史 proof 模块不进入默认suite父进程的sys.modules，不替换其它旧测试已加载的当前模块。TemporaryDirectory在class正常/异常收尾均删除；子进程有60秒界和socket.connect/bind、subprocess/os.system运行拒绝的audit hook。父进程仅读取固定git历史工具树并运行本地Python测试，子进程不执行归档var/root脚本。

临时根按当前保存工具固定22条 evidence pins 验SHA，读取两个实际源码tar，对全部582/585成员核完整集合、regular路径/字节界及逐文件SHA，再只铺gateway/browser `.py` 原字节。当前保存工具按当前文件复制，仍是被测试对象；没有mock `_evasion_file`、`_evasion_archive`、源码gate或真实正例的 `evasion_expectation`。877原9C、85/BE、C4、完整entry、八宠/九timer、全部资产/CROSS与正常关闭仍由原生产本地审计完整重放。

CROSS旧纯比较器经原browser模块间接导入tools。582/585游戏执行tar不含tools；T1215 source map记录其中10个工具依赖，但未登记spec_from_file_location载入且未加入sys.modules的growth/equipment辅助模块。按root明确授权，只读T1215固定source_commit `59ff1ed4d9de9cfb2d93c8cd4e26676144e6d2c7` 的tools历史树，限制总32MiB、至多512个regular `.py`、单文件4MiB及规范相对路径；已列10项再次与T1215 SHA核同。额外导入闭包来自该固定git历史，**不倒填为T1215当时实测source map**。随后当前保存tool覆盖同名历史文件。还从已验归档代码AST读取DURATION_PINS，只补纯库存比较需要的`t489-timed-profile-source.json`并核原SHA；cipher-table按实际部署SHA核同。

原八项全部保留，包括完整真实审计、固定SQL/19列四行、精确serial、原包缺失/错误及中间资产拒绝、snapshot/请求/预算、外部边界与CLI。原漂移测试改为真实改动临时证据/输入文件后调用生产门，不再mock读取器或用evasion_expectation异常stub替代拒绝证明。新第九项把当前真实standalone/inventory_history字节分别复制到临时根，真实 `evasion_main` 在当前源码SHA门拒绝，assert凭据加载、fresh HTTP和query均未被调用，结果文件未生成，finally恢复临时前像。仅原有console/CLI边界单元测试继续用显式mock，不宣称实际查询。

有限验证：`smoke-04.log`完整真实归档重放单项通过；`related-05.log`在同一父进程运行9新/保留项+16旧876+13旧5910+7旧319，共45项，37.951秒，exit0，无skip。源码隔离与正常默认suite缓存可共存。未运行整套回归，root后续统一执行。

原修正失败全部保留：tests-01缺第一层tools导入；tests-02揭示source map未列的动态spec依赖；tests-03缺计时比较器自身pin的静态配置。逐步补齐真实依赖后通过，未删除断言/skip测试/放宽资产或生产守卫。`historical-root-manifest.json`分别列原582/585成员核验、归档proof SHA、T1215已列10项、固定git tools闭包、当前tool及timer SHA；原归档与当前生产工具SHA另存。临时目录删除已核。

无网络/HTTP、账号/凭据、SQL、浏览器、游戏/服务或共享缓存操作；不重放已验877。该修正仅恢复历史离线测试可复现性，不证明新1018实际结果，也不关闭全局活动宠生命保存欠项。单提交后停止待root审查。
