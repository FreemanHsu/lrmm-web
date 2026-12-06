# T054 · 角色自疗纯编解码器

2026-12-06；起点 `a40d11ce87f59a89d240f4c61137f8fb931a123e` 加共享工作树中 T048–T052 技能被动状态/UI 改动。
状态：**代码与离线测试完成，待主 agent 验收；未提交。**

## 交付和接口

仅新增 `gateway/skill_cast.py`、`tests/unit/test_skill_cast.py` 和本任务记录，没有修改公共文件。

- `self_heal_request(entity: int, identity: bytes) -> bytes`：固定 11B 的 `98 03 06 03 entity:u16LE identity:5B`。entity 严格内建 int、0..1023，拒绝 bool、浮点、字符串和 int 子类；identity 严格内建 bytes 且恰好 5B，拒绝 bytearray、memoryview、bytes 子类以及错误长度。identity 原样追加、不解码、不记录；所有错误文案均不插入参数值。
- `skill_alarm(packet) -> dict[str,int]`：严格 99/8B，输出 `caster_kind,target_kind,target_id,raw_result,skill`。packed 位域为 `caster_kind:3 | target_kind:3 | target_id:10`；没有施放者实体 ID 或事务 ID。
- `skill_broadcast(packet) -> dict[str,int]`：严格 9A/11B，输出 `source_kind,source_id,target_kind,target_id,raw_result,skill,level`。两个 packed 字段各为 `kind:3 | entity:13`，保留完整 0..8191 实体字段，不错误套用 99 的 10 位上界；level 保留整个 u8（0..255），不套用 4A 的目录级别规则。

两个 parser 接受 bytes/bytearray，首先复制为不可变 bytes，只返回整数，无可变输入引用。全部验证失败统一 ValueError，不返回部分结果。result 始终为原始 u8 `raw_result`，包括未知码；没有 success/rejected 等派生字段，不把非 1 自动视为安全拒绝。99 和 9A 的 u16 value 都直接跳过，不导出、不产生 hex/raw 字段，不在错误文案包含该数值。99 的拒绝 value 可能未初始化，成功 value 也未被证明是恢复量或剩余 CD。

## 证据与有限范围

已读 CURRENT、CONTRACTS、`docs/research/skill-basics.md`、`tools/research_skill_basics.py`、`gateway/client.py`，并核对 T045 归档的请求 encoder、99/9A builder 与客户端 bit mask：client 0041cc33 / server 080dfefa；99 server 080ce400 / client 00404099；9A server 080ce380 / client 0040f4b9。

parser 范围沿已研究的 1707 单目标技能族：99 caster 0..3，目标 kind 0..4；9A source/target kind 0..4；skill 1..31。超出该范围明确拒绝，不根据其它玩法猜测枚举含义或静默接受。范围内所有技能 ID 保留，不按角色/宠物目录子集过滤；结构合法不代表已学习、当前可用、真实存在的目标或允许施放。该有限 parser 不宣称覆盖所有未知技能/实体扩展。

T045 研究脚本对 9A 的 entity<1024、level<=9 限制没有在本任务生产 codec 中沿用：生产实现按已确认的 13 位实体和 u8 level 结构处理，主 agent 已确认该边界。研究脚本未改动。

主 agent 后续必须只从**同一个当前 GameClient** 的私有 zone envelope 获取 5B identity（当前 uid4 + slot1）；HTTP 不能接受 identity/owner/slot 或任意目标请求参数。本模块不访问 client、不发包、无状态机、无公开 API。T053 的确认顺序由主 agent 后续单独集成，不能把 9A 广播当自己的确认前提；此任务没有验证真实顺序。

## 验证

- `python3 -B -m unittest discover -s tests/unit -p test_skill_cast.py -v`：**20 tests PASS**。虚构身份固定短矢量；entity/identity type 与长度、固定请求字段；99 各 kind/ID 边界、9A 全 13 位 ID 与独立 source/target、全 u8 level、全部 256 个 result、skill 边界；同一 packed 字 0x6fff 在 99/9A 的不同解码；所有截断/尾随/错误 opcode/type；bytearray 不变且不保留引用；成功/拒绝/未知结果 value 不进入返回，错误文案不泄漏 value。
- `python3 -B -m unittest discover -s tests/unit -p 'test_skill*.py' -v`：**41 tests PASS**，含本模块 20 项、既有只读技能 codec 15 项与既有技能 session 6 项。
- `python3 -B tools/research_skill_basics.py`：**PASS**，历史 18 技能/90 SP、归档自校验与 172 个畸形矢量。仅 archive-only，未重新认证原 PE/ELF/SCT/静态数据文件；输出的请求身份完全虚构、没有发送。
- `git diff --check` 和交付三个新增文件的空白/换行检查通过。

本任务未使用网络、HTTP、SQL、实服、登录、网关重启或资产操作；没有读取或保存实际 identity，没有发送 98，没有修改 client/standalone/web/共享文档或其它任务文件。未声称冷却、拒绝、回复顺序、HP/MP 归因、epoch 隔离、断线恢复或真实自疗通过验收。

主agent读审codec与测试边界、重跑20项测试通过。仍无生产发送入口，不称自疗已实现。
