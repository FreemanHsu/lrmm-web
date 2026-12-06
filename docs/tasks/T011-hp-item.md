# T011 · 普通HP药水使用行为契约

状态：待验收；基线688a40c；限定只读调查已交付，未提交。
必读docs/CONTRACTS.md、docs/research/inventory-operations.md、docs/research/inventory-packets-evidence.txt、gateway/gameplay.py、gateway/standalone.py、tools/build_gameplay_assets.py。
已确认：C→S0x84 + slot:u8 + target_kind:u8（3角色，0..2出战宠物，4额外id但禁止扩展）；当前真实角色普通HP补充药水3704位于槽18×988，已正常下线。不得把这个历史状态当未来实时。完整原服务端副本未核现服同一性，只用于交叉分析。原客户端EXE布局独立确认。
目标：仅确认3704角色HP药水及同一明确机制的物品表类型/数值字段、使用条件、消耗量、冷却/状态/满HP拒绝、实际回复与单槽更新消息顺序（静态只能说预期），找出网页可安全实现的最小行为。不要扩到箱子/卷轴/宠物复活/合成。明确是否能从现有u16 stats识别满HP；65535精度边界不能猜。
写入仅docs/research/hp-item-use.md、docs/tasks/T011-hp-item.md、必要tools/research_hp_item.py。精确摘录和机器码/资源哈希落盘；不改公共代码/缓存/配置/旧项目，不联网/登录/消耗药水/制造受伤/改库。交付输入输出契约、正常/拒绝/恢复/持久化验收方案。用户已允许普通游戏操作，但此agent无实服操作权；主agent单独决定材料与调度。只交付研究待验收，不提交或切分支。

交付：docs/research/hp-item-use.md、tools/research_hp_item.py。3704实际效果来自s_ItemEffectiveData(1,10,65535)，不是旧s_item.ech_x0=32767；角色HP饱和并夹最大值后消耗1，满HP仍消耗。原EXE延迟字段0，无该服务端路径固定5秒冷却。主agent独立核验现服二进制和3704只读配置匹配，见报告引用。u16精度/65535边界、请求/反馈、去重与未知结果恢复、持久化待验收方案均写入报告。只读验证器默认与--excerpts通过；无真实84/药水使用/拒绝/故障恢复或持久化验收。
