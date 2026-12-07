# T462 仓库 F7/F8 严格编解码

2026-12-07，独立 `codex/t462-storage-codec`，基线 `9d2dbc9`。仅新增 `gateway/storage.py`、`tests/unit/test_storage_codec.py` 与本记录。交付后停止写入，等待 root 验收集成；不把此交付当实服验收。

## 接口

四个纯请求函数返回完整明文正文 bytes：`storage_list_request(npc)` 为 F7 npc 08，`storage_quote_request(npc)` 为 F7 npc 01 00，`storage_purchase_request(npc)` 为 F7 npc 01 01，`storage_item_request(npc, action, slot, count)` 为 F7 npc 04 action slot count:u16LE。所有参数必须为精确 int（排除 bool）；NPC 0..63，action 1/2/3，存入源0..79、取出/详情源0..59，数量1..65535。购买函数不替代确认和经济门禁。不提供宠物或金币请求。

`storage_event(body)` 接受 bytes/bytearray，完整解析后才返回；未知、截断、额外尾、非法域抛 ValueError，不返回部分结果。所有事件均有 `action`（F8第二字节）及 `kind`：

|kind|其余字段|
|---|---|
|list|unowned（整数0/1）、pet_capacity、pets、item_capacity、items、stored_gold|
|quote|current_state（0..5）、price（u32）|
|purchase|mode、raw_result；mode1另有pet_capacity、item_capacity（原包旧容量）|
|item_update / item_detail|mode（1/8）、slot、item（含slot及完整record12字段）|
|item_remove|mode（0/7）、slot；7不归并为0|
|item_refusal|mode、raw_result（2/3/4/5/10/11）|
|pet_update / pet_detail|mode（1/8）、slot、record_hex（独立120字节）|
|pet_remove|mode（0）、slot|
|pet_refusal|mode、raw_result（2/3/4/5/6）|
|closed|无额外字段|

购买mode为1/2/3，raw_result保留同一原值，不推断扣费或当前新容量。item完整字段为slot/item/count/option/option_level/duration/synergy/synergy_level。拒绝不翻译成唯一具体原因。F8无NPC/request_id，root负责唯一pending及代际关联。

目录items/pets均用字符串槽号键。items只含slot/item/count，绝不补齐属性或标记完整。pets含slot/resource/name/name_hex/name_text_valid/level/sex/raw52/raw53/raw54/variant；name_hex是不含NUL的原名字节。严格GB18030合法时name为文本，否则name=null、name_text_valid=false，仍保留原字节。未知语义的宠物数字不窄化为枚举。

容量/条数各0..60，槽物理域0..59，重复槽拒绝。目录扫描完整物理60槽，因此不强制slot<capacity或count<=capacity。stored_gold为完整u32。摘要和完整物品ID/count都要求1..65535，零值不能冒充普通非空物品。宠物120B仅检查外层长度和槽，不要求内嵌槽等于外层，不送入pet_entry或生命周期模型。

## 有界原证据复核

复用T459/T460形状。本轮只读原服务端及既有ASM，SHA与T460一致：ZoneServer `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`，ASM `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`；路径 `/private/tmp/lrmm-growth.eTFN7n/ZoneServer[.asm]`。本交付不依赖tmp产物运行测试，也未新增var证据。

- `Store_List@080a3120`：080a31ba将ESI指向H+8，080a320a将H+0x10交给080a3218的AddString；080a3234读取H+0x29的sex。与原120B record名字25B一致，故保守要求25B范围内有NUL（最多24名字节）。此调用本身没有独立长度参数，不能声称已证明全链路输入总会终止。超界名字明确失败，未扩展客户端研究。
- 080a31d1/080a32ea扫描60物理槽；因此容量不是目录槽位置的解析边界。080a3173的sete生成unowned，严格0/1。
- `SendRefreshStoreItem@080a0940`在080a099b检查occupied：空槽走mode0/7，非空走mode1并追加record12。详情`Store_Item`在080a8f98检查occupied，空槽静默。`MakeItemPacketData@0809f6a0`在0809f6d5/0809f6db直接复制ID与count，未做零值修复。ID/count非0是本首闭环的保守有效物品条件，不声称此序列能证明服务端内存从无异常记录。

## 验证

- `python3 -B -m unittest discover -s tests/unit -p test_storage_codec.py -v`：11 tests PASS。覆盖四请求及精确小端/合法端点/bool排除，所有F8已知形状，所有合法包逐位置截断与多尾，未知action/mode全u8范围，重复/越界/容量/条数/零物品拒绝，摘要与详情不混，模式7区别，25B名字边界和非法文本原字节，宠物内外槽不同，stored_gold上限，物理槽独立于容量。
- `python3 -B -m unittest discover -s tests/unit -p test_gameplay.py -v`：5 tests PASS，既有物品解析与离线会话测试未受影响。
- 限定新增文件暂存后的 `git diff --cached --check`：PASS。

样本全部离线合成，形状来自原证据，不能称实服抓包。未运行live/browser脚本、连接实服/API/SQL、读取账号配置/真实journal、修改进程或原缓存。无资产操作。

## 未验边界与集成责任

纯codec不维护会话、目录代际、详情一致性或经济意图；没有接入publicprotocol/entry/session/UI/scripts。实际NPC/最低等级/物品配置、真实拒绝、存取双域守恒、购买重新08、关闭迟包、断线恢复与落盘均由root当前完整可玩功能任务继续验证。宠物生命周期、金币存取、原名字异常状态仍不开放。不要以解析通过或新快照倒填旧操作成功。

本任务没有仅存子worktree的必要var产物；源代码、可重跑合成测试和本证据说明均随提交保存。root里程碑验收集成后，核对补丁等价、无独有成果和无未提交改动，再清理该worktree及临时任务分支；当前交付前不自行删除。
