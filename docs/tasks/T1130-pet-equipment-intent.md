# T1130 · 口袋宠物装备纯意图交付

共同基线 `0dc38f2ac011063791752f516e790dcb06b05fcb`；独占树 `t1130/lrmm-web`、分支 `codex/t1130-pet-equipment-intent`。执行 T1129 冻结合同，只新增模型、对应 unit、本 task 和独占 `var/t1130`。不改公共 codec/投影/provider、会话、UI、接线或主库。

已读 T1129 全合同、CURRENT、CONTRACTS 有效索引、FEATURES 宠物/装备队列、T1120 原研究及 source-evidence、T1124 codec、T1126 投影、T1127 REVIEW、T1128 当前配置/provider，以及实际适用空 `/Users/jun/.codex/AGENTS.md`。没有实服、网络、SQL、浏览器、服务或共享缓存操作。

## 实现与接口

`PetEquipmentIntent` 严格采用 T1129 构造参数、只读 bytes `payload`、独立 JSON `public()`、`observe()` 和 `finish()`。请求只编码 `4F pocket equipment bag`，没有 sender 或资产写入。完整公开 `expected_pet` 经 `_rows` 核对真实 `PetLifecycle`，源物品八字段完整冻结，普通 3709 单件且 duration 为正 u32；仅当前存活 variant0 口袋宠首个已开放双零装备槽。额外活动宠允许存在；不接纳退休记录作为完整初态。

profile ID 精确核当前 provider；等级取 provider 的 required level。会话仍负责完整 49 数值字段、owner/context、全入图状态、权限和共享锁的最终重核，模型不取代该责任。实际装备 duration 只等于源物品实际值，不使用配置 600 换算或重置。

成功仅为连续真实 `85(mode0,源袋删除) → 4E(同目标/槽/item/actual duration) → BC(同口袋完整14统计/synergy)`。每步分别保留本地 RX sequence；三证齐全、generation/origin 不变才 confirmed。原67记录和哈希始终保留，BC 统计不预估效果。三项证据、公有前像及终态均无可变引用外泄。

畸形或无法由当前包解释的生命周期/库存前后像先原子 raise，不推进序号或证据；旧 epoch/sequence 先隔离。真实但不连续的前像、金币变化、重复/乱序/异目标交易和源变化保守 conflict。未知包仅在完整 pet/inventory 前后不变时可继续，不引入未经证明的库存 timer 豁免。

## 明确的边界

- root 已确认：已知 `4B kind1/code1,2,255` 仅无成功证据且资产不变才 rejected；未知数字无证据为 unconfirmed，任何部分后 4B 为 conflict，均保留原 kind/code。不会从字段存在推断消费已回滚。
- root 已确认：合法完整 67/68 经实际投影重放验证后只可 unconfirmed，不能给旧意图补 ACK。66 由精确 entry parser 识别并结束旧意图；会话的 reset/context 生命周期仍负责新入图切换。
- 非目标宠 BC/BD/B6/B8/4C/3D 逐包使用 `copy.copy(before).apply` 完整重放；BC03/BD03、player growth 及其它已成功投影的无关包保持完整宠/库存连续前像。目标 pending 的普通 BC 在 4E 前为 conflict。
- 6E 没有模型 owner 参数：不变的远端前后像不供证；有变时按 packed active slot 调真实 `observe_state` 完整重放验证，但仍保守 conflict。并未扩展允许自宠状态变化；伪造的6E after 仍原子 raise。
- 8A/8B 使用已有精确 parser。不变的远端观察可继续；实际装备库存变化仅在整库存能由事件精确解释时接受为 conflict，不能充当宠装备证据。没有把远端包转为本人资产成功。
- `finish` 只接受 unconfirmed/conflict；任何已有终态不降级，confirmed 后 timer 不改历史收据。没有重新发送、退款、效果、经验收益、保存或 Windows 等价声明。

## 有限验证与原证

真实原 fixture 是 T1114 actual03 / 785 pocket0 的 120-byte ORIGIN，SHA256 `602212afb7df11bfebd9b1c1e3ff662d2a62c28bca9ed8c4a27262e5a535f10b`。所有交易和其它测试包均为明确 synthetic，运行真实 codec、PetLifecycle、PetView 和 `_rows`；没有 stub 模型。

`python3 -m unittest discover -s tests/unit -p test_pet_equipment_intent.py -v`：23 项通过，原日志 `var/t1130/unit-01.log`。

`PYTHONPATH=tests/unit python3 -m unittest -v test_pet_equipment_intent test_pet_equipment test_pet_equipment_projection test_pet_equipment_profiles test_pet_lifecycle test_pet_view test_equipment_intent`：113 项通过（23 新项、90 既有相邻项），原日志 `var/t1130/related-01.log`。未跑完整回归；首轮及相邻轮均无失败，未删除或覆盖失败记录。后续只移除测试的未使用 import，无产品逻辑变化。

测试涵盖三证与固定公有形状、输入/输出深拷贝、actual duration 1/17/u32上限、真类型/边界/完整公开前像、首空槽双零/闭槽/满槽、死宠/旧统计/退休/等级、独立拒绝/未知/取消、部分/重复/乱序/错袋/错时长/错目标、新67/68、非目标统计/被动、金币/远端装备/6E、畸形及伪造完整前后像原子性、漏观察、旧 epoch/sequence 与终态封存。

`var/t1130/SHA256SUMS` 保存代码、测试、task 和原日志指纹；交付有限提交后停止，待 root 审查与顺序集成。T1131 可以只读导入本树真实模型，不提交替身。
