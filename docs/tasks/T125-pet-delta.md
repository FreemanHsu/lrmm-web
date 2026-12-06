# T125 · 主人宠物单属性增量（纯模块）

2026-12-07，基线 `78c1e40`，实现完成待root审核，无commit。已读T119/T122合同、T116/T122任务及转换字段研究；接口在编辑前告知root。

## 交付

- [研究证据](../research/pet-stats-delta.md)：1707四白名单源SHA、客户端BD分派、13机器码锚与服务器构包交叉确认。主人BD严格5B：opcode、active_slot:u8、index:u8、value:u16LE；active0..2、index0..13；value为绝对值。
- `gateway/pet_control.py`：`parse_pet_control`支持BD，返回 `{opcode:189,kind:'active_stat_delta',active_slot,index,value}`。拒绝角色/其他actor、越界index、截断、尾随及7B布局。
- `gateway/pet_view.py`：新增 `updated_stat(index,value)`，active-only、严格整数，返回不可变新投影，revision+1、provenance=`stat_delta`；更新单项stats及hp/max_hp，origin与所有其它视图字段不变。stats_current保留原值，绝不凭增量把转换后的false提升为true。
- `gateway/pet_lifecycle.py`：BD路由active或retired，与BC同样保generation；8E/8F继承最新BD值。未知源、已消费预像、非法正文保持原子；epoch/sequence规则不变。无网关/UI接线、ACK或永久身份含义。

## 离线验证

新增9项单元测试，全部合成向量，经过真实codec。覆盖三个主人槽、14项索引、0/65535与LE、其它actor及7B拒绝、全部截断/尾随、严格类型、重复同值、单字段更新、origin不变、深拷贝、conversion→14个BD仍partial、BC后BD保持完整基线、active BD→53→retired BD→8E→8F保最新HP/maxHP、全量67替换、新旧epoch/sequence、失败序号重用、未知源与已消费retired拒绝、三槽隔离。

- `python3 -B tools/research_pet_conversion_fields.py --sources`：四SHA、26既有锚、BC分派及内存损坏负向检查PASS。
- 研究报告内固定复验代码：四SHA、13新BD锚、BD分派PASS。
- `python3 -B -m unittest discover -s tests/unit -p 'test_pet*.py' -q`：79 PASS（原70+新9）。
- 限定实现/测试路径 `git diff --check` 与新增文档空白检查PASS。

只修改分配的3个gateway文件、3个对应unit文件及本任务单/研究报告。未读取system.dat、配置、凭据或新原版源；未修改原目录、公共standalone、UI、main或git提交。无网络、实服、HTTP、SQL、浏览器及游戏操作。retired接BD是容器保守策略，未声称观察真实53后BD。不能从静态证据/合成测试宣称管理操作、服务器存档或完整时序通过；后续接线由root另行安排。

## root审查
逐段审查三模块差异，独立79pet tests通过；重新读取固定四白名单源，SHA、13个BD机器码锚与原客户端分派复算通过。未接网关，未实服。
