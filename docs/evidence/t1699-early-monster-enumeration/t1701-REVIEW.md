# T1701 actual937 有限独立审查

结论：`independent_actual937_zero_business_reentry_verified`。两条完整资产proof、935→937映射及原尾/正常关闭独立重放通过。原运行保持 failed：`No current living197; no approach or summon`；不是无怪结论，也不是成长通过。

实际新66为map023/(177,140)，精确等于935最后已接受75目标；原935快照仍保留cached(164,151)/C(170,139)，没有改写。新旧完整owner生命/stats/GP8004624/XP65939/SP3、六宠120B与18库存及timer/技能/44/任务沿既有完整entry/保护比较核同，六宠原字节无变化。fresh与末态player/pets/inventory严格相等。

时间线：fresh entities为空，首个实体原包在fresh后2.607毫秒，14个原6A/6C均在fresh后38.162毫秒内到达；末快照比fresh晚1156.252毫秒，已有14实体，其中4:176、4:171、4:160为当前197。AST提取原current_growth_targets对实际fresh复现同一异常，对实际末快照返回这三只；发生在planning hint/approach之前。现有complete只保证本次入图完整资产，不保证可见怪列表已到达。因此这是驱动过早读取目标的时序问题；没有证据表明产品丢怪。后续如用既有5秒只读wait，应继续每次真实状态/全资产门，不需新sender或伪造实体；本审未实施修复或验证未来候选几何。

仅login/select(slot2,epoch937,selection14)/logout三HTTP200，zero move/summon/attack；zone发送仅64/69。30原raw、29逻辑行（合法46双捕获），65/CE各1仅原计数未捕获payload边界保留。末快照后3条78为已知kind4远端运动，生产remote_visibility逐条重放核同，无自有资产变更；仍无尾后完整world快照，不宣称全world重建。

615个本次execution tar成员逐SHA通过，487当前纯重放相关文件与执行源核同。两旧execution tar各自opaque外部SHA绑定，不包含在615执行成员，不递归打包。原认证唯一937、零manager拒绝/超时；8.727秒内normalclose937完整login/manager/zone→offline938。root-audit/released lease/只读release记录与report/raw/tar/终态身份逐项绑定；现场仅root亲验，本审没有现场连接。

复现：`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1701/audit.py`，再`release_check.py`、`timing_check.py`。三项首轮通过，原日志保留。replayed.json保存完整mapping/proofs；audit.json保存来源SHA及机器结论；manifest.json列交付指纹。无本轮失败被覆盖，原actual失败不改。未导入根wrapper入口、未改公共/Git/原件、未运行网络/浏览器/SQL/游戏。不声称全部保存、生命回退债修复或任何战斗结果。
