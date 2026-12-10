# T1167 · 876 有限流程纯资产守卫

基线 `172b3ad5`；仅新增 `tests/browser/refined_attack_assets.py`、对应 unit 与本文，离线产物在 `var/t1167`。已读 T1165、T1158、归档 T1162、CURRENT 相关项、实际三种收据模型和既有 `tree_handoff_flow.asset_observation`。祖先 `/Users/jun/.codex/AGENTS.md` 为空；本批没有实服、网络、SQL、浏览器、进程或公共缓存操作。

接口固定为 `asset_observation(initial, previous, state, receipts)`。每项必须精确包含 `kind/before/after/receipt`，收据必须与该笔 after 实际投影逐类型、逐字段核同；拒绝历史标记、额外字段、仅 status 字符串、错误观察标志、伪 bool/float 数值。纯模型构造器用于验证来源和取得完整预期形状，不产生原始收包或补发 ACK。真实原包、SSE、请求唯一性、身份租约及最后 dispatch 仍由 root/T1166 独立核验。

初始已有唯一普通201且唯一普通876即 prepared，限定057、600秒、零位置变化及零新增 move114，不可夹带回城/购买；初始没有201而已有普通876即 acquisition，限定111/003/057和900秒。root 已确认此判定并在外壳另有显式 acquire/prepared。取得与施用不能在一次守卫基线中合并。

- 回城：真实完整 ReturnScrollUse 公共形状，普通8593恰减一或清槽，111→实际003/057，epoch/entry递增，B0及新入图观察标记完整；source85可真/假但消费证据枚举必须相符。GP不变。
- 购买：before 当次完整 NPC33/tax100/唯一201目录和当前实体、单价1..2500、数量1、真实首空槽普通八字段；完整双证 receipt（含 epoch/NPC/目录代次/目录slot）核同，GP恰减当次报价。没有201基线才能购买。
- 强化：完整 EquipmentEnchant 876 profile、唯一普通201/876前像、材料减一或删除、201变 option2/level1、GP不变、三项观察均精确。该公共 receipt 原本没有 epoch；由 before/after 同epoch/entry绑定。恢复后 `inventory_operation=None` 不影响已完成记录，但新 entry 永远不能完成旧记录。

每种业务最多一笔，request ID不可复用，回城只能在购买前。每笔时间严格递增，位于初始/当前窗口，拒绝落在未完成中途的 previous。每笔 before/after、调用 previous/current 都加入按时排列的检查链，防止中途非目标变更或 timer 回涨被最终状态掩盖。仅复制后逆序撤销已证指定变化；卷轴耗尽与购买复用首空槽亦不会冲突。所有原快照/收据原样保留。

归一后复用既有全资产守卫：全部主人 decoded/14属性、技能/SP/任务/库存/装备、八宠完整120B/hash；同entry raw严格相等，跨entry只沿既有96..99例外。初始九个已知正timer逐项存在且唯一；同一初始槽/物品、非增、不归零、elapsed+5界，未知duration不放宽。附加全投影类型结构校验，避免数值类型混同；epoch/entry历史不得倒退。主人仅原被动非降界，无额外vital豁免。

返回 mode、业务kind/request IDs、每个快照的原全资产观察结果，并显式 `raw_rx_sse_verified_by_this_helper=false`、`selected_sql_verified=false`。不声称 raw/SSE 归属、实际施用、收益、随机失败、Windows、SQL或vital债已验；无状态发送预算仍属 root，尤其003→057原门/移动上限及独立新入图原包核验不由资产比较代替。

验证：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_refined_attack_assets.py -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_tree_handoff_flow.py -v
```

新12项均过（两轮），原守卫18项过。fixture读取归档 T1149 actual793 的完整八宠/九timer/资产，所有回城、目录、购买、强化及恢复改动明确为 synthetic；终态由真实 ReturnScrollUse/OrdinaryPurchase/EquipmentEnchant 模型生成，不手写成功收据冒充实服。覆盖两种回城证据、003门后取得、首空复用、876计数1/10、完成后恢复、伪收据/数量/槽/税/价/NPC/GP/aux、非目标变化、隐藏中间变更、timer未知/回涨/清零/超界、重复业务/越界时间/新entry补证及prepared旅行拒绝。没有失败测试；保留首轮和收束轮原日志，不覆盖。只读定位中若干不存在的旧路径/glob已以实际路径替代，未作为产品失败。

SHA256：

- 模块：`d7140c19ad7b3048dc4c1483770572fbd0c0d2b4f6efd35b4db9a6453620e7f2`
- unit：`cf92631da91622b67d76d65d6e184cd2425a6202cee7a85cdb9a72461f62aa70`
- unit-01.log：`9c59cb6e96f2cbd8d251f39ec4b84e89d6d1d98238540f4d1d40875da2e908f8`
- unit-02.log：`fbd6b1f740eb076c5f04d204a9fdd461b52cde4cf9db3d41c40ed7a45753524d`
- protected-assets-01.log：`a8c6081d700c4aea1d36bb13c2e5a67e870e56034cff830defcdbc752be13d9d`
- 原fixture report.gz：`98a7764f162b935324f296a6ee4a1b84ef978f20e9d4206cbbe7338f148ae901`

`EXTRA` 列出本模块/测试/合同/原fixture及直接依赖。root 整体 source freeze 仍需包含已有 tree_handoff 的间接 browser 依赖及原 provider 数据，不能将局部列表误作完整加载证明。完成有限提交后停止，由 root 审核和集成。
