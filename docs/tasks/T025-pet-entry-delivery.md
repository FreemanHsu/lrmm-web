# T025 宠物完整记录与快照屏障交付

2026-12-06；基线 `1a3c727b8b6520becd77a2d943f6bf9a4777b1ad`，macOS 27.0.1 arm64、Python 3.14.4。共享 checkout 未提交；只修改 `gateway/entry.py`，新建 `gateway/pet_snapshot.py`、`tests/unit/test_pet_snapshot.py` 和本交付单。其它并行改动不归本任务所有。

## 实现与证据

- `pet_entry` 仍要求精确121字节正文、opcode67；只接受storage0/slot0..2或storage1/slot0..19。保留已有字段，新增完整120字节 `record_hex`（240字符）及仅对 `body[1:]` 计算的SHA-256 `raw_hash`。未知区域和名字NUL后的字节原样保留；hash不是永久宠物ID，HP等更新会改变它。
- `variant=record[30]` 仅为原始数值。T020 `core-pickup.md` 的record表与地面核心映射证明它同源于内部+0x2a，不解释其业务含义，不把零值判为空。
- 纯 `PetSnapshot` 初始化 `complete=False`、空 `records`。`observe` 只接收成功 `pet_entry` 的结果，按 `storage:slot` 比较完整record_hex；初始相同重复幂等、不同重复抛ValueError。保存字符串快照，不写传入pet或world；不依赖派生hash比较。完成后忽略初始比较，允许合法同槽更新或新槽记录，保留初始比较数据。
- `finish()` 返回None、置complete=True，零宠合法。依据T021的 `SendInitData@080b4410` 内联3+20槽枚举、`080b454d → SendMyItemData`、FIFO/每连接延迟发送顺序，只有外层成功解析当前入图68后才可调用。

## 外层集成责任

主agent负责standalone：新66新实例；成功解析67后、world写入前observe；当前68成功解析后finish并设置world.pets_snapshot_complete；连接/epoch/切图/登出失效清理。任何67解析错误或初始冲突必须fail closed并丢弃实例，不能捕获错误后继续用同一实例finish。此最小类不拥有连接状态或隐藏的错误恢复机制。仍保留全局REQUIRED和active-pet就绪检查，不在68提前发送69。

## 离线验证

全部命令设置 `PYTHONDONTWRITEBYTECODE=1`，未写pycache。

| 命令 | 结果 |
|---|---|
| `python3 -m unittest discover -s tests/unit -p 'test_pet_snapshot.py' -v` | 12/12 PASS；历史6条完整记录、原字段、unknown字节、variant0/1/255、HP变化hash、23合法槽、非法storage/slot、全部截断/尾随/错opcode、零宠/稀疏/全槽、重复/冲突、完成后更新、新实例隔离。 |
| `python3 -m unittest discover -s tests/unit -p 'test_entry.py' -v` | 6/7 PASS；唯一失败 `test_actual_snow_teleport_dialog` 原选项整字典断言因并行T024新增 `text_encoding_valid=True` 不匹配，已通知主agent协调。宠物/角色/实体用例通过；本任务不修改既有测试。 |
| `python3 tools/research_core_entry.py` | archive-only PASS；30个归档机器码锚点、fixture SHA/布局/67先于68、3360组合成向量。 |
| `python3 tools/research_core_pickup.py` | archive-only PASS；11个归档机器码锚点、fixture SHA/6条宠物布局和合成向量。 |
| `git diff --check` | PASS。 |

两份研究复验仅校验归档锚点存在及fixture/合成模型，未重新验证原始二进制，不冒称独立机器码认证或网关生命周期集成测试。本轮无联网、实服、游戏/控制台操作、服务进程管理、资产/缓存变更或提交。没有新增空/满口袋真实样本、随机核心拾取、拒绝或持久化证据。

## 本任务文件指纹

| 文件 | SHA-256 |
|---|---|
| `gateway/entry.py` | `a23bbea812b0f528c6090fa79b66349795ecd2a20b25fd79dffb3a3a92d7ff49` |
| `gateway/pet_snapshot.py` | `52729815508c0db783c58859d7996a1fff9d9817c708832f356681ef04e1c6aa` |
| `tests/unit/test_pet_snapshot.py` | `1e726aad8cd0c39ab6ad3a04b37148198d8aea29eb9a4ce2c59e7c9dab37bce3` |
| 只读 `tests/fixtures/entry-packets.json` | `b6231da1921141e97d115f110cf9e413300187c1eb11e3691fdaaebd148da63a` |
