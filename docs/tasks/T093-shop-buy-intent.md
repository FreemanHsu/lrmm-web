# T093 · 普通806单件购买纯确认状态
基线b3aa530，root公共整合，独占gateway/shop_purchase.py、tests/unit/test_shop_purchase.py、本任务单。先读CURRENT/CONTRACTS、T091报告、T090真实证据目录、gateway/shop.py/gameplay.py/skill_intent.py。无网络/SQL/角色/缓存/原目录写/公共文件修改/提交权限。
实现纯class BuyOne806(request_id,pocket,gold,rx_seq)。只支持806非堆叠quantity1、total_price100；构造gold严格u32且>=100，seq严格非负int；pocket是完整68后的string槽0..79→完整record(dict slot,item,count,option,option_level,duration,synergy,synergy_level)，验证整数范围与key/slot一致、无alias、至少一空槽；已有806仅接受count1且普通零option/duration/synergy，否则拒绝。复制输入，不能写world/transport。fixed806/100依据T091+T090，不冒充通用购买/税率算法。
observe_inventory(pocket,slot,seq)->None|'confirmed'|'conflict'：仅seq>barrier、有效85变动；先完整验证输入，比较发送前所有已占槽稳定字段(item,count,option,option_level,synergy,synergy_level)，旧duration可自然流逝不用于经济确认；旧已占槽被删/其他新增物品/多新槽/新806属性非普通/数量非1均conflict。成功候选只能原空槽新增806count1且所有属性含duration为0，并且本次85 slot就是该槽；记录inventory_observed/slot。其它无变化更新不当成功，不能把已有806同值85当新增。新槽与目标以真实报告为准，不硬写17或任何slot。
observe_gold(value,seq)->None|'confirmed'|'conflict'：严格u32；仅seq>barrier；value==before-100记录gold_observed，value==before仅记录已收到同值，不判rejected/confirmed，其他值conflict。两证可任意顺序，必须都真才confirmed；不修改真实余额。任何同值BE/85单独/发送完成都不算成功。
public()->deepcopy {kind:'shop_buy_one',request_id,item:806,quantity:1,total_price:100,gold_before,expected_gold_after,inventory_observed,gold_observed,gold_received,slot,status}。terminal锁存，迟到/重复/畸形观察均返回终态不改变。finish(status)只允许未决→unconfirmed或conflict；不能外部强行confirmed/rejected。新epoch绝不通过重新登录66/68倒填成功，外层只finishunconfirmed。
测试meaningful：不同先后/原空slot/同值BE/已有806/旧RX/重复/partial/额外资产变动/多槽/满包/输入类型/拷贝/terminal迟到。无完整fake成功冒充真实。交付文件/测试结果/未验边界，等主验不提交；公共接口若需改变先问主。

## 子任务交付（2026-12-07，待主验）

实际共同基线 `dc79bc5`；按root指派读取CURRENT/CONTRACTS、T091报告、T090真实目录证据及T092当前806数值/Zone指纹PASS。独占新增 `gateway/shop_purchase.py`、`tests/unit/test_shop_purchase.py`，仅更新本任务单；未修改公共接线、UI或其他文件，未提交。

`BuyOne806(request_id,pocket,gold,rx_seq)`、`observe_inventory(pocket,slot,seq)`、`observe_gold(value,seq)`、`public()`、`finish(status)`按固定接口交付。只处理806普通非堆叠单件/100GP；规范string槽和完整record严格验证所有wire整数范围及key/slot一致，拒绝满包与异常已有806。基线和public均隔离拷贝。新槽不写死，遍历所有原空slot的两种证据顺序均测试；已有同值806、无变化85、同值BE、单证和发送本身不会确认。已占槽稳定字段变化/删除、多新增、非普通806、partial新槽消失或换槽均conflict；旧duration不参与经济稳定字段比较。

root审定补充契约：terminal在校验任何迟到输入前返回锁存终态；pending先严格校验seq本身，seq<=barrier直接忽略旧payload（即使其畸形），只有新事件才验证完整pocket/slot或u32余额。首次或扣款前同值BE只记录gold_received；已经收到expected余额后又收到before余额，立即conflict，避免保留部分扣款证据并由后到85错误确认。该交错及terminal后迟到完整双证均有测试。新epoch必须由外层先finish('unconfirmed')，不能用66/68倒填旧成功。

主读审补充：request_id严格为ASCII `[A-Za-z0-9_-]{1,80}`，拒绝任意对象、Unicode、空值、空白及超长ID；public接口不暴露可写request_id属性。

验证：`python3 -B -m unittest discover -s tests/unit -p test_shop_purchase.py -v` 首轮24项PASS；补充RX/余额回跳两项后shop系列91项PASS；再补request_id边界后本任务27项PASS，shop系列92项PASS，`git diff --check` PASS。全部是离线合成状态测试，未联网、运行SQL、登录/发游戏包、构建缓存、写原目录或触碰运行会话。

未验范围：真实9D/85/BE成交、发送与同client/world/epoch守卫、公共锁与幂等、恢复/超时接线、UI和实服持久化/SQL serial由root后续整合验收。85/BE无on-wire事务ID，本状态只提供独占窗口内观测双证，不宣称协议因果或持久化证明；不支持其他商品/数量/价格税率/使用/卖出。
