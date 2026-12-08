# T793 · 固定物品强化纯协议与三证意图

必读CONTRACTS顶部T792–T795、T790研究与evidence、gateway/enchant_profiles.py、equipment_intent.py、dye_item.py、tests/unit/test_dye_item.py。基线由root分派明确。

独占gateway/equipment_enchant.py、tests/unit/test_equipment_enchant.py、本记录。目标精确实现CONTRACTS纯codec/public/state接口：C3两背包槽；仅kind0 C4严格3/4字节；875→201/5910完整前像与材料-1/目标option1level1/C4三证。纯模块不拥有网络/world/epoch/共用锁；不得改Standalone/profiles/history/UI/公共文档。新worktree默认无配置缓存，不读秘密、不联网不操作实服。

测试覆盖原成功顺序及双资产缺证/不同顺序、重复/终态、源余量与清空、拒绝无变化/有变化冲突、错槽/畸形/类型/普通限制、full68退休、快照clone无mutation。测试按风险有意义，不镜像每行。交付干净提交、测试结果/明确未实服边界和任务记录，立即停止；root审查后集成。

## 交付 · 2026-12-09

已基于 `2ab4e92754b7562395b9d8689f151ae8a0af4b12` 在独立 `codex/t793-enchant-intent` 实现，待root审查集成。文件仅本记录、`gateway/equipment_enchant.py`、`tests/unit/test_equipment_enchant.py`。

- C3严格两不同背包槽，目标在前、材料在后；C4仅kind0完整3字节拒绝或4字节成功，未知结果/类型/长度/槽域拒绝。
- 875×1..999与201/5910单件均冻结完整8字段普通前像；公开形状严格按CONTRACTS，返回深拷贝。预期材料精确减1或清槽，目标仅option/option_level变1/1。
- 对应槽实际85、目标实际85及匹配C4三证才能confirmed，顺序不限。无变化拒绝rejected；任一资产变化后拒绝、资产替换/回退、错目标或矛盾C4为conflict。冲突C4保留实际解码结果（包括其他合法背包槽，或成功后矛盾拒绝），已同步T794 UI。
- 快照中已达预期但没有对应85不能补证；full68立即unconfirmed且不新增旧证据。重复幂等、终态锁定，非法调用原子失败，输入和公开快照互不别名。调用方仍必须提供实际85/C4、写后接收窗口及唯一pending归属。

验证：`python3 -B -m unittest discover -s tests/unit -p test_equipment_enchant.py -v`，20 tests，全部通过（0.012s，零skip）。覆盖原材料85→C4→目标85及全部排列、两目标、count1/2/999、缺证、重复/终态、拒绝/冲突、类型及普通限制、full68退休和独立clone。只使用合成协议/状态数据，无配置/缓存读取，无联网、实服、SQL、进程或资产操作。

边界：未接Standalone/共享锁与历史/UI；部署875配置/当次9C、实际正常/拒绝/中断、重登及保存未由本任务验证。随机材料/其它配方/宠物kind/穿戴能力均不扩展；不将离线状态机通过当作E12完整验收。证据为本提交中的可重跑单元测试与上述记录，无仅保留在var的独有产物。
