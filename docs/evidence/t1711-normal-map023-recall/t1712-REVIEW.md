# T1712 仅召回根候选有限审查

范围：只读T1711与T1703差分、提取纯函数/明确替身检查。未导入根wrapper、未执行prepare/execute/认证或现场；T1707/1708未作为冻结真实依赖组合。本报告不授予可执行结论。

## 确定问题与修复复核

1. 原稿 `a9785fdcdec48471212ee4066fce0bb6a978c13e62f5c7229b4bb760b4543000` 的 safe_events 即使导航为空仍调用T1689六口袋专用validator。实际active208形状必然报 `Only complete peaceful023 six-pocket initial`，已纯复现；root-first-read.py及check01原结果保留。root已移除该调用及runtime模块依赖，改明确同entry零导航门。所核修稿 `a3ea671177b2a606f93be3ff06f444d5a4e62fd2550af5f1191a385624cd6862` 的分支检查通过：active形状零导航接受，错entry、moveHTTP、发送72及原75/76拒绝。原77是远端drop可见性，修稿正确没有按owned motion禁掉；完整entry/计数仍另行证明。检查使用明确synthetic分支和raw routing替身，不称全资产通过。

2. 180秒时限尚有确定等待余量缺口：当前业务写前允许<150000ms，但继承OwnedSession.write的HTTP expect_response最长45000ms（tests/browser/live_owned_session.py:125）。149秒开始等待可到194秒，再进行close；within_root_budget<=180000只是末尾记录/退出判定，不能保证总180秒。timeout-bound.json记录纯算术反例，无实际超时。已提示root最小提前业务截止或按剩余时间限制本段等待，不改共享OwnedSession。认证本身沿旧边界，不为本审另建超时栈。

## 已核接线

- guard未continue回滚/may-send保留与state所有权分支AST同T1703；main正常close finally路径保持。fresh snapshot先保存候选，再认证adopt/anchor和严格compare_fresh；资产失败保留owned context供正常退出。
- 三个实际调用均显式prepared_active=True、map_id='023'、recall_only=True。run只有cycle0，无checkpoint/多轮/approach/current197等待/召唤攻击调用；settle硬抛错。HTTP registration保留dispatch/operation/body/reply唯一绑定，初始不会伪造summon。
- CAPS零move/attack/summon/resync，recall1；四类禁止业务在依赖调用前拒绝。额外characters/cancel仍是旧认证取消清理能力，正常在线预期仍login/select/recall/logout四POST，不能把取消称另一游戏业务。根如合同严格只有四类HTTP需单独明确此例外；不能直接破坏原未完成选角清理。
- 写前实际对象现在先存business_prewrite_candidates，再资产门。离线替身验证asset拒绝仍留完整候选；arm不会写dispatch。原local idle、UUID仅dispatch、当前来源/lease/epoch门保持。没有重新引入旧003/HP182/root六口袋路线资产；CurrentActiveEntry仅调用reference.entry，不用常量True替代。
- prepare UTC180秒、execute精确180秒、BUDGET和末180000已改；150000写前门确实生效，但受上面45秒等待余量限制。零导航目前显式发送72零；73/74仍由完整账本精确发送计数拒绝，建议根独立门也严格三项真int零，避免证据文字超出门本身范围。
- sources沿现source_hashes包含公共browser源码与新REFERENCE/PINS，旧tar按reference.OPAQUE_EVIDENCE外部pin排除。最终T1707 transitive来源/PINS和T1708落盘源尚须root冻结核验，当前不能声称完整执行闭包。只读imports walk/PLAN等虽残留但无可达调用，不构成新增sender。

## 待组合的必要边界

T1707.entry必须能证明strict fresh桥后到ledger实际初始化的原BD连续；GrowthAssets/MotionLedger prepared recall_only不能再套旧HP182/fullHP/pocket1门，且三层都硬拒攻击/召唤。当前只核root kwargs与调用先后，未用活动候选替身冒称这些真实功能通过。新召回原8E/53/67、SSE与完整资产仍由冻结模块/真实后续验收承担。

check01、fixed01两日志及timeout-bound.json均保存。原问题没有覆盖，产物只var/t1712；没有公共/Git/现场改动。

## 最终窄修附录

root随后明确保留原认证取消作为正常自有清理，并将业务arm/dispatch开始门收紧为30000ms，发送72/73/74三项均零、77仍保留可见性门。只读AST再次核同，disabled最终SHA `f4c7f7954f4c8f7a43347314e2ffc8eba3c0d3653aab71b508bc9d358fb069ac`，源码副本root-final-read.py与final-checks.json保留。原150秒门及反例仍在前文和原稿中，不覆盖。现30秒开始门留出45秒HTTP、12秒收据、45秒logout与40秒offline的已知等待余量；仍不声称绝对180秒强制中止：异常恢复/自有关闭继续完成，超限必须within_root_budget=false。此范围内已报两处问题均已窄修/明确语义，无其余确定root接线阻塞；T1707/08最终真实组合仍待，不宣称候选可执行。
