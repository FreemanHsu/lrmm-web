# T1420 · 单3/7完整学习资产守卫候选

仅在本目录交付候选、可审patch及离线检查；未改公共源码/测试/文档，没有提交或现场操作。基线 `d7afe983dae4c9f1fbd204ce8a56c7fce32791aa`。适用目录未发现AGENTS.md。参考T1403、当前CONTRACTS的T1356验收条目、T700/T703原证与可信学习provider，不重新查询配置。

## 最小接口

```python
CounterLearningAssets(state, rows, *, skill=3)
learning_proof(before, after, body, rows, *, skill=3)
entry(state, rows, learned=False, moves=(), *, skill=3)
```

参数仅真整数3或7，拒绝bool/float/其它编号/列表/组合。构造时选定skill，observe及存储receipt重放均传同一值；默认3和旧NEW_SKILL常量保留。7固定4000GP/0SP、新记录level0/allocated_sp0。公开返回结构、默认观测接口不变，没有增加面板、provider、HTTP、认证、返城或自动执行入口。

根及driver必须在正常菜单中绑定7路径1→53→72→88→121；helper沿现API候选/resource267/revision/完整expected、生产SkillLearningIntent及46→BE→49→A7证明，不以界面文字判断成功。零SP仍必须实际46及原双捕获；新4A不能补未完成ACK。只有先赋完整learning_proof再observe后，才允许4000GP和新增唯一技能变化。

## 严格保护与测试

`check01.log` 首轮12项全过，无失败日志可造：7项原测试不变，5项定向新测试。真实归档T1360 actual848学习3→849恢复使用原report/raw，核raw SHA，完整receipt与原存储值相等并重放fresh/学习前/学习后/硬刷新/恢复；不是重做实际学习。

7通过明确synthetic原包和现真实SkillLearningIntent生成完整收据，覆盖完整结果、重复只读快照、恢复、输入不变，以及bool/float/其它编号/组合、默认3错接7、已有7、错49技能/level/SP、缺四证、费用变化、地图111、完整宠/owner budget/GP/44/物品时长变化、额外85停止。合成7不是实际学习/当前服务器配置或保存结果。fixture接口为prepare(skill=7)、learned(before,rows,skill=7)、recovered(after,rows)，供T1421纯组合。

AST核对确认clock/prefix/raw_equal/logical_rows/natural/current完整不变，entry/proof/class仅限定参数贯穿。057/noactive六口袋、owner66/BD/75/68、原完整67/装备、经济/技能/任务/44、原46双捕获、同entry全raw、恢复仅既有96..99规则、600秒/12move门均沿原逻辑。返城必须先由root独立完成并提供057新完整前像；学习helper不消费返城85，不能将其当学习证据。整个guard组合才构成资产证明，不能只取proof内部的四业务包过滤结果代替完整entry核验。

## 交付与边界

- `counter_learning_assets.py` 候选 SHA `027092d0c4229599c5d59af9099c7e9402b130ea8ebb1f3e3170b335b122d4a2`。
- `counter_learning_assets.patch` SHA `2a5cf2d5bdc43b7661023fdbb009bcb9f1cb38ef814ccf2b8941ebfac281fa31`。
- `test_counter_learning_seven.py` SHA `0a10f39bc4822b1db61ff4e4f8b9a6768908b7c8333dc48f8a564dc3438e04b7`。

未扩大原地图/技能族/计时例外/自然生命范围，不修复活动宠跨entry生命保存债务。不证明7可施放、属性收益或保存；root负责公共集成、正常页面、唯一权限、实际原包和所选保存。候选与fixture冻结后停止，交付只待根审。
