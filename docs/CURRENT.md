# 当前任务与运行状态

完整复现1707原客户端，交付长期可用猎人MM网页客户端。整体未完成，不报百分比。[功能矩阵](FEATURES.md)、[公共契约](CONTRACTS.md)、[进展](PROGRESS.md)。上一批历史完整保留在tasks/T522-531-current-history.md。

## 运行、授权与操作权

主库 /Users/jun/Repos/lrmm-web，codex/1707-complete-client；main143063a保留，无远程，HEAD以Git为准。root唯一实服/API/SQL/进程/缓存执行者。用户已授权所有测试服虚拟资产使用；仍不现实付费、不删/重置存档、不写DB/规则/GM、不影响无关玩家、不公开服务。按完整可玩功能推进，复用可靠证据，只有阻碍闭环的具体未知继续研究。

当前无网关/在线角色/SQL连接。T534一次freshconsole九SELECT已正常退出，session47637退出0，lease released。最近真实T531 source/loaded16f7af5，epoch138，正常close138/login+manager+zone，offline139/retry0/zone_connections0，registry139ready。gateway99080及wrapper99073已退出，session26336退出143，自有forward释放，五端口18800/34005/33286/33167/33168无监听（结束时核验）；var/t531-root-lease.json released。下一前态用evidence/t531-offline-final-state.json，旧137/134非当前事实。

## 当前角色与资产

1707120702 slot2，最新138，057/[75,91]、lv6、HP22/22、MP15、GP9100、storedGP4199999900、总4200009000。free24/SP1、技能1lv1/已分4、12背包、无装备/出战宠/任务、六口袋宠0..5；bag2普通8115×10、bag3普通5904×1，其余保持。最新完整前像为evidence/t531-pet-live-01/report.json最后open.state。仓库60/60、物品和宠物皆空。
目标宠5 resource278/lv35/variant1实际取回record96..99=28000000，之前为00000000；该4B封包局部时间不是存档字段。其余非地址原文及业务字段相同，其他五宠fullraw与非目标资产完全相同。不得把全120B写成相同。
arlen1707 slot0最后120，111/[144,127]、GP4169224835，仅历史无新登录；slot1旧复活/806购买已执行，不重做。禁止重发T527/T531已用UUID，不补偿存入100GP。

## 当前里程碑与证据

宠物仓库普通208/278/327/341无装备范围已有正常玩家入口、预览取消、实际存入和取回双证、独立08目录与storage2详情。T527首轮真实取回因96差异conflict，原failed保留；恢复136读目录/六宠完整、正常offline137。T373原行为复用支持T530仅排除目的96..99，源身份/fullraw和92..95仍严格。T530/e3cc2cb + root会话集成67宠物/688仓库专项通过。

T531/16f7af5真实138新双向操作各confirmed，263源/201Git/102loaded/76HTTP根核；最终空库、资产保持。硬reload同连接/状态正常，但旧代终态回执未显示，原report保持failed。42afc89修仅完整snapshot、无本地操作、同NPC的明确历史终态恢复；旧SSE/单证/未知/Bpending仍隔离。实际138快照JS回放及四JS通过。2c0ccbe离线Chrome03七组/10POST/8图/76HTTP通过，含真实快照离线重放零新增POST；root已目视回执与已同步目录。证据t531-root-verification及t526-browser-03-root-verification。离线02静态server队列不足加载失败原件保留，不冒充实服重测。

这批只验收正常存取与刷新显示修复。宠物刻意单证断线、重登存档serial连续性、实际拒绝仍待；不能声称全部仓库或整个客户端完成。此前金币/数量存取及恢复、所选SQL已验收，复用FEATURES与历史证据。

## 活跃任务和下一步

- root：归档正常宠物里程碑，安全清理已停用集成树，随后宠物只读存档基线及单证恢复；保持唯一实服操作权。
- T522/523/524/526/527/530/531均停工且集成，正常流程有限范围已验收，已核完整binary patch等价/无独有产物并清理七树、七临时分支和附件。
- T532 b36e0d8，tree /Users/jun/.codex/worktrees/t532/lrmm-web、codex/t532-storage-pet-save-model：纯九SELECT所选模型b36e0d8→756729e已root审集成，10新专项及27旧save专项通过；T533独审无阻断。已随存档子里程碑清理树/临时分支/附件。不是实际SQL。
- T533：独立复核T532已完成且停工，无阻断；18模型专项、内存九段stream及错误分片提前停止通过，报告tasks/T533-storage-pet-save-review.md。
- T529静态表范围/FRM/八ELF窗已root核验；最新宠物SQL为T534/6171bf9：一次九SELECT，实际三表/15列metadata、唯一角色/shard1前置门禁通过；六口袋slot0..5/resource208,208,208,341,327,278与空库匹配。实际六serial记录于evidence/t534-pet-save-01.json，目标宠5 serial7716543578150952972；首次SQL仅建当前serial基线，不倒推T531历史连续性。49源/current/Git与20registry守卫根核，normal consolelogout/exit0；evidence/t534-root-verification。金币/物品SQL仍T520历史样本。

## 验证和清理约定

3152361默认4399 Python及全部Node/资源/地图轨迹通过，无跳过。T530之后688仓库专项通过；UI修复四JS及实际离线Chrome03通过。每项证据有自己的source，不冒充全套新实测。
每个里程碑核停用、完整binary patch等价（含被继承的独有提交）、无未保存成果，先归档必要var和验证bundle再清树/临时分支/附件。保留main、主集成、活跃和待验，不能只按祖先关系删cherry-pick树。此前T517/518/520等已清理；本批七树/七分支/附件已安全清理；evidence/t522-531-worktree-cleanup.json记录完整补丁等价（含T526继承294d591）及verified bundle。保留T532待验、main和主集成。

T534 /Users/jun/.codex/worktrees/t534/lrmm-web、codex/t534-storage-pet-save-driver，base756729e：三新文件固定九SELECT实际driver/unit/task，仅离线实施，root执行实际SQL。T535 /Users/jun/.codex/worktrees/t535/lrmm-web、codex/t535-storage-pet-deposit-recovery，同base：四新文件单deposit宠5→库0、真实F80701单证cut/唯一自动重入/明确08+03/旧receipt未决/正常close工具；仅离线实施，不预设未来SQL。root先T534实际基线，再审验T535，存入后留库0供第二存档样本，不自动取回。
现场复核registry139ready、五端口空闲、历史terminal SHA d3d159ae142c288c8ff3291516ffe431ffee8cbba8b4e81b59ed18622f043bab，未发生新实服/SQL操作。

T534 c6de543→6171bf9已主审集成，15专项+实际预检/九SELECT/原件与源根核均通过，停工且本存档子里程碑已清理树/临时分支/附件；T532同。T535仍离线实施，未启动游戏，registry139ready保持。root T536/894a90b新增U背包/T宠物快捷入口，复用原help证据，焦点/未决保留Node通过，未做新Chrome/Windows按键验收。

T532/T534两树、临时分支及附件已核完整binary patch等价与无独有产物、verified bundle后清理，evidence/t532-534-worktree-cleanup.json。当前仅主库+活跃T535任务树，main与主集成保留。

## 最新T535真实恢复：offline142（取代139前态）

source5dbab574181f07916b2d84d46945868c1c54f69d，140唯一新deposit UUID229c2845-c4ff-4129-833d-1eda82d91a66已执行不可重发。生产F80701外库0/内口袋1:5，seq19/barrier18后cut、source=false/destination=true pending，未分派91。141唯一自动同角新66/五67/68，新08及真实storage2/0详情，目标非地址118B完全相同，余五宠fullraw及全部非目标public资产（含实际MP）相同；旧receipt始终unconfirmed/prior_session，3.2秒无重发，F7仅2open+1deposit+1detail/69×2。正常close141/offline142/retry1，zerozone，registry142ready，wrapper16129退出0并清自有转发，五端口free，无HTTP网关/在线角色/SQL，lease released。

当前slot2仍057/[75,91]、P9100/S4199999900、12bag/无equip/activepets/任务，口袋只0..4，原宠5 resource278/lv35/variant1现在仓库0，仓库items空、容量60/60。完整before_normal_close在evidence/t535-pet-deposit-recovery-01/report.json，terminal为evidence/t535-offline-final-state.json，旧139/138不作下一前态。源136/current/Git及实际原包/资产/旧收据根核见t535-root-verification；T537独立复核进行中。仍待存入后第二SQL验证跨容器serial；T534当前前样本target serial7716543578150952972，不以wire猜测已保持。不自动取回或补偿操作。

T535 6652c64→5dbab57已审集成，root32专项及预检通过，实际恢复通过有限范围；停工树保留到独审及存档子里程碑。T537只写独审task/proof，禁止实服。下一任务固定后恢复九SELECT，绑定新的真实142前态及已归档原件，不修改T534历史工具。
