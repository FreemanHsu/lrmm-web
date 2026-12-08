# T666 · T664 已消费后的安全续接

有限离线适配，仅本任务单、`tests/browser/test_core_revive_return_live.py` 和对应 driver 单测；root 独占实服/API/Chrome/SQL/进程。共享目录按明确文件归属工作，不单独提交。原 T664 模式保留，历史 failed 报告不改判。

actual01 已真实完成一次 C3/A4/85（8115 槽2，9→8，新21口袋1 variant1→0）和一次 8C/53/8E/新67（active0资源208→首空口袋6）。随后进入059/[30,64]/epoch293，因旧 manager roster 的 active 位置屏障未发送69。root 已正常关闭到offline294，未 C1/A0。CURRENT 若尚未更新，以根核与原包证据为准，不重复已消费操作。

新增显式 `--continue-after-t664-actual01`，精确 SHA 绑定 actual01 原失败 report、实际 transition-packets.ndjson、root verification、before-root-close 和 root-close 五份文件；重放历史两操作的现有完整资产/事件校验，按各实际 after.last_event_id 截取事件；比对召回后与真实059新66完整资产，再核 root 正常关闭。历史数据仅作为证据和前像，不导入本次 events、requests、counts，不把历史 confirmed 冒充本次动作。

续接 fresh gateway 必须现场独立核对 epoch≥294、retry0/last_closeNone、当前源码/loaded commit/digest/PID。lease 仍要求唯一 root/active、slot2/type0角色1707120702及 serial7716523971272904706；purpose含T666，baseline_report_sha256/baseline_proof_sha256改绑actual01，另要求 continuation_mode=`after_t664_actual01`、continuation_bindings=driver的完整CONT_PINS。输出新 `var/t666-*`，不能复用旧目录。

首次正常登录/slot2进入要求剩余路线059/017/003/057之一及当前server66坐标、七只全口袋、卷轴8、完整新66/七67/68/43/44，复用全资产比对。仅走059→017→003→057正常canvas与现有双路径/实际75反馈、完整新入图屏障，再正常UI唯一9B/C1、真实有效C2、2600GP预览取消（零POST/A0）、生产resync全资产/44/旧意图隔离、归属明确的logout。所有 C3/8C 在预算及操作入口均拒绝；未知结果不重发，外部归属变化不得关闭 他人连接。C2=0/255仍如实partial，不重查。

经济操作、随机结果和断线恢复继续保留必要验证；本任务不宣称实际剩余返程、有效C2、A0、随机结果或SQL保存已验证。优先交付完整可玩闭环，复用可靠历史证据，不重启已完成研究或默认回归。每里程碑 root 验收集成后归档必要证据与可复现材料，核停工、补丁等价/实际集成、无未提交及独有var成果，再清理满足条件的任务分支/worktree；保留活跃/待验收/用户/main/主集成，不改历史、不推送。本任务未建工作树，无独有实服var产物。

离线专项：`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests/unit -p test_core_revive_return_live_driver.py -v`，24项全部通过，3.770秒；原17项保留，新增7项覆盖历史pins/完整消费前像、零计数续接与双动作防重、当前包audit、全部资产与原文宠物错误拒绝、初始map/cell/44/旧收据门禁、显式lease绑定及resync旧收据隔离。恢复单测mock传输边界，不能代替实服恢复证据。未跑全系统回归、Chrome、网络、API、SQL或实服；主库生产entry修复与全默认回归由root负责，未改其文件。任务无提交，交由root顺序验收集成；交付后停止写这三文件。

root审查预算/当前原包计数/初始全资产/恢复收据隔离，24专项主库复核通过（3.795s），var/t666-root-driver-tests-01.log。agent停工；待冻结当前提交后root独占真实运行，当前没有实服续接证据。

实际01冻结db84246：新295正常059/[30,66]、69/ready及全资产通过，初始坐标硬编码30,64错误导致driver failed；仅login/select/logout，正常offline296/closed295，无经济或移动。root685源/13原包核验，原failed保留；修为当前server66坐标导航，仍校验当前motion与新player坐标一致、正确059及全部资产。24专项3.463s通过；不因普通两格出生点变化追加区域研究。

实际02冻结8132df9：31真实75及059→017→003已核，全资产不变；下一画布落点被实体点击框挡住，点击前守卫失败，正常offline300/close297两zone，自有43909已停。根核685源/276原包，未query/A0/经济动作；原failed保留。root在发请求前有限选择最多8个原native合法落点，并按实际画布hitbox排除遮挡候选，click时原守卫不变；已派发或未知结果不重发。正常续接接受当前剩余路线地图的新66，同一完整资产前像不变；25专项3.485s通过。

实际03冻结830905b：003三段75已核，第4次pointer无HTTP/选择/待确认/新75超时，正常offline302/closed301，自有44448已停，根核685源/174原包，全资产一致。root将原仅怪物选中可再次点击扩为严格已证未派发：相同epoch/retry/上下文、无HTTP、无pending、motion及send72/receive75计数/全资产不变，最多3次，仅再次pointer而非HTTP重放；加原生pointer事件有限诊断，不改生产。26专项3.531s通过，原失败不改判。
