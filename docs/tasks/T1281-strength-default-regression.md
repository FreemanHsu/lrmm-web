# T1281 · 878集成基线默认回归

基线3261de40，1812源SHA前后一致。原 `sh scripts/test.sh` Python完整运行8500项，2 failure、7显式skip，exit1；384.166秒Python/386.889秒总。两失败均为旧全枚举预期未包含新878：test_option_upgrade能力数组与test_shop_purchase_profile普通购买列表。只补预期第六profile/878项，原严格顺序、深拷贝及旧业务断言保持；39相关检查通过。原失败完整保留，不能称原默认命令exit0，也不把skip算pass。

产品和其他源未改变，继续脚本从首JS命令开始的完整余段；精确核scripts/test.sh与3261de40相同，全部剩余命令原样。最终结果见对应report；不机械再跑未变Python。上述只离线，不代表新实服、随机、恢复或保存。

完整余段exit0，38.778秒，源稳定；JS可选原资源1 skip独立保留，地图/轨迹/3000画布比较通过。没有实服请求。
