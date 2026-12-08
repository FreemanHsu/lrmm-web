# T595 完成日志最小只读验收依据

短agent只读交付，已停工；未文件/网络/SQL/凭据/registry/进程操作。复用T570/T572/T558：EndQuest仅已有state1→2，start不变、写end_time、end_count≤64999时+1；实际结束时间从本次SQL，不由42推导。choice12依次AddSwitchCount7/8再EndQuest，1000仅领取时增，AddSwitchCount不更新time；新行success_time须观察，不猜0。

T572历史state1/start1796684025/end0/count0、1000count1/time0、7/8缺行仅历史基线，不是新提交即时前态。原5SELECT（identity/schema12/log1/switch7,8,1000/identity）够用；不能直接运行旧固定offline168/state1工具。T596按未来实际report/proof/offline/lease实现state2/count1和实际时间检查，时间NULL/0严格区别，完整查询+身份前后+console正常退出才selected_fields_observed，不声称双表事务/全部保存。
