# T1124 · 宠物装备纯协议编解码

基线 `fff35849`，独占分支 `codex/t1124-pet-equipment-codec`。root限定新增本任务、`gateway/pet_equipment.py`、`tests/unit/test_pet_equipment.py`；原始日志及检查脚本只在独占 `var/t1124`。本交付仅待根审，未修改公共投影、接口、状态、UI或共享文件。

## 冻结接口及原证

以 [T1120原证](../evidence/t1120-pocket-equipment-source/report.md) 的13个原字节窗口为准。此轮重新读取已固定原客户端/服务端二进制并逐窗口比较全部 bytes_hex/SHA，结果一致：原客户端 `481672` 发送4F，服务端 `80dc3a0/80a73d0` 读取三个u8并发4E；`8093d10` 发3D，`8092c90` 发口袋BC。没有重新研究或扩大协议族。

- `equip_request(pocket_slot,equipment_slot,bag_slot)` → `4F`+三个u8；真int范围分别0..19、0..2、0..79，bool/float等拒绝。
- `parse_pet_equipment(body)`：4E精确9B→`{opcode,pocket_slot,equipment_slot,item,duration}`；4B精确3B→`{opcode,kind,code}`；4C精确5B→`{opcode,storage,slot,equipment_slot,reason}`；3D精确8B→`{opcode,storage,slot,equipment_slot,duration}`。storage0对应slot0..2，storage1对应slot0..19；equipment_slot0..2。所有item u16、duration u32、kind/code/reason u8原值保留，包括零和未知值，不判成功。
- `parse_pocket_pet_stats(body)`：只接受31B BC且actor10..29，返回`{opcode:0xbc,pocket_slot,stats:[14u16],synergy:u8}`。所有其它actor及主人33B布局拒绝。
- 输入仅bytes/bytearray；空、截短、尾随字节、错opcode、memoryview/list/string等拒绝。返回新dict/新stats list，不保留输入缓冲或共享可变状态。

不提供4D发送；首空槽、空槽、权限、profile、源单件要求、HTTP、代次与三证确认均不属于codec。4B不分类成成功/拒绝结果；4C/3D只是被动原事实；BC不是67，不改origin。这里不需要构造历史67作为输入，避免把无关完整记录变成虚假的装备实包。

## 有限验证

```sh
python3 -B -m unittest discover -s tests/unit -p test_pet_equipment.py -v
PYTHONPATH=tests/unit:gateway python3 -B -m unittest test_equipment test_pet_control -v
python3 -B var/t1124/source_check.py
```

新增17项全部通过；相邻主人装备/宠控制37项通过，未跑全套。独立固定hex核字段次序和大小端；覆盖4800个合法请求组合、4B全部65536种kind/code、4C所有合法地址与256种reason、全部20个口袋BC actor及其它236个actor拒绝、零/max值、各截断长度/多余字节/错码/错域/返回别名。原证13窗口逐字复核通过；这些是离线编解码证据，不是实际穿装、效果、恢复或保存证据。

首次默认沙箱写入被路径权限拒绝，未生成代码或运行测试；原文本保留 `var/t1124/write-attempt-00.log`。经已授权独占目录的文件权限审核后完成。没有产品测试失败可隐藏或改写，首次实际codec测试为通过。没有缓存生成/共享环境写入，也没有SQL、网络、浏览器、服务或实服操作。原装备时效与生命回退欠项全部保留。

|产物|SHA256|
|---|---|
|gateway/pet_equipment.py|1dd310bb119eb5989739135c1b63285375e5eb5e3f6ebe08e2d3da7ee2bc80ff|
|tests/unit/test_pet_equipment.py|e8a463794cda0bd0e87f7ac3f39693c707ce3d0c7c9a853ac1ec983426ef0a52|
|var/t1124/codec-01.log|94e1e2a0c36aadb139a90bc1aa1769c3b174a25e290d89387b9a7b956fdafcfe|
|var/t1124/adjacent-01.log|7565d262b20dc93bd6709c73c7756228e93ef3e96da94bb6c794d16c0a4356e9|
|var/t1124/source-01.json|d39d8efe4317235d3d802430c4c3f5d3ccafc1bfd2f9c078c159ee6a3cb5d645|

完整独占产物清单与提交号在 `var/t1124/delivery-manifest.json`。根审/公共适配/实服尚待，不将有限codec完成等同玩家流程完成。
