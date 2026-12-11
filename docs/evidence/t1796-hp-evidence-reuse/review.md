# T1796 受伤HP药证据复用审查

审查基线：`4307c9b70e203d4794b9ca4b0a6b53cd3e1a6af5`，2026-12-11。仅离线读取已有报告、精简原包与Git源码；不访问网络、浏览器、实服，不执行游戏动作，不恢复大文件到Git，不修改生产、CURRENT或FEATURES，不提交。本报告没有新增实服通过声明。

## 复用结论

**T398的真实受伤3704单次使用、T407的同一来源药瓶所选字段重登保存可以原样复用。无需为重复证明这些已验事实再消耗一瓶或制造受伤。** 它们属于旧角色选择slot0的历史实证，不能改写为本阶段角色选择slot2的新样本，更不能改写为新“已确认持续战斗中F1用药”路径的实证。

| 事实/能力 | 可复用范围 | 不覆盖范围 |
| --- | --- | --- |
| 3704给角色回复HP并消耗1件 | T398正常Chrome背包按钮，真实受伤HP37741→39543、净增加1802，源18数量986→985，唯一84，BD03/10与85双观察 | 当前slot2、F1、战斗中接收按键、移动/攻击请求竞争、所有普通药 |
| 源物品完整身份与正常页面显示 | T398固定普通3704源18，8字段记录、当前请求confirmed、背包985和HP显示，root当时核实际HTTP字节及截图 | 当前页面源19×2或其它槽位；本轮界面和焦点/成员选择正确性 |
| 正常退出后所选数量保存 | T407随后必要重登，源18完整8字段仍985，与T398 after精确对应；装备6、背包19空、GP所选比较 | 全部存档字段、当前slot2保存、SQL耐久性、故障恢复全部分支 |
| 原协议和目标编码 | 同为84/source/character3，角色BD与源85；3704普通配置仍HP/stat10、quantity1 | 新API/新确认器/快捷栏资格与最后发前门的端到端验证 |
| 本阶段战斗中角色F1修复 | 可引用30组合成真实生产门/发送链测试，证明离线限定行为 | 不能列为实服战斗中补血成功；两次死亡/药量未变也不能算成功 |

FEATURES E05现仍为“部分支持”，明确引用T398和T407。保留其历史实证合理；不可据此升级为当前快捷栏、全部角色/药族、真实拒绝和全部恢复机制已完成。

## 原证据核验

T398 `report.json`：status=observed、actual_game_server=true、synthetic_events=false；工具提交00fc6ac6、loaded ec29cd8d；角色选择slot0/arlen1707，epoch55。唯一四个POST路径为login、characters/select、inventory/use-hp、logout。放行前HP37741/max39543；after HP39543，source18普通3704 986→985。final_changes仅源数量、player.hp与stats[10]，source_hashes_stable=true。原报告限制明确：不证明唯一回血因果、无本瓶后续登录或SQL证明。

精简原包 `root-vitals-items.json` 可直接复核：入图66 HP37675，先被动BD至37741；随后 `bd030a779a` 为HP39543，再 `851201780ed9030000000000000000` 为源18、3704、数量985，两者received_ms间隔16.691417ms。该包序是真实该样本的观察；协议没有事务ID，不能声称已排除一切同期自然回血。此限制不抹掉“真实缺血时单次正常用药、数量-1且HP净增加”的有限样本。

T407 `report.json`：loaded/source04ecb1d0，epoch57，同角色slot0；仅login/select/logout，零再用药；`selected_bottle_reentry_verified=true`，引用的prior_report_sha256与T398原件一致。entry与after的源18均为 `{slot:18,item:3704,count:985,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}`。报告通用`persistence_verified=false`并不否定这个显式所选字段核验：它禁止泛化全资产/SQL耐久性。T407的HP39543只是重登当前值，没有足够依据把它归为药效独有持久化证明。

本审查核读JSON和原包，未重新打开历史截图；旧视觉结论引用当时root报告，不冒充本次目视验收。原失败环境T407-01仍保留；未篡改或覆盖旧报告。

## 代码路径差异与证据适用性

1. **旧背包路径**（ec29cd8）：`web/gameplay-ui.js` 的inventory-use-hp按钮→`useHp()`→`/api/inventory/use-hp`→`HpItemUse`。当前仍保留该legacy方法及类；当前`gateway/consumables.py`开头直到HpItemUse结尾与旧文件逐字前缀一致，`hp_use_request`仍编码`84,source,3`。这是协议/普通物品既有机制证据可复用的代码依据，不等于整个旧页面仍未变。
2. **当前正常背包路径**：同DOM按钮现在调用`GameplayUI.useStat()`→`/api/inventory/use-stat`→`gateway/stat_item_session.py:use_stat_inventory`→`StatItemUse`。新确认器要求写入门/RX floor之后的对应BD与源85；完整恢复快照不代替原响应。配置、目标3、数量1、源8字段、存活与epoch、业务锁和冷却均检查。T398的旧`use_hp`实样不能单独证明这一新前端/API路径已在当前slot2缺血HP下实测。
3. **当前F键路径**：QuickbarUI键事件→QuickbarIntegration冻结唯一成员/物品→`quickbarConsumableGate`→`directItem`→`game.run/useStat(beforeDispatch)`。本次419512ce修复只让冻结的角色普通药走专用门；`allocationSharedGate(...ordinaryStatOwner=true)`仅豁免已确认combat.target，保留pending movement、movingPost、movementUncertain、attackFlight、attackUncertain及经济/技能门。`directState`在最终发前窗口再次复核这些请求门。宠物药和技能不继承豁免。
4. 对22546c3b→4307c9b7的有限diff检查：`gateway/stat_item_session.py`、`gateway/consumables.py`、`gateway/consumable_profiles.py`和`web/gameplay-ui.js`没有改动；此组文件只有`web/quickbar-integration.js`出现9加3删。另有world-player共享门接线。故本次新增风险集中在快捷栏资格/竞争窗口，而不是重写3704原服效果或物品编码。
5. T1796已有30组离线测试使用真实共享门与GameplayUI发送链、合成transport，覆盖持续combat.target放行、死亡/旧成员/源变化/冷却、5种paint期间新请求门零发送、unknown防重发。它们可作为代码回归证据，**不是新实服证据**。

## 最小真实未决项

- 先由有权限的root审计**已经发生**的本轮MP12→15使用：按同epoch、来源/数量、唯一发送预算、BD03/11及85、对应新请求和页面结果核对。当前输入只告知它待audit，本报告不提前判通过。通过后最多填补当前普通角色MP与共有use-stat管线的该次闭环，不能替代HP/stat10、战斗中F1或全部恢复切点。
- 新“当前角色slot2、存活且持续已确认战斗时F1使用HP3704”的真实成功仍未证明。旧slot0背包样本、30组离线测试、死亡前的未定时F1、药量未变都不能顶替。若当前阶段没有自然出现且仍安全可用的缺血场景，保留该一项未验即可；**不为补图制造伤害、不再让主人独自承伤、不无限刷怪，不重发结果未明的药请求**。这不是继续游戏操作的授权或建议。
- 当前slot2这次HP消费后的新保存链也没有证据，因为成功消费本身未证明。无需另开重登/SQL验证来重复T407旧slot0数量保存；只有将来已经获授权且自然发生的新消费，才有对应新保存事实可顺带核对。

阶段普通208宠主战197四场均满HP（root提供的阶段事实）意味着本轮没有可报告的缺血HP正例，不能把满HP战斗当补血验证。两次主人承伤失败仍保留失败。可以同时接受“3704机制及旧正常缺血闭环有真实证据”和“新战斗快捷入口尚缺真实成功”，不需要抹去旧成功或强行制造新成功。

## 来源及代码SHA256

以下为本次只读计算的SHA256；路径均相对仓库。报告原件的前两项与原README公布值一致。

| 路径 | SHA256 |
| --- | --- |
| docs/evidence/t398-injured-potion-01/report.json | `71c962e515de5907afb468d96ae64d1035b37c3635d5e655a8772460aec0310e` |
| docs/evidence/t407-growth-entry-02/report.json | `1162a34c207421c6c23f9a5c10a62be1fd58eabd877ceacfadc4adf4ea70de84` |
| docs/evidence/t398-injured-potion-01/root-vitals-items.json | `f6a4d8a460cc2afa2ce399b824331f670ee74ad9f5ca97585e6e4568384981ed` |
| docs/evidence/t398-injured-potion-01/README.md | `f4eef0ddaa17f5cd0cabc27bad53675d0059d0ad862ccc20b009345e23976f76` |
| docs/evidence/t407-growth-entry-02/README.md | `0b057315376a9991d212e000d3d10a0f03829e1b11c11e96fef82add44bbb8da` |
| docs/FEATURES.md | `c4364b969866247d02dc36cee0d60040afcde8bfe4e37af87ab4a3f97b953553` |
| gateway/consumables.py | `545f3c19d518d5c59919b61c83307a747e7d05a0ac0ff31066ef99f02625ab80` |
| gateway/stat_item_session.py | `95a2fdab851b077b3e912da394ce9963b47bd4cfa5cb88b5eaebd7b1a3cd5864` |
| gateway/consumable_profiles.py | `d0f174f077f6a3c784b5fdebdfa17e854aa5928ec77b105d91f8de974a9cfe04` |
| web/gameplay-ui.js | `aaee5be78ed2cc8c0ac288d9ce4a6b29115d0ddcb284ad3740b32b3471b5d538` |
| web/quickbar-integration.js | `71c2f25cc29334c72bac01a10f682d12210b9bb63c469f00512f8f65ca34cde8` |
| web/world-player.js | `8e3d21ad2ac6b79da7ef26b0c507cfa8d9018c7143b03d1931e0c35ece339842` |
| tests/js/test_quickbar_combat_item.js | `babf3b99f8f46ee6a0f7bee604841c890e42b462506ea4cbd439231e425eade6` |
| docs/evidence/t1796-hp-key-failure/REPORT.md | `67b20ca68cc9f8e60a444d4837180952f965e384f3783588405ed249cb4fc774` |

原T398报告记录的历史`web/gameplay-ui.js` SHA为`4e98945b36efb9ae3f7c31e9919601212b961f20fbd5c370f767b23b50ed7621`，历史`gateway/consumables.py`为`de98c87fc8344a614d6ed49a1185132855b9a32631d34d8a98ba6179512b0f5d`；与当前文件不同，已按上面的实际路径差异限定复用，未宣称源码完全同一。
