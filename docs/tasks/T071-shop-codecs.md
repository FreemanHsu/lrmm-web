# T071 · 普通商店与金币纯codec
基线35cb170，T066源证据主复验通过；仅纯函数，不启用购买或任何联网入口。必读CURRENT/CONTRACTS/research/basic-shop.md。独占gateway/shop.py、tests/unit/test_shop.py、本任务单。API shop_catalog(payload)->dict {npc,mode,tax_ratio,items:[{slot,kind,resource,base_price}]} 严格9C mode0、npc0..63/count0..100/精确长度；保留目录kind原值，不猜货币/类别。gold_update(payload)->int 严格BE5B u32。shop_catalog_request(npc)->bytes 固定9B npc 0；buy_one_request(npc,tax_ratio,catalog_slot)->bytes 固定单行quantity1的9D，严格int非bool和范围，尚无调用入口。无价格浮点计算或金币/物品推定。覆盖边界、负向、乱码字节、元组来源及独立预期。生产接入由root另行负责。禁止修改其他文件/联网/SQL/游戏/缓存，交付待验收不提交。

## 交付 · 2026-12-07（待主验）

- `gateway/shop.py` 实现四个约定接口，仅依赖 `struct`。接收解密正文 `bytes/bytearray`，严格长度和 opcode；不接受 tuple/list/string/memoryview 的隐式转换。目录限定 mode0、npc0..63、count0..100；槽由当前行序生成，kind/u32资源/u32基础价完整保留，包含未知kind、零价及重复资源。
- `gold_update` 返回 LE u32 绝对余额，涵盖 0..4294967295；不产生 delta、ACK 或交易结果。请求参数只接受内建 int（拒绝 bool/浮点/子类等）；9B 固定mode0，9D 固定line_count1、quantity1，npc0..63/tax_ratio0..255/catalog_slot0..99。
- `tests/unit/test_shop.py` 的 17 项离线测试通过：独立 literal 目录/金币/请求字节向量，0/100行、u32高位、原始二进制kind、全部非法npc/mode/opcode、截断/尾随/count不符、不可变结果和严格参数拒绝；目录三元组来源验证当前npc/税率/行号，重复3704不能拿资源ID代替槽位。
- 验证命令：`python3 -B -m unittest discover -s tests/unit -p test_shop.py -v`；结果 `Ran 17 tests ... OK`。全部向量为离线合成，未登录、未联网、未SQL、未写缓存或原项目。
- 未接入生产调用、购买入口、价格浮点算法或意图状态机；没有当前店铺/交易成功证明。仅修改本任务独占的三个文件，不提交，交主agent验收。

主验：阅读四函数与全部17测试，35cb170工作树独立运行全部PASS；仅纯codec，不据此标实服目录/购买通过。
