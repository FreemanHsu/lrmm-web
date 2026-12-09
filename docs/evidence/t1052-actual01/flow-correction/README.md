# T1052 宠装备计时器审核修正（仅离线）

原 actual01 的 `status=failed` 和 `Non-vital opaque pet bytes changed` 原样保留；没有重新执行用药、登录、恢复或其它网络动作。此次失败是 flow 未分类已存在的窄计时语义，不是新物品消费失败。修正、测试、重放结果仅写本目录，未修改主库。

依据：`tests/browser/owner_weaken_assets.py:161` 的逐栏审核、`test_owner_weaken_live.py:269` 的 root 分类审批、`test_pet_target_live.py:737` 的 T930 同规则。`test_self_effect_family_live.py:236` 的通用旧规则明确让宠装备duration保持精确，不可据此泛化任意宠timer。

最小变更只在 `quickbar_member_item_flow.asset_observation` 添加 `pet_equipment_timers` 记录及既有窄例外。只有 `0:0 / storage0 / slot0 / resource543 / equipment_slots3 / [3709,3709,3709]`，且跨entry fresh67（或已经跨entry后同一原67的稳定后续采样）允许分类。三栏分别要求严格int、正值、初始≥前次≥当前，累计减少≤总单调毫秒区间/1000+5、单步减少≤相邻区间/1000+5。初始、前次、当前三个完整120B的SHA、origin别名、装备ID以及对应duration均须核同。只在满足这些条件后，才允许实际已变栏位的 `[104:108] / [110:114] / [116:120]` 四字节变化；其它原字节仍按既有完整原记录比较，原HPMP与96..99例外不扩大。

`fix.patch` 只修改这一个既有flow。修后模块已放本目录供root复制或审核patch；没有改变登录、F1、收据、刷新、恢复次数、生命周期或sender。完整20项离线测试包含原12项与8个新测试方法；新项测试真实报告重放、每栏零值/bool/增加/过量减少/相邻时间界、错误资源/装备、三阶段原67不匹配、同entry新timer拒绝、所有未许可原字节逐一篡改拒绝、非目标资产变化与活力回退继续显式记录。真实报告依赖的8项仅用于本次离线证据审核，不是可脱离本证据运行的普通单测。

运行（均无网络）：

```
PYTHONDONTWRITEBYTECODE=1 python3 /private/tmp/t1052-quick-item-fix/test_quickbar_member_item_flow.py
PYTHONDONTWRITEBYTECODE=1 python3 /private/tmp/t1052-quick-item-fix/replay.py
```

`replay-report.json`/`replay.log`：原异常可由未修主库module再次离线复现；修后对fresh→before-use→confirmed→hard-reload→before-resync→recovered→root_failed_current逐段核对，所有保护非活力资产一致，三栏3709各35056→35051。原唯一3704 slot18 983→982与ownerHP39543的85/BD、fresh与恢复原66/全部67/68、HTTP唯一路径序列、硬刷新零POST/同收据、offline734正常完整关闭核同。源report/raw/module读前读后SHA不变。

这仅修正本次审核分类。原状态字段仍为failed；不得重演用药补一次passed。`vital_persistence_verified`仍恒False，所有HP/MP及跨entry下降照常记录。本次另外两活动宠MP731保持不构成全局活力保存修复，三3709计时观察也不证明精确保存时钟/屏障。TX84仍只有原完整受守卫HTTP与send计数证据，RX-only档案不含raw84。精确源与交付SHA见`manifest.json`。
