# T119 · 单记录宠物派生视图

2026-12-07，分派基线5577962及root的T116/T119文档，待root审查。仅新增`gateway/pet_view.py`、`tests/unit/test_pet_view.py`和本任务单。依据[CONTRACTS T119](../CONTRACTS.md)、[T116字段研究](../research/pet-conversion-fields.md)、[T103容器研究](../research/pet-summon-storage.md)，使用既有`entry.pet_entry`解析完整67；四源26锚已由root复验，本任务未重复读取原始二进制或反汇编。

## 接口和证据边界

|接口|行为|
|---|---|
|`PetView.from_packet(body67)`|只接受bytes/bytearray及精确121字节67，沿用pet_entry地址校验；复制输入，保留全部120字节和其SHA-256。初始revision=0、provenance=`packet`、stats_current=true。|
|`public()`|返回独立dict：origin/view/revision/provenance/stats_current；origin含record_hex/raw_hash/原storage/原slot。view无record_hex/raw_hash，沿用已解字段，加HP、synergy、装备槽数/item/duration；数组公开为独立list。|
|`converted(storage, slot, durations)`|只允许1→0或0→1，口袋0..19、出战0..2；原equipment_slots必须精确3；durations为三项严格u32。返回新实例，继承当前view，更新位置和三duration，revision+1、provenance=`conversion`、stats_current=false。|
|`updated_stats(stats, synergy)`|只允许当前storage0；14项严格u16、完整u8 synergy。返回新实例，更新stats、hp=index10、max_hp=index12、synergy，revision+1、provenance=`stats`、stats_current=true。|

初始版本及来源字符串、公有导出使用`public()`方法，均已与root确认。它们只是本地投影来源和版本；不会分配永久身份、自动关联相同hash，亦不是服务器ACK。新收到完整67必须调用from_packet得到新实例、独立origin与初始版本，即使两包完全相同。Python对象不按记录内容定义相等关系。

synergy从record100初始化，不混同record91或budget61。equipment_slots保留record101完整原字节，包括未知计数；三个item分别读取102/108/114，duration读取104/110/116。duration=0不清item，item=0不减少装备槽数；没有猜测单位、到期状态或业务枚举。BC不更新装备、budget或record91，不本地夹HP。

内部保存冻结实例、只读映射和不可变数组；public每次复制全部可变层级。输入数值必须为原生int，bool/float/字符串均拒绝；stats和duration只接受具体list/tuple，严格检查长度和每个元素。错误抛ValueError，源对象原子不变；不接受生成器、bytes数值序列或隐式类型转换。转换和BC均不会回调pet_entry、patch原字节或计算新hash。召唤→BC→召回链继承最新BC的全部14项属性及synergy，召回视图仍保留原始67证据。

`stats_current`仅表达该视图当前属性是否来自已收完整67/BC。转换后虽保留属性但标false；BC后标true不证明所有协同刷新完成，也不证明事务完成或存档落盘。

## 离线验证

- 新增17项测试：完整公开形状；原120字节逐字节变化均影响hash；全部截断、尾随、错opcode/类型；合法跨容器地址组合；错误地址/同域移动；全部非3装备槽计数拒绝转换；三项u32与14项u16逐元素边界；完整256种synergy；来源及公开输出复制隔离；相同记录独立实例；转换不调用67解析器；真实codec输出与纯投影接口兼容。测试输入为显式合成包，不冒充实服捕获。
- `python3 -B -m unittest discover -s tests/unit -p 'test_pet*.py' -v`：53项PASS，含新增17项及既有pet_control/pet_snapshot/pet_entry_session。
- `python3 -B -m unittest discover -s tests/unit -p 'test_entry.py' -q`：7项PASS。
- 所属三文件检查无尾随空白；Python检查均使用-B，不生成字节码缓存。

## 范围与待主审

未接线容器、dispatcher、网关、UI、意图或请求发送。存在性、目标占用、epoch/generation、旧事件归属、53预像保留、超时和操作完成确认由未来独立lifecycle负责。该模块不认证传入字节的网络来源；调用方须只把实际收到的完整67作为origin，不把派生字段包装为新包。

未知装备槽数的转换保持拒绝；没有证明某次BC完成全部协同刷新。没有网络/18800/SQL/游戏/配置凭据/system.dat读取，没有修改原目录、缓存或操作原八宠，没有运行实服脚本、全应用验收或commit。当前交付仅为独立纯模块及离线测试，等待root审核整合。

root主审通过：读完整实现，17新unit自行复跑PASS；额外用两份历史fixture共12条真实67向量（不是12只独立宠物）检查原120字节/原hash/既有解码字段均保持，全部equipment_slots3，派生转换原对象及origin不变。仅离线历史记录测试，不声称当前实服召唤。证据t119-pet-view-offline.json。
