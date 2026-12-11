# T1745 — wounded023召唤后被动回复有限独审

所审 `tests/browser/fireball_growth_once.py` SHA256 `47c6f8437ad3fa6c3dcfd2cc3e8a9a1ef7410ada05d1aa75eb7319905b5054de`；HEAD `7a32f5618c86fbb41fb256f2300ce17bafb58c4e`，原文件SHA `7b62273ae3107e2457be403b805059a4bf90ca0a42f080ce8d097778e67c966f`。快照 `flow-reviewed.py`、原差分 `reviewed.diff` 已保存。

有限结论：新增helper自身未见确定业务放行缺口；但**不能将旧根壳直接复用后宣称timeout必能正常recall**。根已接受下述准入补充，待其实际差分另核。

1. 88–110行先真实state→候选保存→现有完整`checked('recall_eligibility')`，任何prefix/资产/历史健康错误向外抛。HTTP数量严格不增。默认无wounded标志短路不调用；fresh_scope禁止wounded与recall_only/prepared混用。既有异常分支仅标failed并抛，不继续recall或攻击。
2. 超过150000ms先判deadline，即便晚到full也False；正好150000且full为包含边界，可True；非full在该边界False。ready只来自当前HP=max且MP=max，未编造回复或改变health规则。返回False跳过整个候选/攻击块，经原wait_idle、完整新前像与原召回路径；该路径仍可能被真实资产/业务/时限门拒绝，不能保证异常后一律收回。
3. 原before_attack和arm/dispatch仍负责之后的当前身份/geometry/资产/健康；一次ready不是未来攻击授权。新代码无sender或计数修改，末尾仍严格summon/[可选attack]/recall序列。600秒单段门和根共享600/570秒门未放宽，三周期上限未变。
4. **具体根壳边界**：旧`var/t1730/growth_root.py:336–340`三轮准入无剩余时间门；若全局450s开始本轮被动观察，150s晚到后helper正常False，但原root570s写前门必拒recall，600s总门也可能先拒。纯时钟例已复现，不是当前已发生现场失败。root采纳下一T1744在六口袋新轮前核elapsed<360000及实际lease剩余≥240s，否则停止batch；summon arm/dispatch再核同门，原570/600保留。此方案需实际接线核验，本报告不预先称已实现；UI/HTTP/cleanup等待无硬耗时保证，超过总预算仍应如实报告。

`check.py`仅AST提取实际新helper，8个有限synthetic案例：即时full、迟到full、精确边界full、未满timeout、proof异常、意外HTTP、时钟回退、晚轮次全局写前拒绝。check01首轮通过，无失败日志。静态证明去掉新增helper及仅两处调用点改动后，整文件AST与HEAD完全相同（default-ast.json）；没有重新跑完整默认或浏览器，也未声称真实被动成长通过。root另做完整timeout→零攻击→recall单测，本审不借其尚未提供结果。

仅var/t1745产物，无公共修改/现场。此次helper审查冻结；如root提供准入差分，只另附增量核验，不覆盖本稿。
