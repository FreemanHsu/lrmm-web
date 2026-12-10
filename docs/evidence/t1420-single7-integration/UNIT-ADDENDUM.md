# 可提交单元测试补充

`test_counter_learning_seven_unit.py` 是落入 `tests/unit/test_counter_learning_seven.py` 的候选；对应新增文件patch为 `test_counter_learning_seven.patch`。候选没有var路径或动态导入：正常导入browser的counter_learning_assets以及现test_counter_learning_assets模块，仅复用fixture函数，不导出CounterAssetsTests，因此默认发现仅新增5项，不重复旧7项。

新prepare使用真实归档T1360 recovered849完整前像/同epoch原包，断言已学3/4/8且未学7，再构造明确synthetic NPC7候选。全7测试沿此背景，生产模型产生后续四证，原六宠/技能/所有资产保护不变。包含真实848→849旧3完整重放，未将合成7当实际学习。

独占check_unit_candidate.py仅为公共helper尚未集成时加载冻结候选依赖；它不属于拟提交测试。unit-check01.log首轮5项全过，并断言发现数量正好5。原12项日志/候选/指纹未改，生产源码未改。新文件指纹见unit-SHA256.json。完成停止。
