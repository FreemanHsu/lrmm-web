# T793 · 固定物品强化纯协议与三证意图

必读CONTRACTS顶部T792–T795、T790研究与evidence、gateway/enchant_profiles.py、equipment_intent.py、dye_item.py、tests/unit/test_dye_item.py。基线由root分派明确。

独占gateway/equipment_enchant.py、tests/unit/test_equipment_enchant.py、本记录。目标精确实现CONTRACTS纯codec/public/state接口：C3两背包槽；仅kind0 C4严格3/4字节；875→201/5910完整前像与材料-1/目标option1level1/C4三证。纯模块不拥有网络/world/epoch/共用锁；不得改Standalone/profiles/history/UI/公共文档。新worktree默认无配置缓存，不读秘密、不联网不操作实服。

测试覆盖原成功顺序及双资产缺证/不同顺序、重复/终态、源余量与清空、拒绝无变化/有变化冲突、错槽/畸形/类型/普通限制、full68退休、快照clone无mutation。测试按风险有意义，不镜像每行。交付干净提交、测试结果/明确未实服边界和任务记录，立即停止；root审查后集成。
