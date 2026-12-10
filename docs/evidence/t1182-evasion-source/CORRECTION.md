# T1182 当前购买限制更正

原报告 SHA256 `740f9c55269347f55669d923856901ca168df0145d2b2ccd5e97a12a014ecba6` 已原字节保存为 REVIEW-original-incorrect.md；原manifest另存sha256-original.json。REVIEW.md为修正版。source-evidence.json及generation-and-catalog.json不改。

错误：引用T798/T792旧文字，断言现有附加201会阻止普通新购。该历史限制早经T801集成消除；研究未查现购买模型即作当前限制判断，是本报告的问题。

当前源码依据：

- docs/tasks/T801-nonstack-purchase.md全文说明原080a4054→080a40df非堆叠首空分支及已集成51b66776→6c19a89、ad66f116→254ead6。
- gateway/shop_purchase.py:239–246：只limit>1才要求旧同ID附加为0，所有旧同ID仍要求count在1..limit。201 limit1故允许既有附加单件。
- 同文件247–261：旧count1+quantity1超过limit1，不合并，寻找首空并构建五附加字段全0的新单件；原前后像均deepcopy。
- 同文件286–301 _matches：原完整槽集合和旧稳定字段不变；既有非堆叠同IDduration只可不增长，新记录仍完整精确。
- gateway/shop_purchase_session.py:115–140：当前可信profile、目录/税率/余额/完整背包/共享idle门后直接构造真实OrdinaryPurchase；没有另设旧附加201拒绝门。
- web/shop-ui.js:107–145：真实provider/目录/税率/合法价格/余额和空位准入；不按既有201的附加字段拒绝，max_count1固定数量。没有需要为此新增的UI能力。
- tests/unit/test_nonstack_purchase.py已含真实模型与生产会话的保留旧附加201、新零201、首空/稳定字段/双证及恢复检查；本更正只读，不重复实现或跑T1185正在做的有限probe，也不冒称已收到其结果。

正确后续：旧option2/level1的201不能再作为877普通附魔目标，但可以经既有NPC33正常购买一件新普通201并保留旧件。需要fresh合法目录、余额/空槽和85/BE结果；不是产品缺口，不需更改NPC、购买规则或删除旧物。仍需新扩877的精确购买/强化profile与当前配置核验。

没有修改主库、原49值或catalog证据；本次新增的只是当前源码审核和报告更正。交付停止。
