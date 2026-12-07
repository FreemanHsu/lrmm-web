# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。整体未完成、不报整体百分比。[功能矩阵](FEATURES.md)、[公共契约](CONTRACTS.md)、[进展](PROGRESS.md)。本阶段历史见[tasks/T488-498-current-history.md](tasks/T488-498-current-history.md)。

## 运行与授权

主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client，main143063a保留，无远程；实际HEAD以Git为准。root唯一实服/API/SQL/进程/缓存操作者。全部测试服虚拟资产已授权，不逐项审批；不现实付费、不删/重置存档、不写DB/服务端规则/GM、不影响无关用户、不公开服务。

root自有正常网关PID68705/tool session3867，cwd主库、loaded source672008e；98 gateway文件冻结var/t499-gateway-owner.json。新进程实际GET offline121/retry0/transport.last_close=null/无角色，storage cap已包含8115；仅占用自有loopback18800及四SSH转发，未登录游戏。旧自有PID57817已停止。最近已结束游戏T48902 normalclose120（login/manager/zone完整）/offline121/retry1，registry121ready。T489及T494 lease已released，T494单fresh console三SELECT正常logout，无SQL未决。下次游戏操作前重新核actual离线/源码/单一root操作权，勿使用历史坐标猜测。

## 本批验收

- T48902 source19ef683：唯一新2500000GP扩容2887fc3a-a133-4823-87f2-820c6ee08e24，119 production F803old50单证切断→120完整66/8×67/68及新08为60/60，GP4171724835→4169224835，空库/存金42亿不变。旧receipt精确conflict/prior_session不补证，3.2秒晚timer无重发，F7 2open+1quote+1purchase/69×2。134源/current/Git主核，T498独立完整资产核对接受。证据evidence/t489-expansion-recovery-02及t489-root-verification-02、t498-expansion-actual-review。不是原请求confirmed、新SQL保存或崩溃原子性证明。
- T493时效修正1c3cc476→65834a7，root39专项通过，T497独审接受；只允许已证ID/类型按实际时间上界递减，其他字段严格。01失败（零购买）保留。
- T494 a54c8e2→46fdca6，当前固定8115八字段[8115,4,999,0,0,262,0,0]；三SELECT正常logout、32源/Git逐字一致、16新专项root通过，evidence/t494-storage-stack-profile-01及t494-root-verification。仅当前配置，不证明已加载进程或实际存取。
- T495 9bc0c8c→6045fcf，数量编辑/无效反馈/取消零请求/确认一次、可信堆叠上限/目的槽及旧状态保护，root storage UI与play shell测试通过。T490纯模型、T496发送锁可信profile接线及Standalone实际dispatch集成测试已接通普通8115；真实数量存取待验。
- T483正常500000扩容/真实移动/硬刷新及T488所选保存state4已验收；此前T471/T474正常仓库/T477存入恢复/T482取回恢复继续复用，不重发旧经济操作。

## 最新资产

arlen1707 slot0：最新120，111/[144,127]、lv200、GP4169224835；20bag/11equip/8pets（3active5pocket）/18skills/SP90/任务169保持，仅已证时效按壁钟/在线递减及active自然HPMP。完整原值见T48902 late_timers_inert；装备11=9485 duration31880。共享仓库60/60，物品/宠物空，stored_gold4200000000。尚无本次state5保存SQL。

1707120702 slot2：最近T482 epoch111，057/[75,92]、lv6、HP22/22、MP15、GP9000/free24/SP1；12背包，2=8115×10、3=5904×1，0=8326时效10800、1=8593×99、4..11各原5905..5910；无装备或出战宠、六口袋宠、无任务。新数量存取优先此专用角色，当次完整前像须实读，不能把历史位置当当前。1707120701 slot1本批未操作；旧806购买/8115复活已执行不重做。

## 下一完整功能

数量存取：已接通8115普通数量UI、可信配置/模型/会话。准备正常Chrome专用slot2拆量存入、追加合并、部分取回及全取恢复原数量，逐次双域结果与总量/槽位/非目标资产核对，取消/非法输入/刷新零重发；随后相关断线和保存。原5904单件保持。root调度实际操作，短期agent仅离线有限driver/独审。

每里程碑核验子任务停写、完整binary补丁等价、无未保存独有成果，必要证据与verified bundle先归档再清临时树/分支/附件；保留main、主集成、活跃/待验收/用户成果。T489/T493/T494/T495四树/临时分支/附件已清，完整patch等价与verified bundle见evidence/t489-498-worktree-cleanup.json；保留main/主集成和新活跃T499。整体其它系统范围见FEATURES，未完成不移出目标。

活跃T499：树/Users/jun/.codex/worktrees/t499/lrmm-web，branch codex/t499-storage-stack-browser，base6223ed8，仅三个新driver/test/task文件，离线准备slot2正常Chrome四次数量存取(2存/3追加/1取/4全取)，无购买/消耗。T501已交付停写2743800→6710b5b，README与任务文档已集成并核内部链接，树待最近里程碑安全清理；root只去掉玩家段中的开发术语。两任务均无实服权。T500只读复核已停工，无阻断，evidence/t500-stack-integration-review.json。

回归首轮4094 Python中14失败定位旧扩容driver5904-only cap假设；已修为扩容实际依赖open/map，63专项通过，原失败日志保留。

默认二轮source41ccbbd完整通过：4095 Python/117.006s及全部默认Node/图标/地图轨迹检查，退出0、无生成资源跳过。evidence/t496-default-regression.json保留首轮14失败原因及两份日志SHA。
