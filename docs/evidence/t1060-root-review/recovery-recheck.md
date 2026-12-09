# T1060 recover 修后最终有限复验

审查flow提交ee20ec57ef7183f53d57405ab244d752ede65fcb。结论：原报告第1项public epoch误当attempt epoch的问题已修复；结合cleanup-recheck.md，第1/2项原阻塞在本次有限离线范围内均已消除。

recovery_probe.py使用实际Npc300GuidanceFlow.recover、RootOwned.prewrite/guard/state/npc300_boundary/adopt/exact、继承OwnedSession.guard及原test_quest2_return_submit_live.auth_progress。metadata读取真实tmp合成NDJSON；外部dispatch/state由内存代替。只替代无关的asset/raw entry/UI/native路径完成检查、source/lease SHA，不替代auth_progress或可信boundary。

4项结果均通过（recovery-03.log）：

1. 合法public4/attempt1，3个Zone正常关闭epoch1，恢复public5/retry+1/entry+1：实际auth_progress accepted，boundary核同latest_state后adopt attempt5，flow继续通过剩余close roles/路径/零重放/历史收据门，唯一一次resync，无其它业务。
2. 将同一恢复close.epoch伪为公共epoch4：实际auth_progress报Missing actual original owned connection close，仍保持context4，未进入原包后验。
3. 实际auth_progress已接受entity9的latest_state后，把wait交回的after换成entity10：可信boundary报Recovery lacks independently observed auth/close proof，不adopt/context仍4。证明after不能自证或覆盖旧accepted快照。
4. 缺可信npc300_boundary hook：发送前拒绝，零resync。

源码顺序也核同：recover首先要求callable hook；stage_before在发送前核可信context/lease；after取得并保留快照后立即调用root boundary；仅在独立auth/close/latest_state核验成功后执行flow余下门。公共epoch仍用于动作/恢复次数约束，不再用于推导close attempt。

原probe-01.json未覆盖；cleanup-02.log和原报告均保留。没有运行live main、HTTP、SSH、实服、凭据或进程操作，没有修改任何root/task源文件。此结果是有限合成闭环，不能替代root fresh运行前件或真实原包/资产验收。
