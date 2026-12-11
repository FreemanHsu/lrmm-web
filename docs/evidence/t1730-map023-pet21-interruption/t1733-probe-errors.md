# 本地只读探针错误（原实际报告未修改）
- 结构探针误取 report['snapshots']，KeyError: 'snapshots'；实际是 steps[].state。随后读取真实字段。
- 结构探针把 world.pets 字典按记录列表迭代，TypeError: string indices must be integers, not 'str'；最终通过生产preparation_lifecycle取得真实记录。
- 读取旧文件名 tests/browser/test_pet_positive_self_live.py 返回 No such file or directory；使用实际test_pet_target_live入口。
- 早期索引globs/地址搜索未返回目标，未改源；后按固定ZoneServer.asm确切函数地址读取。
- check-01的experience类型断言失败（public为十进制字符串），原脚本check.failed01.py/log均保留；check-02只校正该类型期望。
上述均无游戏动作、网络、SQL、凭据读取或原件重写。工具中产生的错误仅在此保留，不称实际执行失败或伪造其原日志。
