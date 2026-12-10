# T1255 · 1027首次正常施用的root运行封装

依T1249复用既有OwnedSession、auth_progress、normal close、SynergyFlow与完整asset helper。当前产品395e969c已root112相关Python/23组JS/正常Chrome30检查及T1252独审，T1254/T1257产品默认完整序列已覆盖（原Node失败与续跑分列），T1250/51已顺序集成a09cf602/5c6f59c8、root73相关组合检查通过。本文与var脚本当前仅准备；尚未部署、发租约或新登录/施用。

root独占自有slot0/arlen1707/type0/Lv200/057。目标为fresh唯一普通1027与已穿槽2的唯一9003，动态源/首空/全8字段；历史815头盔24与材料袋13×87不作为写入指令。600秒、单次登录/选角、唯一正常89→C3→88及完成态一次resync，预览取消/刷新零POST，正常关闭由root执行。未知/部分/矛盾2停止后续业务，只按原归属确认恢复与关闭，不自动穿回或补发。

`var/t1255_root_runner.py`沿已验T1227有限组合和两条清理修复：Base fresh/post_resync确认后立刻设ownership_anchor；正常close若已在显式恢复，则先有界等accepted，不发第二resync。仍完整租约、source闭包、原body/UUID、arm/dispatch前像、唯一root receipt/真实SSE和原包核同，不创建新transport/登录栈。新模式固定1027/9003/槽2，所有helper/flow显式传material_item=1027。客户端HTTP接口仍不含profile参数。

前驱11项SHA绑定T1227原failed报告/67原包/root独立审计/578源归档、T1235独审、T1239所选保存、T1243配置与最后offline、三份released记录。旧原失败必须保持原AssertionError文字，已验实际结果是0升阶；不得因原status failed重做1018消费。纯predecessor检查已通过，没有连接服务。

fresh长离线比较复用CROSS.compare_fresh，历史完整前像明确选root_failed_current，68时钟来自synergy_recovered原包。最后完整snapshot HP37807后有真实BD到37873，不能制造新的完整before_close：封装另外按原rows重放close_tail并与已审audit严格相等，再要求当前真实fresh HP/MP不低于实际尾值。其余资产、九timer、八宠raw、位置、预算、空effects沿原保护。尾值仅历史下限，当前完整66另独立验证，不能称生命回退修复。

部署前只读`var/t1255_preflight.py`：旧T1227记录/源码提交、实际PID start/cwd/命令来源、仅回环端口和无18800使用者、offline/完整last_close与T1243后像、274缓存/manifest、对应当前HTTP及精确五文件backend差异均核。released以独立`*-lease.json`终态为准；`*-lease-active.json`是冻结执行前证据，不改写或误当仍在持有。若任何证据不符，不停止进程。

只有上述通过且当前执行者核完，root才对自有session27787发正常Ctrl-C，不杀未知PID、不争抢端口；`var/t1255_deploy.py --freeze`须120秒内核原进程已退/五端口空并冻结新backend/cache；既有start.sh启动本机网关/SSH后`--attest`核新进程来源、当前HTTP、双共鸣与旧五强化能力、offline无角色/无连接。远端服务不改、不重启。实际prepare/execute须部署与代码源核同、两阶段原租约和600秒窗口，执行前再fresh现场。

T1256独立审查负责现封装有限离线反例；后续T1250/51主验、完整回归结果和实际前像须全部满足才执行。实际原报告/原包、源归档/截图、失败、root全资产与独审、必要所选保存分别留证。任何阶段的离线或配置通过不代表首次1027成功。活动宠HP/MP回退、共鸣实际收益/Windows和完整FEATURES欠项保持。

T1256独审发现完整close_tail的浮点时间戳被整数专用strict_equal拒绝；root保留draft01，只改该完整JSON比较为既有json_equal，当前runner SHA38c7775878a9a706d22d510b989f3f921b1af26ff6143fa9f03fbd45ed4d4824。独审5条有限反例通过，含37840低于真实尾37873但高于旧完整快照37807的拒绝；旧三清理函数AST保持。准备源/原稿/root73日志见evidence/t1255-root-preparation。
