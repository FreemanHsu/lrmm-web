# T1739 · T1740 被动恢复与一次召回封装有限审查

审查范围是 T1740 相对 T1736 的有限差分；未 import 或运行任一 root wrapper、认证、prepare、execute、attest。未用模拟测试代替完整资产原包证明，未开展现场操作。运行来源最终固定仍归 root；T1738 文档收尾不作为这里新增实测。

发现并已修一处实质期限错误：首次 `growth_hooks.check` 为 `<1500000`，文案却称300秒。root 已改 `<300000`；旧稿保存在本目录 `wrapper-first-read.py` 和 root 的 `growth_root.before-deadline-fix.py`。本审不修改任何源。

修后被动等待逻辑符合有限范围：每个真实 `state()` 先进入 `CurrentActiveEntry.observe`→`entry_after_fresh`，再检查单调时钟0..120000，最后判断HP严格过半且MP等于最大。120001ms已ready仍拒；恰120000ms只允许已ready结束，不再等候。循环没有POST/arm/click；只记录已验证的生命变动和完整对应状态/proof。完整raw由现封装finally保留。未知/降低/原prefix变更等仍由原entry_after守卫拒绝，不是本模拟检查补造通过。

T1738 continuation仍先验证原始完整entry，保留strict初始新67生命约束；后续只准同代真实BD单调增长及已有远端可见性，180秒时窗/原RX计数/零命令/完整owner、宠origin和其它资产均不变。等待120秒本身未扩大该180秒门；若额外认证/采样/UI延时越界，会保守停止，不豁免。

开始召回前仍通过完整 `GrowthAssets`、`MotionLedger` 和真实dispatch前重核。正常源body在UI准备后重新取当前状态，HTTP只允许一次recall；没有新增attack/move/summon/skill/economy/pickup/resync权限。当前强加HP>半/MP满是本次root下一步前件，不是原游戏召回规则或服务器补血声明。

认证与cleanup沿旧 `build_session`；AST复核除recall写前30→150秒及其文字外，其余该函数不变。`main` 的运行try/finally除最终预算180→300秒不变：业务或观察失败仍正常close，原candidate/raw/report保存路径保留，cleanup没有被被动ready条件或业务错误阻断。CAPS完全相同，仍同账号slot2、一次recall、无重试；租约/最终report预算明确300秒。

## 租约余量的独立时间边界

原新稿只保证recall距执行clock_start <150秒，且UTC租约尚未过期。租约是prepare签发、execute允许签发后<120秒：例如110秒后execute，再140秒recall时，执行门成立但300秒租约只余50秒。因此“reserve150seconds”不能直接解释为UTC租约余量保证。已反馈root：若需150秒租约余量，最小增加recall写前 `expires-now >=150s`，不限制原正常cleanup；否则需明确仅指执行时间预算。最终处理见APPENDUM（如生成）。

## 有限验证

`check.py` 仅AST提取被动循环及静态函数结构，6个明确synthetic例：立即ready、HP恰半/MP未满后真实格式样本变好、恰120秒ready、120001迟到ready、120秒未ready、资产验证失败但外观ready。全过。此harness不导入root，也不验证真实自然恢复速度或未来达标概率。

check-01在函数AST差分中遗漏同时变更的诊断文字而失败；原脚本与log保留，check-02只允许这条精确文字差分后通过。`static-checks.json`保存禁用状态/精确预算/CAPS和上述纯算术反例；不计作现场结果。

剩余实际前件：root冻结T1738最终运行源/完整closure/pins、独占新lease与fresh归属后才可启用。下一真实新67必须77/19；不能拿被动BD修饰新entry保存比较。当前第二次历史结算与全局生命债均不因本候选消失。
