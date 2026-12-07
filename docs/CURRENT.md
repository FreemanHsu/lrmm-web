# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。整体未完成、不报整体百分比。[功能矩阵](FEATURES.md)、[公共契约](CONTRACTS.md)、[进展](PROGRESS.md)。本阶段历史见[tasks/T488-498-current-history.md](tasks/T488-498-current-history.md)。

## 运行与授权

主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client，main143063a保留，无远程；实际HEAD以Git为准。root唯一实服/API/SQL/进程/缓存操作者。全部测试服虚拟资产已授权，不逐项审批；不现实付费、不删/重置存档、不写DB/服务端规则/GM、不影响无关用户、不公开服务。

当前无网关或在线角色。root实际GET offline123/retry0/normalclose122完整/zone0后，核PID68705/cwd主库/98源码，再仅SIGTERM自有空闲gateway；session3867退出143，18800/34005/33286/33167/33168均空闲，registry123ready。真实末态保存在var/t503-offline-before.json，SHA c60ac18897ce2c0d768dbe317ce1a5d9519916fd2e6a7b908d03e00698117edd；var/t503-root-lease.json prepared，还未执行新存入。T499四次操作已结束，其lease released。T494最近console三SELECT正常logout，无SQL未决。下次Probe前仍复核实际端口/代数和完整source；不要沿旧工具session或历史位置直接操作。

## 本批验收

- T48902 source19ef683：唯一新2500000GP扩容2887fc3a-a133-4823-87f2-820c6ee08e24，119 production F803old50单证切断→120完整66/8×67/68及新08为60/60，GP4171724835→4169224835，空库/存金42亿不变。旧receipt精确conflict/prior_session不补证，3.2秒晚timer无重发，F7 2open+1quote+1purchase/69×2。134源/current/Git主核，T498独立完整资产核对接受。证据evidence/t489-expansion-recovery-02及t489-root-verification-02、t498-expansion-actual-review。不是原请求confirmed、新SQL保存或崩溃原子性证明。
- T493时效修正1c3cc476→65834a7，root39专项通过，T497独审接受；只允许已证ID/类型按实际时间上界递减，其他字段严格。01失败（零购买）保留。
- T494 a54c8e2→46fdca6，当前固定8115八字段[8115,4,999,0,0,262,0,0]；三SELECT正常logout、32源/Git逐字一致、16新专项root通过，evidence/t494-storage-stack-profile-01及t494-root-verification。仅当前配置，不证明已加载进程或实际存取。
- T495 9bc0c8c→6045fcf，数量编辑/无效反馈/取消零请求/确认一次、可信堆叠上限/目的槽及旧状态保护，root storage UI与play shell测试通过。T490纯模型、T496发送锁可信profile接线及Standalone实际dispatch集成测试已接通普通8115；T499正常实服数量存取已验，经济中断恢复及保存待验。
- T483正常500000扩容/真实移动/硬刷新及T488所选保存state4已验收；此前T471/T474正常仓库/T477存入恢复/T482取回恢复继续复用，不重发旧经济操作。

## 最新资产

arlen1707 slot0：最新120，111/[144,127]、lv200、GP4169224835；20bag/11equip/8pets（3active5pocket）/18skills/SP90/任务169保持，仅已证时效按壁钟/在线递减及active自然HPMP。完整原值见T48902 late_timers_inert；装备11=9485 duration31880。共享仓库60/60，物品/宠物空，stored_gold4200000000。尚无本次state5保存SQL。

1707120702 slot2：最近T499 epoch122，057最终真实target[75,91]（public.cell仍初入75,92）、lv6、HP22/22、MP15、GP9000/free24/SP1；12背包，2=8115×10、3=5904×1，0=8326时效10800、1=8593×99、4..11各原5905..5910；无装备或出战宠、六口袋宠、无任务。T499四次操作后回到bag2×10、空共享库，所有非目标资产保持；后续操作前像仍须当次实读。1707120701 slot1本批未操作；旧806购买/8115复活已执行不重做。

## 下一完整功能与活跃任务

T499 sourcef35fd8b真实正常Chrome headless：122完整入图，canvas一次新75至75,91，NPC84新08读60空库；四个新id deposit2/deposit3/withdraw1/withdraw4均F7+85+F8双证，bag2 10→8→5→6→10、store0 0→2→5→4→空。非法数量/取消零POST，硬刷新GET/SSE同连接无业务，normalclose122/offline123。246源/184Git/98loaded/76HTTP及五图根核，T502独立接受。evidence/t499-quantity-01、t499-root-verification、t502-quantity-actual-review。无SQL/经济中断/其他物品或NPC89实服声明。

T503活跃：树/Users/jun/.codex/worktrees/t503/lrmm-web，branchcodex/t503-stack-deposit-recovery，base2edcfe6。仅四个新Probe/wrapper/test/task文件，离线准备专用slot2唯一新deposit2目标F805单证cut，一次自动重入核bag2×8/store0×2、旧unconfirmed不补ACK、正常退出；结束保留2件在库，不自动撤销。root已安全停自有68705网关并保存offline123/close122；执行前再次核source/端口/代数，无新恢复操作已发生。

T504已完成只读定位：角色已加载/渲染，约92%被原fade=false的ob151小塔按Y排序正常遮挡，露出蓝色头发；保留渲染规则，不重建缓存。evidence/t504-avatar-occlusion-review.json。此项不是原Windows同位置或全视觉验收。

T505活跃：树/Users/jun/.codex/worktrees/t505/lrmm-web，basea4a3382，branchcodex/t505-stack-save-model。仅三新纯SQL计划/比较模型/test/task文件（实际三文件为model/test/task），为未来T503正常退出后bag2×8/store0×2/state5/GP9000所选保存核对作准备，不实现transport，不联网，也不声称预期资产已经发生。

## 验证与清理

默认source41ccbbd完整4095 Python/117.006s及全部默认Node/图标/地图轨迹通过，退出0、无生成资源跳过。首轮4094中14失败为旧扩容driver不必要的5904-only cap依赖，修正后63专项通过，原失败日志及SHA保留evidence/t496-default-regression.json。T499另17专项root通过，无重复全量回归。T500生产整合独审无阻断。T501玩家指南2743800→6710b5b已集成，root核链接与措辞。

本阶段两次清理：T489/T493/T494/T495四树/分支/附件（evidence/t489-498-worktree-cleanup.json），T499/T501两树/分支/附件（evidence/t499-502-worktree-cleanup.json），均先核完整binary patch等价/无未保存独有成果并归档verified bundle。现在保留main、主集成及活跃T503/T505；T504仅只读无树且已停工。每里程碑持续同样规则，不删用户或待验收成果。历史过程见tasks/T488-498-current-history.md、各任务与PROGRESS，整体其它系统未完成不移出矩阵。
