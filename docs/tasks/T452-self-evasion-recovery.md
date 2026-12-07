# T452 固定回避术未决断线恢复驱动

离线实现已完成，实服验证仅由root后续执行。仅四个文件；无实服、账号、HTTP、SQL、共享缓存、进程或真实journal操作。T451必须先实际成功并正常关闭，报告以显式路径及SHA绑定；本驱动不假定它已运行。

复用T439生产无监听Probe、原角色选择、完整关闭和offline水位验证。唯一固定本人1级回避术，最多一次98；生产BD11/BC应用本人MP精确减7且99/45证据未全部到齐后，abort自有Zone并抛出ConnectionResetError，阻止当前缓冲下一帧继续parse/apply。不声称后包未到网络。完整新66及实际45只代表当前效果，可能已经自然到期，不能补旧收据；历史须unconfirmed/prior_session。3.2秒迟timer后与正常logout最后再次核唯一98预算。MP允许自然恢复，记录截点和重入完整stats；稳定角色、物品、GP/SP、skills、宠物与T451/T439完整前态一致。没有精确SQL MP保存或崩溃耐久性结论。

源码/HEAD/已提交字节、T451 prior SHA、offline SHA在首次连接前与施放前冻结并最终重验；root独占与停旧gateway是明确声明，不是假称进程锁。fresh-start要求offline last_close=null且无expected-close-epoch；另支持已验证正常关闭的exact epoch-1。凭据仅在显式实服路径由生产loader读取。脚本先纯离线preflight，再创建四个自己的回环SSHforward，EXIT仅关闭自己的control socket，绝不接管未知转发。

root运行顺序：提交集成全部四文件，确保T451实际报告成功；正常下线并停止root拥有的gateway，捕获新offline状态与SHA，清除原自有forward。`scripts/check_self_evasion_recovery.sh --print-source-digest`产生当前digest/commit；实际参数为 `--exclusive-root-lease --allow-one-real-cast --gateway-stopped --source-digest DIGEST --source-commit FULLHEAD --prior-report REPORT --prior-report-sha256 SHA --offline-state STATE --offline-state-sha256 SHA --expected-offline-epoch N --fresh-start --output var/t452-recovery-01 --timeout 45`。非fresh模式改用`--expected-close-epoch N-1`。失败不得重试施放，root先检查保留报告和实际资产。

验收与分支整理：root验收并集成后核补丁等价，先归档必要证据/可复现材料，再清理停止使用且无独有成果的任务worktree/分支。本离线交付必要文件全部跟踪，不含仅存var成果；实际运行材料由root单独归档。

## 离线验证与实际前置适配

`python3 -B -m unittest discover -s tests/unit -p test_self_evasion_recovery_driver.py -q`：24项通过；`sh -n scripts/check_self_evasion_recovery.sh`通过。前次测试失败仅为synthetic fixture换名后未重绑奖励上下文，以及合成BC遗漏free_points/budget尾部、macOS临时路径符号链接；修正fixture后重跑全部通过，未改生产行为。

测试覆盖生产dispatcher应用MP后raise阻断同buffer后包、完整BC/BD、单个99或45先到、两ACK先到但无MP绝不cut（MP最后导致confirmed时实验失败而不伪造partial）、错误扣费、失效owner不abort替换连接、一次attempt消费/取消drain、当前完整效果恢复与旧history/迟timer隔离、checkpoint失败正常关闭、末尾多98/其它动作拒绝、source/HEAD/prior/offline变化、fresh epoch/null close、真实脚本help/digest/坏参数不调用SSH。socket封锁下使用历史entry及合成帧，RUNTIME/WEB均临时隔离；没有真实施放或恢复成功声明。

已只读验证root提供的实际T45102 `docs/evidence/t451-evasion-02/report.json`，SHA `22dd0a80e784daf6880c5ff1f0c574b8e6d300b07e8ba778fd7f2c4bdec8e9aa`。其真实字段status=observed、完整entry/cast/after_public、三证receipt、closes=[epoch90 complete login/manager/zone]、final_packet_counts唯一98、ended_offline/source_hashes_stable/assets_stable均适配。报告MP9只作前态记录；恢复入图MP可能自然回复，不要求9。CLI仍必须提供`--prior-report`与`--prior-report-sha256`，不会隐式读取未产出的实服成果。

## root实际环境修正

01失败暴露正常MP增长冲突，生产已以T456相邻精确扣费修正；02零98前置失败保留：选角前一次自动恢复后完整入图仍有旧效果，MP3。后续允许最多两次选角前恢复（仍唯一显式专用选角），记录cast_retry作为后续恢复的相对起点；完整入图后有界被动等待权威效果为空/MP>=7，不要求满MP，不发送任何准备动作。等待期间跨epoch或资产变化仍失败。首次真正施放后仍只允许一次恢复、原旧收据不能倒填；新增terminal_state保存实际正常下线快照。初版fixture漏新增cast_retry出现两项失败，修正合成端点并新增相对retry检查后重新定向验证。
