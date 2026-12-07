# T496 普通堆叠会话接线（root）

基于T490的已核纯模型，StorageItemSession新增内部`_storage_stack_limit(item_id)`，默认None保留全部原单件/无同ID目的行为。可信host返回正整数时，初次预检及实际Connection写锁屏障各构建StackTransfer，冻结所用limit；写前重新读取profile，类型或值变化均不发送。HTTP字段不新增，客户端不能指定stack_limit。完整前像、共享锁、真实85/F8双域、拒绝/单证/恢复/历史规则不变，目标槽仍服务器选择。

当前Standalone仍仅5904单件，未覆盖hook，没有新增实服入口。后续只在T494实际8115资格核验后由root启用，并与T495正常数量UI统一验收。capability约定原item_ids保留，可选stack_limits映射`{"8115":999}`，由服务端可信profile生成；前端不通过物品名/数量推断资格。

新增3项会话专项：两方向/两顺序真实GameClient守卫与production codec、源精确减2/目的已有堆加2，完整双证与单次发送/同ID缓存；写锁中profile值/类型变更零经济发送；HTTP注入stack_limit拒绝。原15项会话回归一并通过。无实服、资格配置、持久化或正常堆叠操作成功声明。

Root后续集成：T494当前三SELECT得到8115/type4/maxCnt999/duration0/type0/restrict262/synergy0，正常logout且32源/Git吻合（evidence/t494-root-verification.json）。T495数量UI已集成6045fcf，JS专项及面板测试通过。Standalone现开放5904单件及普通8115≤999可信profile；内部发送锁复核不变。新增实际Standalone完整dispatch专项验证2件拆量存入、1件合并取回、双域到达才confirmed、非法时效/超限/未知ID零发送、重复id不重发。12项集成专项通过；实服数量存取仍待，不能把配置或离线包当实测。

默认回归首轮（var/t496-default-regression.log）：4094 Python、14失败均为历史扩容driver对完整cap等于5904-only的假设，不是购买/转移模型结果失败；脚本因此未进入Node阶段。root修正tools/check_storage_expansion_live.py仅校验扩容实际依赖open=true/map111，物品资格与扩容无关；实际库存内容/报价/扣款/请求allowlist仍独立严格。新增新cap兼容及错误open/map拒绝专项，63扩容driver测试通过。旧失败日志保留，不重跑任何经济操作；实际T48902源19ef683证据仍对应原版本。
