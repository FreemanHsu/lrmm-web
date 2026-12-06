# T107 · 宠物控制纯编解码

2026-12-07，分派基线9502dc4及T103研究。仅新增`gateway/pet_control.py`、`tests/unit/test_pet_control.py`和本任务单，交付后停止编辑，等待root整合。公共网关、dispatcher、world、页面及既有BC解析均未修改。

## API与精确协议

正文不含外层长度/加密，多字节均小端。请求参数必须是原生`int`，拒绝bool、float及其它隐式转换；范围/类型错误抛`ValueError`。

|函数|参数与输出|
|---|---|
|`summon_request(pocket_slot, active_slot)`|pocket0..19，active0..2；返回3字节`8D pocket active`|
|`recall_request(active_slot)`|active0..2；返回2字节`8C active`；不接受目标口袋参数|
|`pocket_move_request(source_slot, target_slot)`|两槽均0..19且不同；返回4字节`83 01 source target`；无count参数或字段|

编码不检查源存在、目标占用、宠物状态、等级、时效、口袋容量或会话权限，不授权发送。83宠物分支是整只移动/交换，不是普通物品拆分/合并。

`parse_pet_control(body)`仅接受`bytes`/`bytearray`，与现有`equipment_event`一致；拒绝memoryview、字符串、序列等。未知opcode、不精确长度、越界槽均抛`ValueError`。返回新的dict；每次输出独立，不持有输入缓冲区；嵌套数值序列为不可变tuple。

|正文与精确字节数|`kind`|除`opcode`、`kind`外的返回字段|
|---|---|---|
|`53 active:u8`，2|`active_removed`|`active_slot`|
|`8E active:u8 pocket:u8 duration[3]:u32`，15|`recall_conversion`|`active_slot`、`pocket_slot`、`equipment_durations`（3个u32 tuple）|
|`8F pocket:u8 active:u8 duration[3]:u32`，15|`summon_conversion`|同上；注意线上的槽顺序与8E相反|
|`90 pocket:u8`，2|`summon_level_rejected`|`pocket_slot`|
|`91 pocket:u8`，2|`pocket_removed`|`pocket_slot`|
|`BC active:u8 stats[14]:u16 synergy:u8`，31|`active_stats`|`active_slot`、`stats`（14个未命名u16 tuple）、`synergy`（完整u8）|

所有active限0..2、pocket限0..19。durations保留装备线序，不换算或猜测单位；stats不赋予未经本任务证明的业务标签；synergy不做bool转换。没有`success`、事务ID、身份、record或hash字段。

本实现仅支持普通三个装备槽profile。非15字节8F一律拒绝；其兼容性未知（unknown compatibility），不能把未知长度解释为宠物或功能不可用，也不能猜一个可变长度尾。BC03玩家布局及其它BC布局由既有代码负责，本模块不接受；没有改动或接入其分派。

## 来源与BC补充核对

主依据为[完整T103研究](../research/pet-summon-storage.md)的请求/响应表、原地址及root已通过的全原始源检查。T103复验器已阅读，本任务不把默认archive-only检查冒充完整原始源认证，也未重复执行全源检查。

为纳入可选BC，本任务只读显式允许的`/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm`，实际SHA-256仍为`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`，与T103固定值一致。`XBATTLE_HENCH::SendRefreshSTS@08092b90`中：`8092c09`写BC、`8092c1d..8092c2c`写active字节、`8092c31..8092c44`写0x1c字节stats、`8092c49..8092c5b`写synergy字节，确定31字节布局。该检查支持静态协议，不是实服观察。

## 验证

- `python3 -B -m unittest discover -s tests/unit -p 'test_pet_control.py' -v`：19项PASS。覆盖所有合法请求组合、相同源目标拒绝、两域全部非法u8索引、bool/float等拒绝、8E/8F反向槽序、三个duration各自及同时u32最大值、BC u16最大值及全u8 synergy、每个截断长度/尾随数据/未知opcode/其它装备槽计数、输入不修改及输出无共享可变数据。
- 对两个Python文件使用内存`compile()`：PASS，不生成pyc或缓存。
- `python3 -B -m unittest discover -s tests/unit -p 'test_equipment.py' -q`：既有16项PASS，核对采用相同输入约束的邻接纯编解码器。
- 所属文件空白检查通过；测试只使用显式合成字节，没有把构造包声称为真实捕获。

## 尚未实施

没有状态归约、状态迁移、乐观宠物复制、伪造67/`raw_hash`、意图锁或确认逻辑。`53`可由通用移除路径发出，单包不能归因召回；后续生命周期必须保留源预像贯穿**53→8E→67**，并处理partial/断线。召唤8F后尚有权威属性更新，不可由解析成功推导完整操作成功。6B/6D广播排除主人，不应等待自己的广播确认。67和这些控制包不带永久serial；槽、resource、名字、actor及raw_hash均不能冒充永久身份。

没有网关/API/网络/游戏/控制台/SQL/config/账号MYD读取或操作，没有触碰原八宠，没有读interface/system.dat，没有改缓存或提交。未运行应用全套回归或任何live脚本；本任务只交付独立纯模块，后续整合与完整回归由root负责。
