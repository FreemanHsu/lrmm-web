# T759 · root目标技能学习入口集成与验证

基线1cab292，T758在独立树拥有学习候选/provider/policy/UI及专项；root独占正常Chrome/真实driver/共享工具/配置/实服及公共记录。当前无游戏/网关，上一377离线；T757只读控制台已退出。后续如开始游戏须另记录PID/租约和fresh角色资产，不能把历史坐标当当前。

复用tests/browser/test_learning_playable_live.py和live_owned_session；旧T704固定强击学习→升级→施法路径保留，新命名选项只学习4/8零级，读取fresh自有slot2/1707120702实际完整状态，正常NPC267菜单/预览/取消/一技能一201、46/BE/49/A7、精确GP/SP/skills与完整非目标资产、完成后恢复零重放和正常退出。当前两种费用30000/6000GP及SP0，虚拟资产已全部授权；不做升级/施放/用药/GM，所需自然成长留下一流程。必须等T758主审集成与离线正常页面验证后才执行。结果未知禁止继续第二学习或重发。

现有默认已在75510e6通过6253+JS/缓存，本批按变更跑相关学习回归与Chrome，不无理由重复全套。root浏览器离线复用offline_page与现学习setup，增加新两路径/费用/已有1/2不阻挡/取消和当前新skill结果，低级level0施放保持禁用。旧历史样本不改、新报告分别记录当前源码与证据，正常学习不冒称SP成长或低级施放已验。

root已追加原共享driver的--learn-targets 4/8/4,8分支（旧T704路径保留）；fresh完整前像只准预定学习GP和0级行变化，保留全背包/装备/宠物/44、结果不明停止/64-69恢复零重放/正常下线。14纯driver检查通过（旧10+新4），新正常离线脚本test_target_learning_offline.py待T758集成后执行；T760只读复核中。尚无游戏操作。

T758 30f10b9根审后集成be65119：两目标候选/显式provider许可/只读菜单/UI，未改共享session。根105学习协议/会话/API/配置回归1.810s、22UI及transport通过；T760独立只读审查与14纯driver通过，未发现具体额外消费或旧终态误判。正常Chrome target-learning-browser-02十二项通过2.974s，两个实际现有技能不阻挡新目标预览/取消/准确费用/错skill回执拒绝/迟到HTTP/0级不能施放。01失败是脚本把draft.candidate.skill误写draft.skill，产品无改动；原失败保留。所有本机浏览器/HTTP已关闭、零游戏网络。
下一步冻结主库driver与记录；fresh自有slot2正常学习4/8各一次、恢复/退出，结果不明停止，不升级/施法。尚未取得本次游戏PID或新角色状态。

actual01已实际完成：1b85086，自有slot2 1707120702 fresh378为057/[103,106]、GP2810212、SP3、技能1lv2/8点和2lv1/3点、六口袋宠/12物品。正常两条NPC前向路径分别实际201，4新0级/GP2780212、8新0级/GP2774212，SP保持3；原46/BE/49/A7存在，18HTTP全200，零移动/分配/施法。379完整恢复保持两新技能与精确全非目标资产，normaloffline380；own29232/父29223/SSH29231停止，五端口核空，lease01 released。原75条脱敏包与五图待根审归档。低级施放未做。

接续一次所选只读存档：固定拥有者uid1/slot2/BINARY角色名绑定，只查GP/SP和完整u_HeroSkill有界31行+重复计数，root专用；复用owned_console_query，无游戏/写库/全表/账号猜测。工具check_learning_result_save.py要求真实passed+normaloffline+唯一recovered。尚未执行，不先宣称保存通过。

root最终复核：独立原字节49=[4,0,0]/[8,0,0]、BE两精确余额、46均SP3、12原A7、212source逐Git/缓存hash、全部非目标资产及44、唯一两学习/18HTTP200、恢复仅64/69通过。原完整报告/75包/五图归档t759-learning-actual01；实际网页火球确认图肉眼已核。audit.py可复现检查，根摘要t759-root-verification-01。所选只读5784609单SELECT五行与期望全等，console_logged_out=true，source稳定；归档t759-selected-save-01。无新增实服消费或第二登录。正常学习有限验收；全部欠项保留，不代表可施放低级。

本次里程碑清理完成：T758树/临时分支/附件已移除；原30f10b9与集成be65119 exact patch，唯一分支提交清单完整、无未提交及独有var、完整bundle验证。main/主集成保留；通用cleanup_accepted_tasks先只读核验再execute，报告t759-milestone-cleanup.json。
