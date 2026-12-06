# T037 装备协议纯编解码

2026-12-06；分派与读取 HEAD 基线 `76104b7`。状态：有限实现和离线单测完成，**仅待主 agent 验收**。

## 范围与约束

仅写 `gateway/equipment.py`、`tests/unit/test_equipment.py` 和本记录。不改 standalone、UI 或公共文档，不提交；不联网、不登录、不操作角色、控制台或进程，不生成缓存。已读 CURRENT、CONTRACTS、T035 研究与交付记录、entry.py、gameplay.py。

按 T035 的 1707 双端静态证据，实现 `88 pocket:u8 equipment:u8`、`89 equipment:u8`、18 字节 `8A actor:u16 slot:u8 record12 appearance:u16` 和 7 字节 `8B actor:u16 appearance:u16 slot:u8 reason:u8`。actor 保留裸 u16；复用现有 12 字节物品解析。结构槽 0..14 与普通候选 1..10、特殊槽 11..14 分开，不据此开放操作；reason=2 是时效到期移除，不能认作普通脱下确认。

## 验证计划

无网络离线单测：请求精确字节、类型/范围拒绝，响应精确长度/操作码/槽界、actor 高位保留、物品记录全部字段、reason 原值；历史 68 装备记录与构造 8A/8B 对照。真实 fixture 无 8A/8B 样本，不把构造帧标为实服证据。验证命令使用 `PYTHONDONTWRITEBYTECODE=1`，不创建缓存。

## 结果与边界

新增纯模块 `gateway/equipment.py`：

- `equip_request(pocket_slot, equipment_slot) -> bytes`：精确 3 字节；pocket 必须为 int 0..79，equipment 必须为 int 0..14，拒绝 bool/float/string 等隐式转换。
- `unequip_request(equipment_slot) -> bytes`：精确 2 字节，不接受目标背包槽。
- `equipment_event(body) -> dict`：仅 bytes/bytearray、8A 精确 18 字节或 8B 精确 7 字节，严格操作码/槽界。返回 `opcode, actor, slot, item, appearance, reason`；8A 的 item 复用 `gameplay.item_record` 并包含 slot，reason 为 None；8B 的 item 为 None，reason 为原始 u8。actor 不拆 kind、不截高位；不自动归因自己，不更新任何状态。

普通业务拒绝可能静默，没有本任务可解析的拒绝 ACK。reason0 只是已观察移除的原值，不是双状态确认；reason2 可时效到期且不回背包，未知 reason 原样保留。0..14 是结构边界，不是可执行权限；slot0 未命名，11..14 不混入普通候选1..10。

### 装备编解码单测

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests/unit -p test_equipment.py -v
```

exit0，**16 tests / OK**。覆盖请求精确字节及全部槽、请求非法类型和范围、8A/8B 字段顺序、每个截断位置/额外尾部、错误 opcode、槽15及以上拒绝、actor0/65535及高位裸身份、appearance0/65535、reason0..255原值、bytearray无修改/无引用保留、12字节记录全部字段/全零/上界与68/85一致。fixture SHA 固定为 `94d789eb788b79cbea5ba6de00cd8f3bc27fb8b8255f5babdd0403bb85c2217f`，11条历史68装备记录均与合成8A解析相符。

### T035 归档复验

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/research_equipment_basic.py
```

exit0，archive-only PASS：固定历史68/11条记录、无8A/8B真实样本及合成布局/边界通过。此命令没有重新认证原EXE/ELF、反汇编、SCT或服务端表；本轮源码依据是已归档的 T035 双端研究，不冒充重新完成 full-source。

### 证据与交付指纹

- [T035研究](../research/equipment-basic.md)：请求客户端 `004819bd/0048b8a9`、服务端 handler `080e0380/080e0310`；响应客户端 `0040e470/0040e820`、服务端 `080bcd72/080b313f`；时效移除 `080b35a0..080b3670`；slot0非候选 `080bcb25/35/45`。原始哈希/字节锚点见该文机器归档。
- [T035交付](T035-equipment-delivery.md)：历史 full-source 范围及未验证项。
- [历史fixture](../../tests/fixtures/gameplay-fixture.json)：仅68持有记录，不是穿脱证据。
- `gateway/equipment.py` SHA256：`94773ebfa6b1ee84fcb240fd71c7acd2f596bb0cc80a139569932ce53c31df96`。
- `tests/unit/test_equipment.py` SHA256：`6aebfe4fbc2c8968dd5ac5acbb0ed91304b070a2e3a32c3b43ae490610be085d`。

本任务不实现状态同步、意图确认器、属性/外观集成或可执行的穿脱按钮；无实服、真实8A/8B样本、Windows画面对照、真实业务拒绝/恢复或持久化验证。未重新审计同类协议、所有装备/时效规则或服务端表；没有联网、账户操作或写缓存。仅三个指定文件新增且未提交，其它工作树变化由主 agent 管理。
