# T1385 · 已购807资产接续与空heartbeat计数

基线 `2b5f82b6e3c317756746b0974c794136c73cf724`，仅修改既有 `tests/browser/dye807_assets.py`、对应 unit 与本交付说明。公共合同、flow、gateway、cache和原实际失败均未修改。无游戏、SQL、网络、浏览器、服务、账号或敏感研究文件操作；实际检查祖先/归属目录未发现适用AGENTS。

## 精确改动

保留默认完整模式，唯一新增 `Dye807Assets(fresh, rows, *, prepared=False)`。`prepared`必须真bool；True固定111/slot2/Lv20/color8569/GP7982724/六口袋/noactive/全装备空，袋13完整普通807×1且无第二807，技能3lv0/SP8及原完整入图门保持。prepared仅一次dye和一次completed resync，300秒、两entry；禁止移动/NPC/shop/切图/补买/伪造purchase proof。`purchase`必须始终None；真实 `.dye`仍按原五键proof重算，唯一允许13消失及FC23017，其余全部资产/8326 duration/14stats/旧代BD尾/宠raw规则保持。completed新66/68不得补旧FC/85，root独立对原失败已购证据与新fresh进行归属/完整资产映射。

原 `receipt_result` 和 `observe` 把全部 `zone:send:*` 当业务命令，误包含 `zone:send:None`。现复用 `test_pet_heal_live.writes` 的精确None排除，但先严格校所有zone发送key及真int非负u32计数；只有这个精确key分离，其它opcode仍参与严格预期映射，不能隐藏额外84/9D或未知写。空heartbeat保留在原state/proof，未删除或改写历史计数。

原来源为 `client.py` 的 `HEARTBEAT_INTERVAL_SECONDS=30`、`heartbeat`中空payload send，以及 `Connection.send`按空payload trace None。独立门要求0..21（完整600秒）/0..11（prepared300秒），同连接非减且增量≤floor(观察时间差/30000)+1，严格有限时钟。数字和一边界余量是root认可的本次验收预算，不声称原游戏规则。普通283/B0即使public epoch变化仍累计、不得reset；只有已通过唯一resync、原完整新entry及跨代资产门的完成态恢复才能从零重置。恢复真实连接/鉴权另由root原边界证明，helper不新增认证栈。

原proof接口、默认业务和返回形状不变；只扩EXTRA包含共同合同、本说明、原计数/原包证据和现writes来源。806旧flow与产品代码完全未动。

## 历史原件及有限验证

直接读取 `docs/evidence/t1377-actual01` 原failed report/raw/root-failure-audit：before_buy没有None（按0），terminal None=1；终态与前态业务差仅9D一次。原85 `850d01270301000000000000000000`、BE `be84ce7900`可由真实OrdinaryPurchase完整重放出袋13/807×1/GP7982724，但**公开online after未保存**。`var/t1385/old-counter-reproduction.py`只复现原计数谓词，以退出末态计数作有限差异证据，原assert失败保留 `old-counter-failed01.log`；它不是actual purchase_proof完整复验，不把terminal拼成after。T1377原failed及缺完整后像事实保持。

`test_dye807_assets.py:prepared()`由历史849结构构造明确synthetic新111/已购807入图，不冒称下一fresh或原actual after。沿真实DyeItemUse及完整66/六67/68/43/44/4A/46生成结果/恢复，purchase=None。`dyed`和`new_entry`原builder签名保持，只让后者接受实际可有的shop_operation=None。

命令：`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_dye807_assets.py -v`。`var/t1385/unit-01.log`首轮13项通过（旧8+新增5）：原failed实际计数/raw模型有限核；prepared唯一染色/刷新/heartbeat/恢复；精确身份、GP、源13/唯一性/真bool/300秒和禁route/buy；heartbeat类型/上限/单调/增量/未知opcode与B0不可reset；synthetic购买heartbeat兼容和FC缺失不能借新entry补证。没有新增测试失败；保留先验原谓词失败。未跑全默认、未重演任何经济或实服动作。

helper与fixture已通知root/T1386按冻结SHA做独占副本真实组合。完整源/原件/产物指纹在 `var/t1385/source-sha256.json`、`SHA256.json`；单提交后停止待根验。本交付不代表接续实服已完成、所选保存、活动宠生命修复或Windows验收。
