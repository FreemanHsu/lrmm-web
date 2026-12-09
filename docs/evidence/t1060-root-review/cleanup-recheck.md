# T1060 root cleanup 修后有限复验

结论：原报告第2项NPC283未adopt入口的cleanup阻塞已修复；6项定向合成测试全部通过。此结论不覆盖仍由原flow agent处理的第1项public/attempt epoch恢复问题。

探针 cleanup_probe.py 使用实际RootOwned.prewrite、guard、close、transition、exact、adopt和继承OwnedSession.guard；仅将网络dispatch/state/wait/save替换为内存，source/lease SHA和NPC16格查询由fixture替代。成功例先经过真实guard dispatch记录283前像，再模拟完整057→111交接，最后执行真实close分支。仅一次283 select及一次logout，最终offline公共epoch+1、attempt1完整login/manager/zone关闭、owned=false、ended_offline及normal_close_verified=true。

负例均在logout前拒绝、保持owned待root处理：错误resource300、旧dispatch epoch、旧last_npc_before epoch、错误目标113。未派发案例先通过root prewrite设置NPC前像，再让继承guard因未armed而abort；finally实际回滚last_npc/last_npc_before为None，零continue，随后的cleanup也拒绝自行接管。

结果原件 cleanup-02.log（6/6）；原probe-01.json与原review.md未覆盖。未修改root/task代码，未运行main或任何真实I/O。可复验：PYTHONDONTWRITEBYTECODE=1 python3 -B /private/tmp/t1060-review/cleanup_probe.py。
