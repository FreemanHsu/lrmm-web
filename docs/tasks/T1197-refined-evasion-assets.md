# T1197 · 固定877两阶段纯资产守卫

基线eb73db8c，按T1196冻结接口扩既有refined_attack_assets；只改本helper、新test_refined_evasion_assets.py与本任务，独占var/t1197。函数 `asset_observation(initial, previous, state, receipts, *, mode=None, profile_id='refined-attack-stone-876-v1')` 保持旧876四位置调用与模式推断，显式旧mode必须匹配原前件；877只接受精确evasion标识并必须显式acquisition/prepared，未知标识/非真字符串拒绝。无新的产品、认证、传输或通用状态机。

877 acquisition初始必须057、完整slot0/arlen1707/Lv200/八口袋/noactive；无普通201和任何877、至少两个空槽、GP至少5002500。允许已有附加201及876/8593且不要求它们必须存在。最多两条purchase依receipt.item严格201→877，各一且请求ID不同。动态catalog必须完整合法、NPC33/57资源和实体相符、tax100、单价分别1..2500/1..5000000，真实OrdinaryPurchase完整confirmed收据与after公开操作精确相等；只归一各次动态首空单件五aux0与实际GP扣款，不能合并/跳过/重买/用新entry补ACK。全程同entry057、600秒、移动计数增量0..24；具体两次目录核同、每商人12步、HTTP/open/close预算与原包归属仍由driver/root负责。

877 prepared只选唯一普通201与唯一普通877，不按第一个同ID选错旧附加201。复用真实EquipmentEnchant固定4/1、消耗1/清槽和完整三证收据；同entry交易、零移动、600秒，恢复仅核新资产，不能补ACK。每个交易before/after和外部previous/state都参与连续比较；T1174前写窗口只接受同entry、完整业务前像及原GP，部分变化拒绝。逆序归一只操作副本；其它物品、GP、技能/任务/效果、主人属性、八宠decoded/完整120B/hash及九timer累计初始时钟+5守卫保持。新877额外逐快照完整核旧附加201、全部876/8593八字段，返回 `protected_existing` 保存该映射及固定 `profile_id`；旧876返回形状保持。

有限测试发现原共享assets投影不含player.budget，故仅877 prepared预算变化原会漏过。root明确授权本helper零移动路径追加严格整数（原字节域0..255）、逐快照与initial相等的budget检查，不宽泛归一45/BC，也不改通用helper/旧876。**acquisition存在合法移动，本helper仍不核其budget变化；既有导航及root必须独立审原包/预算归属。** 这是明确风险接口，不宣称全world字段已由本helper覆盖。效果消失或预算变化仍保留原failed，交root精确尾段审计。

验证均为历史793完整资产上的合成877变化，由真实OrdinaryPurchase/EquipmentEnchant生成收据，非实服或原包/SSE验收。新13项覆盖两笔动态首空/完整收据、源存在/模式歧义、重复/乱序/错ID/额外业务、错slot/qty/quote/税/实体/GP/真类型、旧三类物全部字段及中间改后复原、两次采购与enchant完整前写窗口/部分拒绝、wrong1/2/8和旧目标/876错误来源、九timer/未知/回弹、八宠raw及仅跨代96..99合法例外、技能/效果/budget/其它物、时间/移动/新entry门。旧87614项资产及13项流程兼容均保持。

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -B -m unittest test_refined_evasion_assets test_refined_attack_assets -v
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -B -m unittest test_refined_attack_live -v
```

结果27资产+13旧流程，共40项通过；assets-06.log与legacy-flow-07.log，git diff --check通过。原before-01.log记录旧helper不接受冻结新接口；legacy-02为旧14通过。assets-03记录合成catalog单行却错写slot4及budget字段名误写，assets-04仅剩字段名错误；对应原test副本保留。assets-05记录实际budget漏守卫，不覆盖该发现；原helper-05与测试-05另存。修正后assets-06全部通过。源码/原证/测试/各原日志SHA见var/t1197/sha256.json。

没有网络、SQL、凭据、浏览器、实服、服务、共享缓存或主库操作。raw_rx_sse_verified_by_this_helper与selected_sql_verified始终false；root原包proof先于归一仍是调用前提。T1198另用冻结helper做隔离内存整链，本任务不替其宣布通过。有限提交clean后停止待root验收。
