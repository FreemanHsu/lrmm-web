# 当前任务与运行状态

完整1707客户端复现目标仍未完成；统一范围见FEATURES.md，公共约定CONTRACTS.md。按可操作入口、权威结果和必要异常闭环推进；复用已有证据，不重做迁移或泛滥核验。历史接续见tasks/T552-current-history.md及T543-551-current-history.md。

## 仓库、权限与操作权

主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client，HEAD以Git为准；main143063a保留、无remote。root唯一实服/API/SQL/Chrome/进程/配置/缓存执行者，短期agents仅离线分派范围。用户已授权任意测试服虚拟资产使用，不需逐笔审批；仍不现实付费、不删重置存档、不写DB/服务端/GM、不影响无关玩家、不公开服务。

## 当前实际：offline153，无运行服务

最新真实T552-02 source a31cba1729d42990ce249d36532232b7f7409daf：Chrome正常152登录/两次75移动/仓库10000GP取回/3704数量2购买/本地取消/余额不足禁确认/同会话刷新/normalclose152→offline153、retry0、zerozone。driver41695 exit0。root核实际66/68/六67/85/两个BE/F8、完整非目标资产、159来源其中145与Git提交一致，原截图及完整报告归档evidence/t552-ordinary-purchase-live-02，根证evidence/t552-root-verification-02.json。正常下线后停止自有gateway19272，wrapper60643 exit143（SIGTERM仅离线进程以免main finally再logout增epoch）；forward19271自清、五端口18800/34005/33286/33167/33168 free，registry153ready，var/t552-root-lease-02.json released。无SQL连接。当前离线输入evidence/t552-offline-final-state-02.json，摘要见根证；旧151/149非当前。

角色slot2 1707120702/type0：152新66确认保存位置057/[94,98]，两次真实75：94,98→87,91、87,91→86,90；最后报告起点87,91/目标86,90，不能据画面估算宣称已保存目标，下一66确认。lv6 HP22/22 MP15，自由点24/SP1/技能1lv1已分4、六口袋宠0..5、无出战宠/装备/任务保持。GP9100，仓库GP4199989900，总4200009000减已实际购买10000=4199999000。仓库目录为空物品/宠物、容量60/60。

原12背包槽全部保持：0:8326×1、1:8593×99、2:8115×10、3:5904、4:5905、5:5906、6:5907、7/8:5908各1、9/10:5909各1、11:5910。新增槽12普通3704×2（五附加字段0），首空13。完整当前状态取02报告before_normal_close.state。取款UUID dbb3a694-c0c0-41a1-9727-1e3acbb54858、购买UUID 762707b4-e27d-45d1-a3ec-23aa27088e72均已执行，禁止重发/补偿取款/卖或使用来伪造前态。

宠物永久serial最近SQL仍T541：六口袋serial7716543578150952967..972，宠5 resource278/lv35/variant1 serial7716543578150952972，目标由库0回袋5、余五与全集合保持。T552未SQL，不将T541作本轮新存档证据。slot0 arlen1707最后120/111/[144,127]/GP4169224835、slot1此前复活/806购买均历史未重做。

## 已验子范围与边界

T543通用单行数量购买模型/codec/profile→901b363；T544正常数量UI→48936ce；root282988b会话接线；T549独审与T551原UI至少1空槽门禁/d56091f。provider806历史资格，3704由T548实际22字段/T066原生成逻辑/T550真实44行目录批准662c722。实际价格每次取9C，T552-02本次slot14/base5000/tax100，quantity2/new-slot分支现在实服通过。不宣称其他商品/非100税/零价/随机时效/特殊生成/多行已支持。

T552首次01 db968ec入150后因有限NAV只搜NPC3..6格导致找不到仓库路线，零72/零经济，正常151；失败原件和根核保留。5da3406→a31cba1仅扩候选到3..15并参数化epoch，保留原地图/有界路径/实际75/reported_near。第二次真实成功，不修改失败报告。根复核首次调用误传整个world给FIELDS比较，改正确投影后同一数据通过，记录于根证。

已验正常UI取消零POST、余额不足本地禁确认、真实F7/F8/BE双余额、9D/85/BE双证、刷新保持同152/收据/资产/零新增业务发送。刷新不等于真实断线恢复或SQL保存；下一步补合堆购买单证断线恢复及最终存档。其他实际拒绝、特殊经济机制保留范围。原窗口视觉对照未完成，NPC临时标记等已知外观缺口仍在。

## 回归与协作

默认完整回归仍282988b的4560 Python及全部Node/资源/地图无skip；不冒称当前重新全量。T551后143购买Python/48JS，3704资格后144Python；T547 Chrome03原门禁合成通过。T552首交付及有限修后root10项均通过（最终0.185s），真实Chrome159的02通过。无生产规则改动，不重复无关套件。

T552两提交bccd761→db968ec、5da3406→a31cba1已集成且真实02有限验收；agent停工，已核完整binary patch/精确独有提交/无独有产物，归档verified bundle，清除T552树/分支/附件，见evidence/t552-worktree-cleanup.json。活跃T553 /Users/jun/.codex/worktrees/t553/lrmm-web、codex/t553-stack-purchase-recovery、base d9579c0：当前153→新154，实际新目录只买3704×1（预计5000，P9100→4100、袋12从2→3），在实际85单证后断开自有zone，自动155完整入图核资产/旧收据不补ACK/零重发，正常156；这是有条件计划尚未执行，实际初态/目录不符停止。无需再次取款。随后必要只读存档核对。

每里程碑核停止、完整binary patch等价/独有提交集、无未提交或独有产物，归档必要var和verified bundle后清任务树/临时分支/附件；保留main、当前主集成、活跃/待验/用户分支。此前T543/T544/T546/T550及T539/T541已清；本里程碑T552已清，只留主库及活跃T553树；不等整体项目结束。

并行离线T554：/Users/jun/.codex/worktrees/t554/lrmm-web，codex/t554-purchase-save-observation，base477959c，准备最终购买所选存档核对工具。只准备工具，不执行SQL；等T553实际最终报告与正常下线后root绑定当次前态/账面数量再执行。T553/T554均无实服操作权，当前root保持offline153。

并行离线T555：/Users/jun/.codex/worktrees/t555/lrmm-web，codex/t555-service-npc-appearance，base d2b6d71；仅两名当前057服务NPC84/90原版SCT→INA/AN外观映射与独立资源输出。不得改主库缓存或服务协议，待root在经济恢复/SQL验收之后集成并核正常浏览器。其余活跃树均保留，T552已清不重建。
