# 单次卷轴复活与恢复观察

实际消费发生于2026-12-07 08:09:35–49 UTC，源码9de3520/loaded60693f5，工具c4c7ea6；严格单次C3，A4→85 confirmed，8115从10到9、口袋1复活。根报告consumption/report.json仍failed：普通reload后工具误期待自动接入，未点正常同步；cleanup又因64KiB config界限拒绝合法地图状态。没有重跑消费或改失败结果。

root已核293源、58实际静态响应、3图及前后指纹。same-entry-confirmed-state.json补录当时epoch35完整权威结果。attach-refused.json为T360在epoch已变时拒绝，零POST；不是刷新成功。

close.json为T361实际自有恢复epoch39/retry4：完整六宠新120B、除复活字段外其他资产及原奖励收据一致，历史卷轴confirmed标prior_session，当前entry零C3，唯一正常logout→offline40/close39完整。tools/close_confirmed_scroll_recovery.py执行指纹在报告内，源码随后归档；无SQL/人工状态修改。

真实90秒静默误断是产品缺陷，T362定位、T364修复。T363修共享cleanup配置上限，T359/T366将另验正常召唤收回、网页同步和静默稳定性。已成功的消费不再执行；正常成功、取消、错误、恢复与存档覆盖分开记录。
