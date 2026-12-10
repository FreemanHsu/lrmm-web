# T1445 零业务接续helper有限独审

只读root草稿`var/t1444_completed_assets.py`；所有新增产物仅本目录。依赖精确T1442候选SHA `caac386352d43735413a54222d3bca89e93024765ad48716dda4b132e5d5a4cc`。未改公共代码、root草稿、原失败或实际源，无网络/SQL/现场。

真实部分仅为T1433-02 actual874原已确认分点/施放、自然BD6、45end和完整ownerBC及末态；该原report仍failed、offline875且没有resync。新fresh与后续recovery全部由既有fixture生成并明确synthetic，不当作新actual。root在本审查开始时已将owner_bc键修为owner_end_bc，当前9项可以完整运行。

## 正常链与严格拒绝

`check01.log`首轮9项通过，依赖真实原874前像构建明确合成两entry：

- 原owner终态MP6→新initial66必须精确MP6，全部14stats/free_points/budget/GP/XP/cell/技能SP保持（仅实体ID换代）；新66直接MP5、7、15均拒。
- 新66MP6之后原BD7可解释；新66MP5后BD6不能隐去入图回退。
- 恢复前已观察BD7、尚未snapshot的原尾BD8→新66MP8通过；新66MP6再BD7仍拒。
- 全六原宠/完整68与8326时效/44/旧技能/GP/budget/SP变动拒；缺66/67/68/44、未知ownerBC、petBD、额外旧尾包、重复恢复、send72/152/132及allocation HTTP拒。
- 新段180秒限制、输入不变与零经济写保持。

这些纯检查不证明未来原认证/真实发送/实际保存；具体fresh/lease、原874全部证据SHA和当前部署仍由root绑定。

## 确定缺口与最小修正

原审版本SHA `63ec8e5d861d30cd58e5f1b341741a3ed87731964fe8c7be031154dd48c9dcb2`，保留`adapter-original01.py`。

1. 恢复分支核新epoch前缀，却未核已保存的previous epoch前缀。有限反例先observe旧BD7，再添加尾BD8及新66MP8；删除已观察BD7后仍接受，因为tail计数按现输入重算、绝对值8掩盖缺包。必须在重放旧尾前先比较`selected[:len(self.prefixes[previous_epoch])]`与原保存前缀，再允许追加尾部。
2. requests仅枚举/计数，无不可回退前缀；先observe login/select后传[]被接受。建议沿原SingleSevenAssets保存self.requests、逐次要求原前缀相同。
3. resync body未核，错epoch及extra被接受。虽然实际root prewrite可另拦，应明确绑定唯一`{'epoch':self.initial['epoch']}`，不要让helper证明带着不符原entry的请求。

`gaps.py/gaps01.log/gap-results.json`为上述三例纯函数复现，不模拟ACK或任何传输。最终修正后结果另附，不覆盖原日志。

## 最终修后结论

root已按三反例修复：恢复重放前核旧epoch完整原前缀；请求历史不可回退；resync body严格等原initial epoch。修后同9项测试仍全部通过，三原缺口输入全部拒绝，见`check02.log`与`gaps02.log`。原`gaps01.log`及`gap-results-before.json`保留接受反例，没有覆盖为通过。

最终草稿SHA：`10930ce5528563a922a385585e6753242e874dac1aec3c7c2d28e09307e4fdda`。此有限范围未见其它阻断。T1442候选依赖SHA未变；root草稿最终副本与全部原件/产物指纹已保存，之后不继续扩展或执行现场。新actual、加载/租约、认证和正常退出仍待root自己的限定流程证据，不能由这些合成结果替代。
