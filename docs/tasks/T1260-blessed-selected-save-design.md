# T1260 · 1027与9003所选保存离线准备

按T1249与旧T1237/T1239固定查询边界准备，不执行SQL、不新增CLI/transport、不提交。产物在`var/t1260`：固定query.sql/query-design.json、无I/O纯selected_save_matcher.py、expected-from-actual819.json、actual-references.json、原源码提取重放脚本、7项纯tests及输入/产物SHA。状态仅prepared_pending_actual_audit，T1255原failed不改，root/T1258完整审计仍为未来查询前件。

唯一固定1197-byte SELECT仅owner1/order0/type0/BINARY arlen1707的1027/9003，沿旧19列模板只替换两个ID；跨socket selected_rows/源行数总量与同地址所有物品冲突计数保持，LIMIT3拒溢出。matcher严格恰2行：1027 socket0:13/count86/全部aux0，9003 socket2:2/count1/option8/10/duration0/synergy194/25，GP4164079835。所有完整八字段/真整数逐项核；不继承旧末件或任意动态槽许可。串号只将未来实际uint64读值转十进制，新读无wire前像，不猜旧值。

819唯一root_failed_current实际后像，与818归档原helper和生产模型重放的脱下/施用/穿回三笔核同；原report/raw与归档gzip逐字一致，74原包与三笔UUID/body/public/raw引用逐项绑定，局部重放不冒称实际SSE序号独审。469归档Python源逐SHA核原report，缺少静态protocol表的两轮导入失败保留，随后从实际source_commit取得精确tracked git blob并独立pin，仅用于离线导入。7项纯matcher首轮通过，SQL行均synthetic。详见var/t1260/REVIEW.md。

没有独立接受819 timer边界、没有实际保存结论或新业务。root须完成完整原failed有限接受、现场offline/租约/源与证据门后，沿既有exact-allowlist查询执行及正常console退出另证；本准备不授予执行权限，不扩大保存/收益/活动宠生命结论。
