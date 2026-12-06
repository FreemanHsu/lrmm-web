# T141 主人宠物状态纯模型投影

2026-12-07；针对 T139 问题 2，完成有限纯模型支持。基线为 HEAD `54ca64e` 加 root 的 T135 未提交集成；未 commit。

## 范围与契约

只修改 `gateway/pet_view.py`、`gateway/pet_lifecycle.py`，新增 `tests/unit/test_pet_state_projection.py` 和本任务单。已读 T119/T122/T125/T134 契约及原投影、生命周期测试。原有测试未修改。root 独占 adapter/standalone 的 6E 原始包验证和主人归属接线，本任务不解析 entity ID、不猜主人身份、不宣称端到端完成。

`PetView.updated_state(status)` 只接受 active 投影和严格非 bool、非子类的 int u8。派生新投影，设置显式 `status`；status 1 同时将 hp 和 stats[10] 清零；其他状态保留当前 HP，不臆造恢复值。origin、budget、其他 stats、位置、装备、stats_current 保持；revision 加一、provenance 为 `state`。不制造或重解析 67。

`PetLifecycle.observe_state(active_slot,status,epoch,sequence)` 的 epoch/sequence 严格类型、过期丢弃与 apply 一致；过期事件在检查槽与状态前零变更。fresh active_slot 必须为严格 int 0..2，状态只归入现 records 中的 active，同 generation 新投影，容器 revision/sequence 推进，next_generation 不变。未知、仅口袋或 retired 源拒绝；6E 不具备私有 BC/BD 的 retired 保值归因。所有错误原子零变更，不消耗 sequence。

BC/BD 保留显式 status，仍使用其收到的绝对 HP 值，不从 status 推测或屏蔽数值。跨域转换保留状态字段和来源证据，按原契约分配新容器 generation；完整新 67 建立新投影、清除前一投影的派生 status。状态事件和转换后的值均不是新 67 原始证据。

## 离线验证

命令：

```sh
PYTHONPATH=tests/unit:gateway python3 -m unittest test_pet_state_projection test_pet_view test_pet_lifecycle -q
```

54 项通过，其中新增状态测试 13 项。断言包括完整 u8 值域与严格类型、active 限制、所有字段保持、origin 不变、源对象/输入缓冲/public snapshot 不可变、状态不提升 stats_current、相同状态再次应用仍推进 revision、错 epoch/旧 sequence 零变更、错误不消费序号、未知/口袋/retired 拒绝、另一宠 BC/BD 与口袋更新不清死亡状态、本宠 BC/BD 保留状态、status 0 不制造恢复 HP、跨域转换保值及 active/pocket 新 67 清除派生状态。

所有用例使用合成离线包与真实纯模块，没有网络、实服、SQL、凭据、原 exe、游戏进程或资产操作。该结果仅为纯模型回归验证；6E 原始身份归属和公共消息链路由 root 集成验证。
