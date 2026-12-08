# T649 宠物合成只读查询正常 UI 驱动

2026-12-08，隔离基线 e0893d5；仅离线准备。root 唯一实服、浏览器、API、进程、凭据和原包操作者。没有执行真实查询，也没有生成模拟实服结果。T647/T648 合并后由 root 冻结实际 source commit/digest 执行一次，不重跑 T644 支付。

目标是完整可操作的查询子范围：正常 Chrome 页面登录选专用 slot2 / 1707120702 / type0，057 [130,97] 不移动，新完整 66/六67/68/43 对照 T644 保存的全资产。当前实际 resource28 必须可见且在原16格范围；缺席安全退出，不寻路或替换 NPC。打开 mode1 服务，主宠0/副宠1选择后取消（零 POST），重新选择并发送唯一 C1；等待真实 C2 五 u8，UI 显示“当前组合无法合成（0%）”。当前同性为已知条件，0本身不能排他归因；不把 C2 当金币报价。任何未知、超时、身份变化或非预期结果停止，不重查、不换组合、不发 A0。

正常硬刷新必须零 POST、同服务与同绑定结果、清空本地选择；正常关闭服务一次；显式调用现有生产 `/api/resync` 一次（没有正常 resync 按钮，不冒称 UI 点击）。新完整入场不带旧服务/选择/结果，不自动查询；正常 UI 退出。POST 仅 login/select/open/query/close/resync/logout 各1；正常流程无任何移动、经济、战斗、拾取、复活和任务操作。

驱动复用 T641/T639 正常 Chrome、请求拦截、资产守卫、认证恢复和归属关闭框架。通过 FunctionType 显式绑定独立全局，未 monkeypatch 旧模块。新预算禁止旧四地图导航和支付路径。历史绑定为 T644 report/rootproof 原 SHA、冻结 f28cde4、before_normal_close266，terminal offline267/retry1/close266；每个真正新网关必须 root 现场证 fresh267/retry0/last_closeNone。角色 serial7716523971272904706 由 root lease 绑定，66无serial不伪称由浏览器新包核验。

## root 执行材料

使用已有 `scripts/start.sh` 的正常 standalone HTTP18800，root 绑定实际网关 PID 和已加载 commit；无需新增 probe 或替代服务。运行前保存实际新网关 `/api/state`，建立不可变 root lease：owner=root、status=active、character=1707120702、slot=2、serial=7716523971272904706、source_commit/loaded_gateway_commit/source_digest、gateway_pid、before_offline_epoch267、offline_state_sha256、account_ref="configured test account (not emitted)"、baseline_report_sha256/baseline_proof_sha256，以及含T649的purpose和expected_end。

`python3 -B tests/browser/test_pet_synthesis_query_live.py --help` 与 `--print-source-digest` 都完全离线。实际命令由 root 填入：`--execute-pet-synthesis-query-live --exclusive-root-lease --source-commit … --loaded-gateway-commit … --source-digest … --gateway-pid … --before-epoch 267 --offline-state … --offline-state-sha256 … --root-lease … --root-lease-sha256 … --output var/t649-pet-synthesis-query-actual01`。`--preflight-only` 不执行浏览器。输出必须全新，执行标志不能与 digest/preflight 混用。

报告保存所有 POST 完整请求和响应 JSON、完整 SSE、两次完整入场、全资产、源指纹、静态资源哈希、页面文字与真实截图、关闭 attempt/public/retry/zones。原包边界记录唯一网关PID、源、入场/查询/终态epoch及event边界；root 必须另归档该唯一网关当前 `var/transition-packets.ndjson` 内的真实 accepted9C/C2和完整入场原包。T647生产capture已安排记录有效9C与C2。driver不重构原包、不宣称原始出站C1。`raw_replay_verified=false` 等待root独核；无SQL、A0、随机成功/失败或完整合成验收结论。

## 离线验证与交付

专项覆盖：冻结T644和新网关区分、057真实近距NPC门禁、完整query payload、五C2字段和generation/revision/epoch绑定、七请求预算/唯一UUID/零导航A0、资产/位置/旧收据保护、包计数、归属关闭及离线CLI。只运行此专项、CLI help/digest和语法检查；不整默认，不重复旧认证测试。所有夹具仅离线反例，无模拟实服报告。

里程碑验收和集成后，主agent按持久规则先归档必要报告/原包/截图/源指纹和可复现材料，核补丁实际集成、无活跃使用和独有成果，再清理任务树与临时分支。本树交付后停止，无独有真实 var 证据。

实际离线检查：`python3 -B -m unittest discover -s tests/unit -p test_pet_synthesis_query_live_driver.py` 10组通过（0.851s）；最初9组中cleanup Mock发现继承初始化漏gates，补齐gates/cross_pending/gate_before后以上10组通过。CLI help（专项中执行）、独立print-source-digest、两新Python AST parse通过。没有运行整默认或任何真实Chrome/网关/API/SQL。源digest由root合并T647/T648之后重新生成，不能用隔离树digest代替最终已加载源。

## root集成验收
本任务已停止并顺序集成。T649冻结aee2f58真实正常UI查询/取消/刷新/显式恢复/退出通过，44非认证原包、全资产与截图根审见evidence/t649-root-verification-01.json。实际C2=0000000304五字段，GP1717867及六宠/背包/成长/任务保持，offline270/retry1/close269。仅查询子范围，无A0/随机成功失败/本次SQL/原始出站C1声明。公共默认回归失败与修复边界见evidence/t647-t648-regression-01.json，不改原failed日志。
