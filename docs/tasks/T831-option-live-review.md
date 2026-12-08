# T831 · T828单次319升级成功实证独审

2026-12-09，root限定只读任务；输入 `var/t828-option-upgrade-actual01/report.json`、`packets.ndjson`，实跑源 `0b830e80eb4b11c5df2dd5c6b893af78c75159c6`。本任务仅写本记录和 `var/t831-review`，未改原报告/生产文件，未执行Chrome、网络/API、SQL、凭据读取、配置、进程或游戏操作。截图目检及最终验收归root。

## 结论与可复跑材料

有限离线复核 **`finite_archive_review_consistent`**：236项源hash全部与当前文件相同，无需git恢复；82条原包、17次HTTP、两份真实9C、五条经济收包、20份完整资产快照一致，未发现未解释差异。脚本复用 `tools/verify_enchant_live.py` 的source/terminal/record判定、既有完整assets/differences/complete/writes及T828 `one_command` / `raw_proofs`，按T814脚本的原包解码、资产变更回放方式有限适配本次成功样本，没有新增通用驱动。

```sh
python3 -B var/t831-review/review.py
```

产物 `var/t831-review/review-result.json` 保存输入report/raw hash、脚本hash、源核验、请求/原包序列、20阶段资产、初末完整资产、两次关闭及界限。首次通过后仅补入收据与快照精确一致、441全发送账本和六只原67互异槽断言，复跑仍通过；Python AST及限定diff检查通过。该脚本只向自身目录写派生结论，不接服务，也不执行原实服driver。

## 购买、升级与正常入口

- 当前NPC77实例13：原包索引43/44为两份9C，完整商品行/税逐项匹配快照，关闭重开revision1→3；319唯一kind2、槽8、base_price0、tax100。不是使用静态配置或历史目录替代当次报价。
- 一次 `/api/shop/buy`，新UUID，319×4、0GP、首次空槽18。索引45真实85新增完整319×4，索引46真实BE仍771212；双证与同UUID confirmed收据/快照一致。不能仅用同值BE确认成交。
- 一次 `/api/inventory/enchant`，不同新UUID，材料槽18完整319×4、目标槽14完整201附加1/1。索引47材料85余3，48为 `c4 01 00 0e`，49为槽14完整201附加1/2的85；三证及完整前后像、同UUID收据/快照一致。
- 每次经济操作前后仅新增一条9D或C3，epoch441不变；完整441账本只有64/69各1、移动72四条、9B两条、9D/C3各1。编码重建为 `9d0d6401080400` / `c3000e12`；这是原接收证据＋HTTP＋发送计数的交叉核对，不声称抓获出站字节。
- 正常升级预览记录包含1/1→1/2、4件→3件、保留/清除/永久销毁和无论结果均耗材；无概率推测。成功专属面板显示升级至等级2，共享背包显示消耗1件并升级。购买显示数量4、单价0、总价0。
- 购买和升级各一次预览取消，前后资产/游戏发送计数相同。取消零POST由hash绑定driver的运行断言及完整17请求账本支持；归档没有独立按时间戳分割的HTTP抓包，因此不将其冒称为额外网络捕获证据。截图目检未由本任务执行。

## 完整资产、恢复及结束

20份含world的快照含四次实际移动；沿既有完整assets投影逐份严格核对，包含背包/装备、角色全部属性含MP、技能/SP、任务、初始44/合成技巧、六口袋宠，并另核六宠全部原记录/provenance精确不变。本次没有剔除自然回复或容忍差异。既有投影只排除移动坐标、owner entity_id和动作budget；这些不冒充稳定资产。

只允许新增槽18的319×4，再扣为3，并将槽14从1/1改1/2。GP始终 **771212**，购买费用0；保护槽12完整201 1/1、未操作槽13完整311×1保持。无购201、用311、银行或其它经济请求。仓库4196989900仅历史引用，明确freshly_observed=false，不当本次观察。

fresh441、恢复442、重登444各有唯一真实66/68和六条互异口袋槽67，解码与相应快照一致；每次入图发送仅64/69，没有经济重放。恢复及重登后的材料余3、目标1/2和其它全资产保持。正常关闭442→offline443、444→最终offline445，last_close完整且login/manager/zone全角色、zone_connections0、world空、latest空。

## 保留界限

只观察一次result1，达到1/2即结束；报告保留missing `[2,3,4]` 与 `fully_accepted=false`。本结论不推测失败保留/销毁/属性清除概率，不验真实拒绝、缺证/未决中断、其它目标/等级/材料、Windows或长期行为。恢复/重登反映本次实际重载结果，本任务没有SQL证据，也不代替root另行所选保存核对。

root接收后已将脚本/结果归档 `docs/evidence/t831-option-live-review/`，仅适配仓库路径层级与已归档输入 `docs/evidence/t828-option-upgrade-actual01`，根复跑通过。root另行目检实际 `upgrade_1_confirmed` 全页图，确认材料剩3、GP771212、附加等级2及商店确认；该目检由root提供，未冒称本代理执行。最终SQL与验收仍归root。

交付后停止；无子worktree、提交或长驻资源。自身 `var/t831-review` 已有归档，里程碑清理由root统一处理。

## root审查与归档

root完整阅读review.py并复跑通过。脚本/结果与必要记录已归档docs/evidence/t831-option-live-review；仅调整repo父级与输入至docs已归档实测目录，原report/raw不改。root目检upgrade_1_confirmed正常全页截图：319剩3、GP771212、升级至附加1/等级2以及购买4件零价反馈均可见。当前SQL待执行，不借此标全机制已验。
