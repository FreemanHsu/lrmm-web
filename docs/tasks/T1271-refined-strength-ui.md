# T1271 · 普通878正常强化组件

共同基线 `4b186d02`，分支 `codex/t1271-refined-strength-ui`。遵循T1271接口合同、T1266固定profile、T1264原机制独审及T1269实际配置报告。T1269只证明当前固定配置核同，不证明当前货架、施用、恢复、收益或保存。本任务只有正常组件和纯JS测试，不触后端、host/HTML/CSS/API、driver、共享锁或缓存。

既有 `EquipmentEnchantUI` 仅追加 `refined-strength-stone-878-v1`：材料878、普通目标201/5910、数量1、option8、option_level1、random=false。精确第六能力顺序875/311/319/876/877/878，旧legacy单875及2/3/4/5精确前缀保持；未知、重复、缺字段、乱序、类型污染或target列表不同不开放878。材料完整八字段count1..999、五aux零，目标仍普通单件且五aux零；旧附加201不能作目标，材料切换不得沿用旧预览。

原receipt函数已经从严格可信profile计算random/option/level，本次不改其状态算法，878自然要求完整8/1后像和材料/结果/目标三观察。固定结果2/3/4不能显示confirmed；有真实矛盾的conflict可保留实际字段并保持锁。原确认函数、共享gate、完整source快照、epoch/stream/owner与事件代次、迟HTTP/SSE终态、未知刷新/历史隔离均未修改；不新增面板、入口或乐观资产变更。正常预览显示附加属性8/等级1，固定规则仍以服务器实际确认为准，不写力量收益。

`node tests/js/test_equipment_enchant_ui.js`：52组通过，旧45组逐字保留（只在已有合成catalog增加878名称），新增7组。覆盖六能力/旧前缀/legacy、两普通目标、末件/999件、取消零POST、完整八字段/共享状态/能力撤销、完整请求及逐段观察、错option/level/固定2/3/4/跨材料、clean拒绝、不完整与unknown/conflict、同连接刷新不补ACK、新owner/旧stream/旧epoch/迟HTTP及历史不补记。所有新增fixture明确为离线合同形状，不是生产模型或服务器输出。

先加测试未改组件时，旧45组通过，新第六profile不存在而失败，保留 `var/t1271/tests-before-01.log`；有限实现后首次52组通过于 `tests-after-01.log`。`git diff --check`通过。旧可选 `ENCHANT_MODEL_FIXTURE` 真实模型public跨核入口保持原样；本轮未读取活跃后端树或伪造真实模型证据，root顺序集成T1270后负责模型跨层及正常页面验证。未执行HTTP、浏览器、SQL、凭据、实服或服务操作。原源和交付指纹见 `var/t1271/sha256.json`，单提交后停止待root。
